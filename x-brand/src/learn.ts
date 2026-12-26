// Learns only from measured results. A post counts 48 hours after publishing, when Buffer has fresh numbers for it.
import type {Settings} from './config.ts';
import type {Db, Post} from './db.ts';
import {berlinTime, minutes} from './time.ts';

export function engagementOf(m: Record<string, number>): number {
  return (m.reactions ?? m.likes ?? 0) + 3 * (m.comments ?? 0) + 2 * ((m.reposts ?? 0) + (m.quotes ?? 0) + (m.shares ?? 0)) + (m.saves ?? 0);
}
/** One number per post. Logarithms keep a single lucky post from deciding everything. */
export function score(p: Post): number | null {
  if (!p.metrics || !p.sentAt || !p.metricsAt || Date.parse(p.metricsAt) - Date.parse(p.sentAt) < 48 * 36e5) return null;
  return Math.log1p(p.metrics.impressions || p.metrics.views || 0) + 2 * Math.log1p(engagementOf(p.metrics));
}
export interface Group {name: string; n: number; mean: number; adjusted: number}
/** Average per group, pulled towards the overall average while a group has few posts */
export function groups(posts: Post[], by: (p: Post) => string | null | undefined): Group[] {
  const m = new Map<string, number[]>();
  const all: number[] = [];
  for (const p of posts) {
    const [k, s] = [by(p), score(p)];
    if (!k || s === null) continue;
    all.push(s);
    m.set(k, [...(m.get(k) ?? []), s]);
  }
  const mid = all.reduce((a, b) => a + b, 0) / (all.length || 1);
  return [...m].map(([name, v]) => {
    const sum = v.reduce((a, b) => a + b, 0);
    return {name, n: v.length, mean: sum / v.length, adjusted: (sum + 5 * mid) / (v.length + 5)};
  }).sort((a, b) => b.adjusted - a.adjusted);
}
export const lookOf = (p: Post) => { const v = p.visuals?.[0]; return !v ? 'text only' : v.kind === 'ai' && !v.usedFallback ? `AI: ${v.style}` : v.usedFallback ? `graphic: ${v.fallback?.template}` : v.kind === 'graphic' ? `graphic: ${v.template}` : v.kind; };
export const measured = (db: Db) => db.posts("status = 'published' AND metrics IS NOT NULL").filter((p) => score(p) !== null);

const nearest = (time: string, pool: string[]) => pool.reduce((a, b) => (Math.abs(minutes(b) - minutes(time)) < Math.abs(minutes(a) - minutes(time)) ? b : a));
/** Today's posting times. Fixed until every starting time has enough results, then one weak time at a time makes room for a new one. */
export function slotsFor(db: Db, s: Settings): string[] {
  const g = groups(measured(db), (p) => nearest(berlinTime(new Date(p.sentAt!)), s.slotPool));
  const n = (t: string) => g.find((x) => x.name === t)?.n ?? 0;
  if (!s.slots.every((t) => n(t) >= s.resultsPerSlotBeforeTuning)) return s.slots;
  const value = (t: string) => g.find((x) => x.name === t)?.adjusted ?? 0;
  const out: string[] = [];
  const free = (t: string) => out.every((x) => Math.abs(minutes(x) - minutes(t)) >= s.minGapMinutes);
  const tested = s.slotPool.filter((t) => n(t) >= s.resultsPerSlotBeforeTuning).sort((a, b) => value(b) - value(a));
  for (const t of tested) if (out.length < s.slots.length - 1 && free(t)) out.push(t);
  for (const t of [...s.slotPool].sort((a, b) => n(a) - n(b))) if (out.length < s.slots.length && !out.includes(t) && free(t)) out.push(t);
  for (const t of tested) if (out.length < s.slots.length && !out.includes(t) && free(t)) out.push(t);
  return out.sort();
}

/** Chance that a difference this large appears by luck alone (shuffles the results 4000 times) */
export function luck(a: number[], b: number[]): number {
  const mean = (v: number[]) => v.reduce((x, y) => x + y, 0) / v.length;
  const real = Math.abs(mean(a) - mean(b));
  const all = [...a, ...b];
  let seed = 42, hits = 0;
  const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32);
  for (let r = 0; r < 4000; r++) {
    for (let i = all.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [all[i], all[j]] = [all[j], all[i]]; }
    if (Math.abs(mean(all.slice(0, a.length)) - mean(all.slice(a.length))) >= real - 1e-12) hits++;
  }
  return hits / 4000;
}
export function judgeExperiments(db: Db): {name: string; question: string; counts: Record<string, number>; result: string | null}[] {
  return (db.sql.prepare('SELECT * FROM experiments').all() as any[]).map((e) => {
    const variants = JSON.parse(e.variants) as string[];
    const posts = db.posts('experiment = ?', e.name);
    const v = variants.map((x) => posts.filter((p) => p.variant === x).map(score).filter((n): n is number => n !== null));
    let result: string | null = e.result;
    if (!e.endedAt && variants.length === 2 && v.every((x) => x.length >= 10)) {
      const p = luck(v[0], v[1]);
      const mean = (x: number[]) => x.reduce((a, b) => a + b, 0) / x.length;
      const best = mean(v[0]) >= mean(v[1]) ? 0 : 1;
      const enough = v.every((x) => x.length >= 25);
      if (p < 0.05) result = `"${variants[best]}" works better (chance of pure luck: ${(p * 100).toFixed(1)}%)`;
      else if (enough) result = 'no clear difference after 25 posts each';
      if (result) db.sql.prepare('UPDATE experiments SET result = ?, endedAt = ? WHERE name = ?').run(result, new Date().toISOString(), e.name);
    }
    return {name: e.name, question: e.question, counts: Object.fromEntries(variants.map((x, i) => [x, v[i].length])), result};
  });
}
