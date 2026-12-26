// Checks new texts and puts them into the calendar.
import type {Settings} from './config.ts';
import type {Db, Draft, Post} from './db.ts';
import {slotsFor} from './learn.ts';
import {similarity, styleProblems, TOO_SIMILAR, xLength} from './text.ts';
import {addDays, berlin, berlinDate, clock, minutes, weekday} from './time.ts';

export const ACTIVE = "status IN ('planned','sending','scheduled')";
const FORMATS = ['short', 'insight', 'question', 'fact', 'list', 'image', 'thread'];

export function draftProblems(db: Db, s: Settings, d: Draft, ownId?: number): string[] {
  const out: string[] = [];
  const texts = Array.isArray(d.texts) ? d.texts : [];
  if (!s.topics[d.topic]) out.push(`unknown topic "${d.topic}"`);
  if (!FORMATS.includes(d.format)) out.push(`unknown format "${d.format}"`);
  if (!texts.length || texts.some((t) => typeof t !== 'string' || !t.trim())) return [...out, 'empty text'];
  if ((d.format === 'thread') !== texts.length > 1) out.push('only threads have several parts, and they need them');
  if (d.format === 'thread' && (texts.length < 3 || texts.length > 9)) out.push('a thread needs 3 to 9 parts');
  if ((d.format === 'image') !== !!d.card && d.format !== 'thread') out.push('image posts need a card, others must not have one');
  if (d.card && !d.card.alt?.trim()) out.push('the image has no description for blind readers');
  texts.forEach((t, i) => { const n = xLength(t); if (n > 280) out.push(`${texts.length > 1 ? `part ${i + 1} is` : 'it is'} too long (${n}/280)`); });
  out.push(...styleProblems([...texts, d.card?.title, d.card?.body, ...(d.card?.items ?? [])].filter(Boolean).join('\n'), {personalOk: d.personal}));
  const sources = d.sources ?? [];
  if (sources.some((x) => !/^https:\/\/\S+$/.test(x.url ?? '') || !x.claim)) out.push('a source is incomplete');
  if (d.verified === 'unverified' || !d.verified) out.push('its facts are not confirmed yet');
  if (d.verified === 'confirmed' && !sources.length) out.push('marked as confirmed, but has no source');
  // a post with numbers and no source is a claim nobody checked
  if (d.verified === 'opinion' && !sources.length && /\d{3,}|\d\s?%|[€$£]\s?\d|\d\s?(euro|percent|million|billion)/i.test(texts.join(' ').replace(/\b20[2-3]\d\b/g, ''))) out.push('has figures but no source');
  for (const p of db.posts("status NOT IN ('rejected','expired')")) {
    if (p.id === ownId) continue;
    const sim = similarity(texts.join(' '), p.texts.join(' '));
    if (sim >= TOO_SIMILAR) { out.push(`too close to post ${p.id} (${Math.round(sim * 100)}% the same)`); break; }
  }
  return [...new Set(out)];
}

/** Adds texts. Clean ones go to the calendar, others wait for the owner in "review". */
export function addDrafts(db: Db, s: Settings, drafts: Draft[]): {added: number; review: number; refused: string[]} {
  const r = {added: 0, review: 0, refused: [] as string[]};
  for (const d of drafts) {
    const problems = draftProblems(db, s, d);
    const name = `"${String(d.texts?.[0] ?? '').slice(0, 60)}"`;
    if (problems.some((p) => /too close|empty text|unknown/.test(p))) { r.refused.push(`${name}: ${problems.join(', ')}`); continue; }
    try { db.addPost({...d, status: problems.length ? 'review' : 'planned', problems}); } catch (e) {
      if (!/UNIQUE/.test(String(e))) throw e;
      r.refused.push(`${name}: exactly this text already exists`); continue;
    }
    problems.length ? r.review++ : r.added++;
  }
  return r;
}

/** The same shift every time for the same slot, so that plans are stable but not on the exact minute */
function jitter(date: string, slot: string, max: number): number {
  let h = 2166136261;
  for (const c of date + slot) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0;
  return (h % (2 * max + 1)) - max;
}
const weekOf = (date: string) => addDays(date, -((weekday(date) + 6) % 7));

/** Gives every free post a time in the next days. Never moves a post that already has one. */
export function fillCalendar(db: Db, s: Settings, now = new Date()): number {
  const today = berlinDate(now);
  const soon = now.getTime() + 20 * 60000;
  return db.tx(() => {
    for (const p of db.posts("status = 'planned'")) {
      if (p.validUntil && p.validUntil < today) { db.setPost(p.id, {status: 'expired', dueAt: null, note: 'its date has passed'}); continue; }
      // the computer was off, or publishing was not allowed yet: find a new time
      if (p.dueAt && Date.parse(p.dueAt) < now.getTime() + 5 * 60000) db.setPost(p.id, {dueAt: null, day: p.day && p.day > today ? p.day : undefined, slot: null as any});
      if (p.day && p.day < today) db.setPost(p.id, {day: null as any});
    }
    const taken = db.posts(`dueAt IS NOT NULL AND (${ACTIVE} OR status = 'published')`);
    const free = db.posts("status = 'planned' AND dueAt IS NULL");
    const count = (list: Post[], f: (p: Post) => boolean) => list.filter(f).length;
    let placed = 0;
    for (let i = 0; i < s.queueDays + 1 && free.length; i++) {
      const date = addDays(today, i);
      // look at eight days so that a full week is always ready, but place today's rest first
      const slots = slotsFor(db, s);
      const onDay = () => taken.filter((p) => berlinDate(new Date(p.dueAt!)) === date);
      for (const slot of slots) {
        if (!free.length || onDay().length >= Math.min(s.postsPerDay.target, s.postsPerDay.max)) break;
        const due = berlin(date, clock(Math.min(23 * 60 + 30, Math.max(6 * 60, minutes(slot) + jitter(date, slot, s.jitterMinutes)))));
        if (due.getTime() < soon || taken.some((p) => Math.abs(Date.parse(p.dueAt!) - due.getTime()) < (s.minGapMinutes - 2 * s.jitterMinutes) * 60000)) continue;
        const week = taken.filter((p) => weekOf(berlinDate(new Date(p.dueAt!))) === weekOf(date));
        const before = taken.filter((p) => Date.parse(p.dueAt!) < due.getTime()).sort((a, b) => Date.parse(b.dueAt!) - Date.parse(a.dueAt!)).slice(0, 2);
        const value = (p: Post): number => {
          if (p.day && p.day !== date) return -Infinity;
          if (p.slot && p.slot !== slot) return p.day === date && !slots.includes(p.slot) ? 50 : -Infinity;
          if (p.validUntil && p.validUntil < date) return -Infinity;
          if (p.format === 'thread') {
            if (slot !== s.threadSlot && slots.includes(s.threadSlot)) return -Infinity;
            if (count(week, (x) => x.format === 'thread') >= s.threadsPerWeek || onDay().some((x) => x.format === 'thread')) return -Infinity;
          }
          let v = p.day ? 100 : 0;
          if (p.format === 'thread') v += 20;
          if (p.validUntil) v += 15 - Math.min(10, (Date.parse(p.validUntil) - Date.parse(date)) / 864e5);
          if (before[0]?.topic === p.topic) v -= 12;
          if (before[1]?.topic === p.topic) v -= 4;
          if (before[0]?.format === p.format) v -= 8;
          v -= 6 * count(onDay(), (x) => x.topic === p.topic) + 5 * count(onDay(), (x) => x.format === p.format);
          if (p.format === 'image' && count(onDay(), (x) => x.format === 'image') >= 2) v -= 100;
          if (p.format === 'image' && !onDay().some((x) => x.format === 'image')) v += 5;
          return v + 4 * ((s.topics[p.topic]?.share ?? 0) * (week.length + 1) - count(week, (x) => x.topic === p.topic)) - p.id / 1000;
        };
        const best = free.map((p) => ({p, v: value(p)})).filter((x) => x.v > -50).sort((a, b) => b.v - a.v)[0]?.p;
        if (!best) continue;
        best.dueAt = due.toISOString();
        db.setPost(best.id, {dueAt: best.dueAt});
        free.splice(free.indexOf(best), 1);
        taken.push(best);
        placed++;
      }
    }
    return placed;
  });
}

/** How many texts are missing for a full week */
export function missing(db: Db, s: Settings, now = new Date()): number {
  const end = berlin(addDays(berlinDate(now), s.queueDays), '23:59').getTime();
  const have = db.posts(ACTIVE).filter((p) => !p.dueAt || (Date.parse(p.dueAt) > now.getTime() && Date.parse(p.dueAt) <= end)).length;
  return Math.max(0, s.postsPerDay.target * s.queueDays - have);
}
