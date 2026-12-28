// Lets Claude Code on this computer research, write and fact-check. It uses your normal Claude plan, no extra key.
import {spawn} from 'node:child_process';
import {copyFileSync, existsSync, mkdirSync, readFileSync, rmSync} from 'node:fs';
import {extname, join} from 'node:path';
import {DATA, ROOT, type Settings} from './config.ts';
import type {Db, Draft, Visual} from './db.ts';
import {STYLES} from './images/prompt.ts';
import {groups, judgeExperiments, lookOf, measured} from './learn.ts';
import {addDrafts, draftProblems, missing, missingRoles} from './plan.ts';
import {DIAGRAM_NAMES, TEMPLATE_INFO} from './templates.ts';
import {berlinDate} from './time.ts';

/** Runs Claude with web search only (or with no tools at all). It cannot touch files, run commands or see your keys. */
export function askClaude(s: Settings, prompt: string, web: boolean | 'look'): Promise<string> {
  const dir = join(DATA, 'writer');
  mkdirSync(dir, {recursive: true});
  // 'look' = may open a picture that lies in its own folder, nothing else
  const tools = web === 'look' ? 'Read' : web ? 'WebSearch,WebFetch' : '';
  const args = ['-p', '--output-format', 'json', '--strict-mcp-config', '--setting-sources', 'user', '--tools', tools, ...(web ? ['--allowedTools', tools] : [])];
  const env = {...process.env};
  for (const k of ['BUFFER_API_KEY', 'GEMINI_API_KEY', 'X_BEARER_TOKEN', 'NOTIFY_WEBHOOK_URL']) delete env[k];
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
export function profile(raw = false): string {
  const f = join(DATA, 'profile.md');
  return existsSync(f) ? readFileSync(f, 'utf8').trim() : raw ? '' : 'No facts given yet. Write no personal experiences at all.';
}

export function writerBrief(db: Db, s: Settings, n: number, now = new Date(), only?: string): string {
  const m = measured(db);
  const list = (g: {name: string; n: number; adjusted: number}[]) => g.length ? g.map((x) => `${x.name}: ${x.adjusted.toFixed(2)} (${x.n} posts)`).join('; ') : 'no results yet';
  const recent = db.posts("status NOT IN ('expired') AND topic <> 'other'").slice(-90);
  const week = recent.slice(-42);
  const have = (f: (p: Draft) => boolean) => week.filter(f).length;
  const wanted = Object.entries(s.topics).filter(([, t]) => t.share > 0).map(([k, t]) => ({k, t, gap: Math.round(t.share * (week.length + n)) - have((p) => p.topic === k)}));
  const threads = db.posts("format = 'thread' AND status IN ('planned','sending','scheduled')").length;
  const best = [...m].sort((a, b) => (b.metrics!.reactions ?? 0) - (a.metrics!.reactions ?? 0)).slice(0, 5);
  const running = judgeExperiments(db).filter((e) => !e.result);
  return promptFile('write.md', {
    TODAY: berlinDate(now), COUNT: String(n), PROFILE: profile(),
    TOPICS: only ? `- ${only} (${s.topics[only].name}): all of them` : wanted.map((w) => `- ${w.k} (${w.t.name}): about ${Math.max(0, w.gap)}`).join('\n'),
    ROLES: (() => { const m = missingRoles(db, s); const names = {text: 'text only', graphic: 'graphic (free template)', cinematic: 'AI image', analysis: 'visual analysis: palette, camera drawing, licensed photo or short animation'}; return Object.entries(m).filter(([, x]) => x).map(([k, x]) => `- ${names[k as keyof typeof names]}: up to ${x}`).join('\n') || '- a balanced mix'; })(),
    TEMPLATES: Object.entries(TEMPLATE_INFO).map(([k, v]) => `- ${k}: ${v}`).join('\n'), DIAGRAMS: DIAGRAM_NAMES.join(', '), STYLES: Object.entries(STYLES).map(([k, v]) => `- ${k}: ${v.look}`).join('\n'), THREADS: String(Math.min(2, Math.max(0, s.threadsPerWeek - threads))),
    LEARNED: m.length < 20 ? `Only ${m.length} posts have results. Do not draw conclusions yet, keep the mix wide.`
      : `Topics: ${list(groups(m, (p) => p.topic))}\nFormats: ${list(groups(m, (p) => p.format))}\nHooks: ${list(groups(m, (p) => p.hook))}\nLooks: ${list(groups(m, lookOf))}\nBest posts:\n${best.map((p) => `- ${p.texts[0]}`).join('\n')}`,
    EXPERIMENTS: running.length ? running.map((e) => `- "${e.name}": ${e.question} Variants: ${Object.keys(e.counts).join(' / ')}`).join('\n') : 'none',
    RECENT: recent.map((p) => `- [${p.topic}] ${p.texts[0].replace(/\s+/g, ' ')}`).join('\n') || 'none',
  });
}

export interface Verdict {index: number; verdict: string; reason?: string; badVersions?: string[]}
export const verdictOf = (v?: Verdict): Draft['verified'] => (v?.verdict === 'confirmed' ? 'confirmed' : v?.verdict === 'opinion' ? 'opinion' : 'unverified');
/** Pictures and prices are made here, never taken from the text of an answer */
export const cleanVisuals = (v?: Visual[]): Visual[] => (Array.isArray(v) ? v : []).map(({kind, part, template, aspect, data, prompt, style, commons, alt, fallback}) => ({kind, part, template, aspect, data, prompt, style, commons, alt, fallback}));

/** A separate Claude tries to prove every claim wrong, in the text and inside the graphics */
export async function factCheck(s: Settings, drafts: Pick<Draft, 'texts' | 'card' | 'visuals' | 'sources' | 'topic' | 'about' | 'options'>[], ask: typeof askClaude = askClaude): Promise<Verdict[]> {
  const posts = drafts.map((d, index) => ({index, topic: d.topic, texts: d.options?.length ? d.options.map((o) => `[${o.stance}] ${o.text}`) : d.texts, declared: d.about && {facts: d.about.facts, guessesAndOpinions: d.about.speculation, originOfVideo: d.about.authentic || undefined, seenInFrames: d.about.seen}, graphics: d.card ?? (d.visuals ?? []).map((v) => ({shows: v.data, caption: v.kind === 'ai' ? undefined : v.alt, replacement: v.fallback?.data})), sources: d.sources}));
  const r = jsonFrom<Verdict[]>(await ask(s, promptFile('verify.md', {TODAY: berlinDate(new Date()), POSTS: JSON.stringify(posts, null, 1)}), true));
  if (!Array.isArray(r)) throw new Error('the fact check gave no usable answer');
  return r;
}
/** Checks posts again whose facts changed or were never confirmed. A post that fails stays out of the calendar. */
export async function recheck(db: Db, s: Settings, ids?: number[], ask: typeof askClaude = askClaude): Promise<{passed: number; failed: number}> {
  const list = (ids ? ids.map((id) => db.getPost(id)).filter((p) => !!p) : db.posts("status = 'review' AND note = 'waiting for a new fact check'")).filter((p) => ['review', 'planned'].includes(p.status)).slice(0, 12);
  const r = {passed: 0, failed: 0};
  if (!list.length) return r;
  const verdicts = await factCheck(s, list, ask);
  for (const [i, old] of list.entries()) {
    const p = db.getPost(old.id)!;
    // edited or sent while the check was running: this verdict is about another text
    if (JSON.stringify([p.texts, p.visuals]) !== JSON.stringify([old.texts, old.visuals]) || !['review', 'planned'].includes(p.status)) continue;
    const v = verdicts.find((x) => x.index === i), verified = verdictOf(v);
    const problems = draftProblems(db, s, {...p, verified}, p.id);
    db.setPost(p.id, {checkedAt: new Date().toISOString(), verified, note: v?.reason ?? 'no verdict', problems, status: problems.length ? 'review' : 'planned', ...(problems.length ? {dueAt: null} : {})});
    verified === 'unverified' ? r.failed++ : r.passed++;
  }
  return r;
}
/** Looks at an AI picture before it may be used */
export async function inspectImage(s: Settings, file: string, idea: string): Promise<{ok: boolean; reason: string}> {
  const dir = join(DATA, 'writer'), name = `look-${Date.now()}${extname(file)}`;
  mkdirSync(dir, {recursive: true});
  copyFileSync(file, join(dir, name));
  try {
    const a = jsonFrom<{ok: boolean; reason: string}>(await askClaude(s, promptFile('inspect.md', {FILE: name, IDEA: idea}), 'look'));
    return {ok: a.ok === true, reason: String(a.reason ?? '').slice(0, 300)};
  } finally { rmSync(join(dir, name), {force: true}); }
}

export async function writeMore(db: Db, s: Settings, say: (l: string) => void, ask: typeof askClaude = askClaude, only?: string): Promise<void> {
  if (!s.writer.enabled) return;
  if (only && !s.topics[only]) throw new Error(`unknown topic "${only}"`);
  const n = only ? 3 : Math.min(12, missing(db, s));
  if (!n) return;
  say(`writing ${n} new posts`);
  const drafts = jsonFrom<Draft[]>(await ask(s, writerBrief(db, s, n, new Date(), only), true));
  if (!Array.isArray(drafts) || !drafts.length) throw new Error('Claude wrote no posts');
  // a second, separate look: this one only tries to prove the facts wrong
  const checks = await factCheck(s, drafts, ask);
  const allowPersonal = existsSync(join(DATA, 'profile.md'));
  const clean = drafts.map((d, i): Draft => {
    const v = checks.find((x) => x.index === i);
    // the first Claude never decides itself that a fact is confirmed
    return {topic: d.topic, format: d.format, texts: d.texts, hook: d.hook, sources: d.sources, card: d.card, visuals: cleanVisuals(d.visuals), validUntil: d.validUntil, day: d.day, experiment: d.experiment, variant: d.variant, personal: allowPersonal && !!d.personal, verified: verdictOf(v), note: v?.reason};
  });
  const r = addDrafts(db, s, clean);
  say(`${r.added} good, ${r.review} for your review, ${r.refused.length} refused`);
  for (const x of r.refused) db.log('info', `refused ${x}`);
}
