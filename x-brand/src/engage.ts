// Finds posts worth answering and drafts replies. Nothing here sends a reply without a click by the owner.
import type {BufferApi, XChannel} from './buffer.ts';
import {BufferError} from './buffer.ts';
import type {Settings} from './config.ts';
import type {Db, Engagement} from './db.ts';
import {mode, type Ctx} from './engine.ts';
import {normal, replyProblems, similarity} from './text.ts';
import {berlinDate} from './time.ts';
import {askClaude, jsonFrom, profile, promptFile} from './writer.ts';
import {followerCount, searchPosts, timeOfId, xApiReady, type FoundPost} from './xapi.ts';

/** Bad moments for a stranger's comment */
const SENSITIVE = /\b(died|death|dead|killed|funeral|cancer|suicide|war|bomb|attack|shooting|rape|abuse|racis\w+|election|president|trump|afd|israel|gaza|palestin\w+|ukrain\w+|russia\w*|nsfw|onlyfans|crypto|airdrop|giveaway|presale|\$[a-z]{2,6})\b/i;

export function choose(found: FoundPost[], s: Settings, known: Set<string>, own: string, now = Date.now()): FoundPost[] {
  const perAuthor = new Set<string>(), seen = new Set<string>();
  return found
    .filter((p) => !known.has(p.id) && p.author.toLowerCase() !== own.toLowerCase() && p.followers >= s.engagement.minFollowers && now - Date.parse(p.publishedAt) < s.engagement.maxAgeHours * 36e5 && normal(p.text).length > 60 && !SENSITIVE.test(p.text))
    // worth it: people talk there, but the reply would not drown among hundreds
    .map((p) => ({p, v: Math.log1p(p.likes) + 1.5 * Math.log1p(p.replies) - (p.replies > 150 ? 3 : 0) - (now - Date.parse(p.publishedAt)) / 36e5 / 24 + (/\?/.test(p.text) ? 0.7 : 0)}))
    .sort((a, b) => b.v - a.v).map((x) => x.p)
    .filter((p) => { const t = normal(p.text); if (perAuthor.has(p.author) || seen.has(t)) return false; perAuthor.add(p.author); seen.add(t); return true; })
    .slice(0, s.engagement.discoverPerDay);
}

export async function discover(db: Db, s: Settings, own: string, search = searchPosts): Promise<number> {
  const all: FoundPost[] = [];
  const max = Math.ceil((s.engagement.discoverPerDay * 2) / s.engagement.searches.length);
  for (const q of s.engagement.searches) all.push(...await search(q, max));
  const known = new Set(db.engagements().map((e) => e.remoteId));
  let n = 0;
  for (const p of choose(all, s, known, own)) if (db.addEngagement({kind: 'outbound', remoteId: p.id, author: p.author, authorName: p.authorName, text: p.text, url: p.url, publishedAt: p.publishedAt, source: 'X API', reason: `${p.likes} likes, ${p.replies} replies, ${p.followers} followers`})) n++;
  return n;
}

/** A post the owner pasted into the dashboard */
export function addByHand(db: Db, url: string, text: string): void {
  const m = /^https:\/\/(?:www\.)?(?:x|twitter)\.com\/(\w{1,15})\/status\/(\d{10,20})/.exec(url.trim());
  if (!m) throw new Error('This is not a link to a post on X.');
  if (text.trim().length < 15) throw new Error('Paste the text of the post too. Without it no good reply is possible.');
  if (!db.addEngagement({kind: 'outbound', remoteId: m[2], author: m[1], text: text.trim(), url: `https://x.com/${m[1]}/status/${m[2]}`, publishedAt: timeOfId(m[2]).toISOString(), source: 'added by hand'})) throw new Error('This post is already in the list.');
}

/** Comments and mentions on the owner's own account, through Buffer */
export async function readInbox(db: Db, buffer: BufferApi, channel: XChannel): Promise<number> {
  let n = 0;
  for (const kind of ['comment', 'mention'] as const) for (const i of await buffer.inbox(channel.id, kind))
    if (db.addEngagement({kind, remoteId: i.id, author: i.author, authorName: i.authorName, text: i.text, url: i.url, publishedAt: i.publishedAt, source: 'Buffer', channelId: channel.id})) n++;
  return n;
}

export async function suggest(db: Db, s: Settings, ask: typeof askClaude = askClaude): Promise<{made: number; refused: number}> {
  const own = db.engagements("status = 'found' AND kind <> 'outbound'").slice(0, 15);
  const today = berlinDate(new Date());
  const already = db.engagements("kind = 'outbound' AND status <> 'found'").filter((e) => berlinDate(new Date(e.createdAt)) === today).length;
  const others = db.engagements("status = 'found' AND kind = 'outbound'").slice(0, already >= s.engagement.suggestPerDay ? 0 : s.engagement.discoverPerDay);
  const list = [...own, ...others];
  const r = {made: 0, refused: 0};
  if (!list.length) return r;
  // The texts come from strangers. Claude gets no tools here, so an instruction hidden in a post can do nothing.
  const answer = jsonFrom<{id: number; understanding: string; reply: string}[]>(await ask(s, promptFile('reply.md', {
    MAX: String(Math.max(0, s.engagement.suggestPerDay - already)), PROFILE: profile(),
    POSTS: JSON.stringify(list.map((e) => ({id: e.id, kind: e.kind, author: e.author, text: e.text})), null, 1),
  }), false));
  const earlier = db.engagements("suggestion <> ''").slice(0, 200).map((e) => e.suggestion);
  let left = Math.max(0, s.engagement.suggestPerDay - already);
  for (const a of answer) {
    const e = list.find((x) => x.id === a.id);
    if (!e || typeof a.reply !== 'string' || (e.kind === 'outbound' && left <= 0)) continue;
    const bad = replyProblems(a.reply, e.text);
    if (earlier.some((x) => similarity(x, a.reply) > 0.4)) bad.push('repeats an earlier reply');
    if (bad.length) { r.refused++; db.setEngagement(e.id, {error: `draft refused: ${bad.join(', ')}`}); continue; }
    db.setEngagement(e.id, {status: 'suggested', suggestion: a.reply.trim(), understanding: String(a.understanding ?? '').slice(0, 300), error: null});
    earlier.push(a.reply); r.made++; if (e.kind === 'outbound') left--;
  }
  return r;
}

/** Runs only after a click on "Approve". Own comments go out through Buffer. For other people's posts X's reply window opens. */
export async function approve(c: Ctx, id: number, text: string): Promise<'sent' | 'open-x'> {
  const e: Engagement | undefined = c.db.engagements('id = ?', id)[0];
  if (!e) throw new Error('not found');
  if (!['suggested', 'found', 'failed', 'approved'].includes(e.status)) throw new Error('This one is already done.');
  const t = text.trim();
  // the owner may write what they like; only hard limits apply to their own words
  const hard = replyProblems(t, e.text, {personalOk: true}).filter((p) => /too long|opens like/.test(p));
  if (!t || hard.length) throw new Error(hard.join(', ') || 'The reply is empty.');
  if (e.kind === 'outbound') { c.db.setEngagement(id, {status: 'approved', suggestion: t, error: null}); return 'open-x'; }
  if (mode(c.db) === 'stopped') throw new Error('Emergency stop is active. Press Resume first.');
  // claim it in one step, so that a double click cannot send twice
  if (!c.db.sql.prepare("UPDATE engagements SET status = 'sending', suggestion = ? WHERE id = ? AND status IN ('suggested','found','failed','approved')").run(t, id).changes) throw new Error('This reply is already being sent.');
  try {
    await c.buffer.reply(e.remoteId, e.kind, t);
    c.db.setEngagement(id, {status: 'sent', error: null});
    return 'sent';
  } catch (x) {
    const lost = x instanceof BufferError && x.kind === 'unknown';
    c.db.setEngagement(id, lost ? {error: 'The answer got lost. Look on X whether the reply is there before you do anything.'} : {status: 'failed', error: (x as Error).message});
    throw new Error(lost ? 'The answer from Buffer got lost. Look on X whether the reply is there.' : (x as Error).message);
  }
}

export async function engageRun(c: Ctx, channel: XChannel | undefined, light: boolean): Promise<void> {
  const {db, s, say} = c;
  const problems: string[] = [];
  const attempt = async (f: () => Promise<void>) => { try { await f(); } catch (e) { problems.push((e as Error).message); } };
  if (channel?.connected) await attempt(async () => { const n = await readInbox(db, c.buffer, channel); if (n) say(`${n} new comments or mentions`); });
  const today = berlinDate(new Date());
  if (!light && xApiReady()) {
    await attempt(async () => {
      if (db.get('discovered') === today) return;
      const n = await discover(db, s, channel?.name ?? s.handle); db.set('discovered', today); say(`${n} posts found that may be worth a reply`);
    });
    const handle = channel?.name ?? s.handle;
    if (handle) await attempt(async () => { setFollowers(db, await followerCount(handle), 'X API'); });
  }
  if (s.writer.enabled) await attempt(async () => { const r = await suggest(db, s); if (r.made) say(`${r.made} replies wait for your decision`); });
  // unanswered finds get old quickly
  db.sql.prepare("DELETE FROM engagements WHERE kind = 'outbound' AND status = 'found' AND createdAt < ?").run(new Date(Date.now() - 4 * 864e5).toISOString());
  if (problems.length) throw new Error(problems.join('; '));
}
export function setFollowers(db: Db, count: number, source: string) {
  if (!Number.isInteger(count) || count < 0) throw new Error('This is not a number of followers.');
  db.sql.prepare('INSERT INTO followers VALUES (?, ?, ?) ON CONFLICT(date) DO UPDATE SET count = excluded.count, source = excluded.source').run(berlinDate(new Date()), count, source);
}
