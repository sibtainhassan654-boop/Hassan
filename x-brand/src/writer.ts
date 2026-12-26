// Lets Claude Code on this computer research, write and fact-check. It uses your normal Claude plan, no extra key.
import {spawn} from 'node:child_process';
import {existsSync, mkdirSync, readFileSync} from 'node:fs';
import {join} from 'node:path';
import {DATA, ROOT, type Settings} from './config.ts';
import type {Db, Draft} from './db.ts';
import {groups, judgeExperiments, measured} from './learn.ts';
import {addDrafts, missing} from './plan.ts';
import {berlinDate} from './time.ts';

/** Runs Claude with web search only (or with no tools at all). It cannot touch files, run commands or see your keys. */
export function askClaude(s: Settings, prompt: string, web: boolean): Promise<string> {
  const dir = join(DATA, 'writer');
  mkdirSync(dir, {recursive: true});
  const tools = web ? 'WebSearch,WebFetch' : '';
  const args = ['-p', '--output-format', 'json', '--strict-mcp-config', '--setting-sources', 'user', '--tools', tools, ...(web ? ['--allowedTools', tools] : [])];
  const env = {...process.env};
  for (const k of ['BUFFER_API_KEY', 'X_BEARER_TOKEN', 'NOTIFY_WEBHOOK_URL']) delete env[k];
  const win = process.platform === 'win32';
  // Windows needs a shell for claude.cmd. Every part is fixed text; the prompt itself goes through stdin.
  const child = win ? spawn([s.writer.command, ...args.map((a) => (a ? a : '""'))].join(' '), {shell: true, cwd: dir, env, windowsHide: true}) : spawn(s.writer.command, args, {cwd: dir, env});
  return new Promise((ok, bad) => {
    let out = '', err = '';
    const timer = setTimeout(() => { child.kill(); bad(new Error('Claude took too long')); }, s.writer.timeoutMinutes * 60000);
    child.stdout.on('data', (d) => (out += d));
    child.stderr.on('data', (d) => (err += d));
    child.stdin.on('error', () => {});
    child.on('error', () => { clearTimeout(timer); bad(new Error('Claude Code was not found. Install it and sign in once.')); });
    child.on('close', (code) => {
      clearTimeout(timer);
      try {
        const j = JSON.parse(out) as {result?: string; is_error?: boolean};
        if (!j.is_error && j.result) return ok(j.result);
        bad(new Error(`Claude: ${(j.result ?? 'no answer').slice(0, 200)}`));
      } catch { bad(new Error(`Claude ended with code ${code}: ${(err || out).slice(0, 200)}`)); }
    });
    child.stdin.end(prompt);
  });
}
/** Finds the JSON in an answer, with or without text around it */
export function jsonFrom<T>(text: string): T {
  for (const m of [...text.matchAll(/```(?:json)?\s*([\s\S]*?)```/g)].map((x) => x[1]).reverse().concat(text)) {
    const from = m.search(/[[{]/);
    const to = Math.max(m.lastIndexOf(']'), m.lastIndexOf('}'));
    if (from >= 0 && to > from) try { return JSON.parse(m.slice(from, to + 1)); } catch { /* next */ }
  }
  throw new Error('Claude gave no usable list');
}
/** Fills {{NAMES}} in one pass, so that nothing inside a value can act as a placeholder */
export const promptFile = (name: string, values: Record<string, string>) =>
  readFileSync(join(ROOT, 'prompts', name), 'utf8').replace(/\{\{(\w+)\}\}/g, (all, k: string) => values[k] ?? all);
/** Things about the owner that may be used in posts. Written by the owner, private. */
export function profile(): string {
  const f = join(DATA, 'profile.md');
  return existsSync(f) ? readFileSync(f, 'utf8').trim() : 'No facts given yet. Write no personal experiences at all.';
}

export function writerBrief(db: Db, s: Settings, n: number, now = new Date()): string {
  const m = measured(db);
  const list = (g: {name: string; n: number; adjusted: number}[]) => g.length ? g.map((x) => `${x.name}: ${x.adjusted.toFixed(2)} (${x.n} posts)`).join('; ') : 'no results yet';
  const recent = db.posts("status NOT IN ('expired')").slice(-90);
  const week = recent.slice(-42);
  const have = (f: (p: Draft) => boolean) => week.filter(f).length;
  const wanted = Object.entries(s.topics).map(([k, t]) => ({k, t, gap: Math.round(t.share * (week.length + n)) - have((p) => p.topic === k)}));
  const threads = db.posts("format = 'thread' AND status IN ('planned','sending','scheduled')").length;
  const best = [...m].sort((a, b) => (b.metrics!.reactions ?? 0) - (a.metrics!.reactions ?? 0)).slice(0, 5);
  const running = judgeExperiments(db).filter((e) => !e.result);
  return promptFile('write.md', {
    TODAY: berlinDate(now), COUNT: String(n), PROFILE: profile(),
    TOPICS: wanted.map((w) => `- ${w.k} (${w.t.name}): about ${Math.max(0, w.gap)}`).join('\n'),
    IMAGES: String(Math.max(1, Math.round(n / 5))), THREADS: String(Math.min(2, Math.max(0, s.threadsPerWeek - threads))),
    LEARNED: m.length < 20 ? `Only ${m.length} posts have results. Do not draw conclusions yet, keep the mix wide.`
      : `Topics: ${list(groups(m, (p) => p.topic))}\nFormats: ${list(groups(m, (p) => p.format))}\nHooks: ${list(groups(m, (p) => p.hook))}\nBest posts:\n${best.map((p) => `- ${p.texts[0]}`).join('\n')}`,
    EXPERIMENTS: running.length ? running.map((e) => `- "${e.name}": ${e.question} Variants: ${Object.keys(e.counts).join(' / ')}`).join('\n') : 'none',
    RECENT: recent.map((p) => `- [${p.topic}] ${p.texts[0].replace(/\s+/g, ' ')}`).join('\n') || 'none',
  });
}

export async function writeMore(db: Db, s: Settings, say: (l: string) => void, ask: typeof askClaude = askClaude): Promise<void> {
  if (!s.writer.enabled) return;
  const n = Math.min(12, missing(db, s));
  if (!n) return;
  say(`writing ${n} new posts`);
  const drafts = jsonFrom<Draft[]>(await ask(s, writerBrief(db, s, n), true));
  if (!Array.isArray(drafts) || !drafts.length) throw new Error('Claude wrote no posts');
  // a second, separate look: this one only tries to prove the facts wrong
  const checks = jsonFrom<{index: number; verdict: string; reason?: string}[]>(await ask(s, promptFile('verify.md', {TODAY: berlinDate(new Date()), POSTS: JSON.stringify(drafts.map((d, index) => ({index, texts: d.texts, card: d.card, sources: d.sources})), null, 1)}), true));
  const allowPersonal = existsSync(join(DATA, 'profile.md'));
  const clean = drafts.map((d, i): Draft => {
    const v = checks.find((x) => x.index === i);
    const verified = v?.verdict === 'confirmed' ? 'confirmed' : v?.verdict === 'opinion' ? 'opinion' : 'unverified';
    // the first Claude never decides itself that a fact is confirmed
    return {topic: d.topic, format: d.format, texts: d.texts, hook: d.hook, sources: d.sources, card: d.card, validUntil: d.validUntil, day: d.day, experiment: d.experiment, variant: d.variant, personal: allowPersonal && !!d.personal, verified, note: v?.reason};
  });
  const r = addDrafts(db, s, clean);
  say(`${r.added} good, ${r.review} for your review, ${r.refused.length} refused`);
  for (const x of r.refused) db.log('info', `refused ${x}`);
}
