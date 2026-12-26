// One run: read results, learn, write, plan, send to Buffer, look after replies, report.
import {closeSync, existsSync, mkdirSync, openSync, readFileSync, statSync, unlinkSync, writeSync} from 'node:fs';
import {join} from 'node:path';
import {BufferError, postInput, type Account, type BufferApi, type Remote, type XChannel} from './buffer.ts';
import {DATA, type Settings} from './config.ts';
import type {Db, Post, Visual} from './db.ts';
import {judgeExperiments} from './learn.ts';
import type {Notify} from './notify.ts';
import {budgetAlert} from './images/budget.ts';
import {ACTIVE, draftProblems, fillCalendar} from './plan.ts';
import {altOf, MEDIA, prepareVisuals, usesAi, type MakeOptions} from './visuals.ts';
import {normal} from './text.ts';

export interface Ctx {db: Db; s: Settings; buffer: BufferApi; notify: Notify; say: (line: string) => void; now?: () => Date}
export const nowOf = (c: Ctx) => c.now?.() ?? new Date();

// ---- switches. They live in the database and are read again before every single send.
export const mode = (db: Db): 'stopped' | 'paused' | 'waiting' | 'on' =>
  db.get('stopped') === '1' ? 'stopped' : db.get('paused') === '1' ? 'paused' : db.get('approved') ? 'on' : 'waiting';

/** Two runs at the same time could send a post twice */
export async function withLock<T>(f: () => Promise<T>): Promise<T | undefined> {
  mkdirSync(DATA, {recursive: true});
  const file = join(DATA, 'run.lock');
  if (existsSync(file)) {
    const pid = Number(readFileSync(file, 'utf8')) || 0;
    let alive = false;
    try { process.kill(pid, 0); alive = pid > 0; } catch (e) { alive = (e as NodeJS.ErrnoException).code === 'EPERM'; }
    if (alive && Date.now() - statSync(file).mtimeMs < 3 * 36e5) return undefined;
    unlinkSync(file);
  }
  let fd: number;
  try { fd = openSync(file, 'wx'); } catch { return undefined; }
  writeSync(fd, String(process.pid)); closeSync(fd);
  try { return await f(); } finally { try { unlinkSync(file); } catch { /* already gone */ } }
}

/** Tells about the same problem once a day at most */
export async function warnOnce(c: Ctx, key: string, title: string, text: string) {
  const mark = `${nowOf(c).toISOString().slice(0, 10)} ${text}`;
  if (c.db.get(`warned:${key}`) === mark) return;
  c.db.set(`warned:${key}`, mark);
  await c.notify(title, text);
}

export function pickChannel(a: Account, s: Settings, db: Db): XChannel | undefined {
  const want = process.env.X_CHANNEL_ID?.trim() || db.get('channelId');
  if (want) return a.x.find((x) => x.id === want);
  return a.x.length === 1 ? a.x[0] : a.x.find((x) => s.handle && x.name.toLowerCase() === s.handle.replace(/^@/, '').toLowerCase());
}

export async function connect(c: Ctx): Promise<{account: Account; channel?: XChannel}> {
  const account = await c.buffer.account();
  const channel = pickChannel(account, c.s, c.db);
  c.db.set('account', JSON.stringify({at: nowOf(c).toISOString(), channelLimit: account.channelLimit, channelCount: account.channelCount, scheduledLimit: account.scheduledLimit, threadLimit: account.threadLimit, others: account.others, x: account.x}));
  if (!channel) {
    const why = account.x.length > 1 ? 'Several X accounts are connected. Put the right one into X_CHANNEL_ID.'
      : c.db.get('channelId') ? 'The X account is no longer in Buffer. Connect it again at https://publish.buffer.com.'
      : `X is not connected to Buffer yet.${account.channelCount >= account.channelLimit ? ` All ${account.channelLimit} channels of your Buffer plan are in use.` : ' Connect it at https://publish.buffer.com.'}`;
    await warnOnce(c, 'channel', 'X account missing', why);
    return {account};
  }
  c.db.set('channelName', channel.name);
  if (!channel.connected || channel.problem) await warnOnce(c, 'channel', `X account @${channel.name}`, channel.problem ?? 'not connected');
  return {account, channel};
}

/** Brings our list up to date with what really happened in Buffer */
export async function sync(c: Ctx, channel: XChannel): Promise<Remote[]> {
  const remote = await c.buffer.posts(channel.id);
  const byId = new Map(remote.map((r) => [r.id, r]));
  const used = new Set(c.db.posts('bufferId IS NOT NULL').map((p) => p.bufferId));
  // answers that got lost: look for the post before anything is sent again
  for (const p of c.db.posts("status = 'sending'")) {
    const twin = remote.find((r) => !used.has(r.id) && normal(r.text) === normal(p.texts[0]) && r.dueAt && Math.abs(Date.parse(r.dueAt) - Date.parse(p.dueAt!)) < 120000);
    if (twin) { used.add(twin.id); c.db.setPost(p.id, {status: 'scheduled', bufferId: twin.id, error: null}); } else c.db.setPost(p.id, {status: 'planned'});
  }
  // posts that another computer or an older copy of this database already sent: take them over, never send them again
  for (const p of c.db.posts("bufferId IS NULL AND status IN ('planned','review','failed','expired')")) {
    const twin = remote.find((r) => !used.has(r.id) && ['scheduled', 'sending', 'sent'].includes(r.status) && normal(r.text) === normal(p.texts[0]));
    if (twin) { used.add(twin.id); c.db.setPost(p.id, {status: 'scheduled', bufferId: twin.id, dueAt: twin.dueAt ?? twin.sentAt, channelId: channel.id, error: null}); }
  }
  for (const p of c.db.posts("bufferId IS NOT NULL AND status IN ('scheduled','published')")) {
    const r = byId.get(p.bufferId!);
    if (!r) {
      if (p.status === 'scheduled' && Date.parse(p.dueAt!) > Date.now() - 25 * 864e5) c.db.setPost(p.id, {status: 'rejected', note: 'deleted in Buffer'});
      continue;
    }
    if (r.status === 'sent') {
      const change: Partial<Post> = {status: 'published', sentAt: r.sentAt ?? r.dueAt, link: r.link, error: null};
      if (r.metrics && r.metricsAt && r.metricsAt !== p.metricsAt) {
        Object.assign(change, {metrics: r.metrics, metricsAt: r.metricsAt});
        c.db.sql.prepare('INSERT OR REPLACE INTO metric_history VALUES (?, ?, ?)').run(p.id, r.metricsAt, JSON.stringify(r.metrics));
      }
      c.db.setPost(p.id, change);
    } else if (r.status === 'error') {
      if (p.status === 'scheduled') {
        c.db.setPost(p.id, {status: 'failed', error: r.error ?? 'X refused the post'});
        await c.notify('A post failed on X', `Post ${p.id}: ${r.error ?? 'no reason given'}`);
      }
    } else if (r.status === 'scheduled') {
      // the owner may have changed time or text in the Buffer app
      const change: Partial<Post> = {};
      if (r.dueAt && r.dueAt !== p.dueAt) change.dueAt = r.dueAt;
      if (p.texts.length === 1 && r.text && r.text !== p.texts[0]) change.texts = [r.text];
      if (Object.keys(change).length) try { c.db.setPost(p.id, change); } catch { delete change.texts; if (change.dueAt) c.db.setPost(p.id, change); }
    }
  }
  // posts made by hand: remember them, so that nothing similar follows
  for (const r of remote) {
    if (used.has(r.id) || r.status !== 'sent' || !r.text) continue;
    try {
      const id = c.db.addPost({topic: 'other', format: 'short', texts: [r.text], status: 'published', note: 'posted by hand', verified: 'opinion'});
      c.db.setPost(id, {bufferId: r.id, dueAt: r.dueAt, sentAt: r.sentAt, link: r.link, metrics: r.metrics, metricsAt: r.metricsAt, channelId: channel.id});
    } catch { /* same text already known */ }
  }
  return remote;
}

/** "steps" animations are complete near the end, the others show their drawing after four seconds */
const coverOf = (v: Visual) => (v.kind === 'video' ? (v.template === 'steps' ? 2500 + (v.data?.steps?.length ?? 2) * 4000 - 300 : 4000) : undefined);
const typeOf = (file: string) => (file.endsWith('.mp4') ? 'video' as const : 'image' as const);
/** AI pictures are always disclosed, whatever the setting for texts says */
const aiLabel = (c: Ctx, p: Post) => c.s.aiLabel || usesAi(p.visuals);
const pictureReady = (p: Post) => p.visuals.every((v) => v.file && existsSync(join(MEDIA, v.file)));
/** What createPost would get, without sending */
export function preview(c: Ctx, p: Post, channelId: string) {
  return postInput({channelId, texts: p.texts, dueAt: p.dueAt!, media: p.visuals.map((v) => ({part: v.part ?? 0, type: typeOf(v.file ?? ''), id: `(${v.file ?? 'not made yet'})`, alt: altOf(v)})), aiLabel: aiLabel(c, p), quoteId: p.quoteId ?? undefined});
}

/** Fills Buffer up to the limit of the plan, next posts first */
export async function push(c: Ctx, account: Account, channel: XChannel, remote: Remote[], dry: boolean, only?: number): Promise<{sent: number; open: number}> {
  const waiting = remote.filter((r) => r.status === 'scheduled' || r.status === 'sending');
  let room = account.scheduledLimit - waiting.length;
  const threadIds = new Set(c.db.posts("format = 'thread' AND status = 'scheduled'").map((p) => p.bufferId));
  let threads = account.threadLimit - waiting.filter((r) => threadIds.has(r.id)).length;
  const soon = nowOf(c).getTime() + 5 * 60000;
  const list = c.db.posts("status = 'planned' AND dueAt IS NOT NULL").filter((p) => Date.parse(p.dueAt!) > soon && (only === undefined || p.id === only));
  let sent = 0;
  if (list.length && room > 0 && await c.buffer.atLimit(channel.id, list[0].dueAt!)) { c.say("X's posting limit is reached for now. The next run tries again."); return {sent, open: list.length}; }
  for (const p of list) {
    if (room <= 0) break;
    if (p.format === 'thread' && threads <= 0) continue;
    const problems = draftProblems(c.db, c.s, p, p.id);
    if (problems.length) { if (!dry) c.db.setPost(p.id, {status: 'review', dueAt: null, problems}); c.say(`post ${p.id} goes back to review: ${problems.join(', ')}`); continue; }
    if (!pictureReady(p) && !dry) { c.say(`post ${p.id} waits for its picture`); continue; }
    if (dry) { preview(c, p, channel.id); c.say(`would schedule post ${p.id} for ${p.dueAt}${p.visuals.length ? ` with ${p.visuals.map((v) => v.file ?? 'picture still to be made').join(', ')}` : ''}: ${p.texts[0].replace(/\s+/g, ' ').slice(0, 60)}`); sent++; room--; if (p.format === 'thread') threads--; continue; }
    if (mode(c.db) !== 'on') { c.say('stopped by a switch'); break; }
    try {
      const visuals = structuredClone(p.visuals);
      for (const v of visuals) if (!v.assetId) { v.assetId = await c.buffer.upload(join(MEDIA, v.file!)); c.db.setPost(p.id, {visuals}); }
      // a click on "stop" during the upload must still count, and an edit or reject too
      if (mode(c.db) !== 'on') break;
      if (c.db.getPost(p.id)?.status !== 'planned') continue;
      c.db.setPost(p.id, {status: 'sending', attempts: p.attempts + 1, channelId: channel.id});
      const id = await c.buffer.create({channelId: channel.id, texts: p.texts, dueAt: p.dueAt!, media: visuals.map((v) => ({part: v.part ?? 0, type: typeOf(v.file!), id: v.assetId!, alt: altOf(v), cover: coverOf(v)})), aiLabel: aiLabel(c, p), quoteId: p.quoteId ?? undefined});
      c.db.setPost(p.id, {status: 'scheduled', bufferId: id, error: null});
      // "stop" was pressed while this post was on its way: take it back too
      if (mode(c.db) === 'stopped') { await pullBack(c); break; }
      sent++; room--; if (p.format === 'thread') threads--;
    } catch (e) {
      const x = e instanceof BufferError ? e : new BufferError('temporary', String((e as Error).message ?? e));
      if (x.kind === 'unknown') { c.db.setPost(p.id, {error: x.message}); c.say(`post ${p.id}: the answer got lost. The next run checks Buffer first.`); break; }
      const tries = c.db.getPost(p.id)!.attempts;
      const final = x.kind === 'invalid' || (x.kind === 'temporary' && tries >= 5);
      c.db.setPost(p.id, {status: final ? 'failed' : 'planned', error: x.message, ...(x.kind === 'invalid' && p.visuals.length ? {visuals: c.db.getPost(p.id)!.visuals.map((v) => ({...v, assetId: undefined}))} : {})});
      if (x.kind === 'limit') { c.say(`Buffer's limit is reached: ${x.message}`); break; }
      if (x.kind === 'auth') { await warnOnce(c, 'auth', 'Buffer access problem', x.message); break; }
      if (final) await c.notify('A post could not be scheduled', `Post ${p.id}: ${x.message}`);
      else { c.say(`post ${p.id}: ${x.message}. The next run tries again.`); break; }
    }
  }
  return {sent, open: c.db.posts("status = 'planned'").length};
}

/** Buffer deletes a file when no post uses it any more, so it has to be uploaded again */
export const freshUploads = (v: Visual[]): Visual[] => v.map((x) => ({...x, assetId: undefined}));
/** Takes the waiting posts back out of Buffer. Used by the emergency stop. */
export async function pullBack(c: Ctx): Promise<{back: number; failed: number}> {
  const r = {back: 0, failed: 0};
  for (const p of c.db.posts("status = 'scheduled' AND bufferId IS NOT NULL")) {
    if (Date.parse(p.dueAt!) < Date.now()) continue; // already going out
    try { await c.buffer.remove(p.bufferId!); c.db.setPost(p.id, {status: 'planned', bufferId: null, visuals: freshUploads(p.visuals)}); r.back++; } catch (e) { r.failed++; c.db.log('error', `post ${p.id} could not be taken back: ${(e as Error).message}`); }
  }
  return r;
}
export async function emergencyStop(c: Ctx) {
  c.db.set('stopped', '1'); // first the switch, then the slow part
  c.db.log('warning', 'emergency stop');
  const r = await pullBack(c);
  if (r.failed) await c.notify('Emergency stop is not complete', `${r.failed} posts are still in Buffer. Pause the queue at https://publish.buffer.com.`);
  return r;
}

export interface RunOptions {dry?: boolean; light?: boolean}
/** `extra` = the steps that need Claude or the X API. They are passed in so that tests can leave them out. */
export async function run(c: Ctx, o: RunOptions, extra: {news?: () => Promise<void>; write?: () => Promise<void>; recheck?: () => Promise<void>; visuals?: Partial<MakeOptions>; engage?: (ch: XChannel | undefined) => Promise<void>; report?: () => Promise<void>} = {}): Promise<void> {
  const step = async (name: string, f: () => Promise<void>) => {
    try { await f(); } catch (e) {
      const m = (e as Error).message;
      c.db.log('error', `${name}: ${m}`); c.say(`${name}: ${m}`);
      if (!o.dry) await warnOnce(c, name, `Problem: ${name}`, m);
    }
  };
  let account: Account | undefined, channel: XChannel | undefined, remote: Remote[] | undefined;
  await step('Buffer', async () => {
    ({account, channel} = await connect(c));
    if (channel?.connected) remote = await sync(c, channel);
  });
  const m = mode(c.db);
  if (m === 'stopped' && !o.dry) { c.say('Emergency stop is active. Results were updated, nothing else was done.'); c.db.set('lastRun', nowOf(c).toISOString()); return; }
  if (!o.dry && extra.recheck) await step('checking facts', extra.recheck);
  if (!o.dry && extra.news) await step('news', extra.news);
  if (!o.dry && extra.write && !o.light) await step('writing', extra.write);
  await step('planning', async () => { const n = fillCalendar(c.db, c.s, nowOf(c)); if (n) c.say(`${n} posts got a time`); });
  if (!o.dry) await step('pictures', async () => {
    const r = await prepareVisuals({db: c.db, s: c.s, handle: channel?.name ?? c.db.get('channelName') ?? c.s.handle, paid: true, say: c.say, ...extra.visuals}, nowOf(c));
    if (r.made + r.failed + r.waiting) c.say(`pictures: ${r.made} made, ${r.waiting} wait for the image budget, ${r.failed} failed`);
    const alert = budgetAlert(c.db, c.s);
    if (alert) await c.notify('Image budget', alert);
  });
  await step('sending', async () => {
    if (!account) return;
    if (!channel?.connected) {
      if (o.dry) {
        c.say('X is not connected, so this shows a practice run with a placeholder account.');
        const fake: XChannel = {id: 'x-not-connected', name: c.s.handle, connected: true, premium: false};
        const keep = c.buffer; c = {...c, buffer: {...keep, atLimit: async () => false}};
        const r = await push(c, account, fake, [], true); c.say(`${r.sent} posts would go to Buffer now (limit of your plan: ${account.scheduledLimit}, threads: ${account.threadLimit})`);
      } else c.say('X is not connected in Buffer, so nothing can be sent.');
      return;
    }
    if (!o.dry && channel.problem) { c.say(`Nothing sent: ${channel.problem}`); return; }
    if (!o.dry && m !== 'on') { c.say(m === 'paused' ? 'Paused: nothing new was sent.' : 'Waiting for your approval: nothing was sent.'); return; }
    if (!remote) return;
    const r = await push(c, account, channel, remote, !!o.dry);
    c.say(`${r.sent} posts ${o.dry ? 'would go' : 'went'} to Buffer, ${r.open} wait in the calendar`);
  });
  if (!o.dry && extra.engage) await step('replies', () => extra.engage!(channel));
  if (!o.dry) {
    await step('experiments', async () => { judgeExperiments(c.db); });
    if (extra.report) await step('report', extra.report);
    const left = c.db.posts(ACTIVE).filter((p) => p.dueAt && Date.parse(p.dueAt) > Date.now()).length;
    if (left < c.s.postsPerDay.target * 2 && m === 'on') await warnOnce(c, 'stock', 'Few posts left', `Only ${left} posts are planned. Check the writer in the dashboard log.`);
    c.db.set('lastRun', nowOf(c).toISOString());
  }
}
