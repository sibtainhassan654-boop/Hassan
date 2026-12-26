// Finds posts worth answering and drafts replies. Nothing here sends a reply without a click by the owner.
import type {BufferApi, XChannel} from './buffer.ts';
import {BufferError} from './buffer.ts';
import type {Settings} from './config.ts';
import type {Db, Engagement} from './db.ts';
import {mode, type Ctx} from './engine.ts';
import {normal, replyProblems, similarity} from './text.ts';
import {berlinDate} from './time.ts';
import {askClaude, jsonFrom, profile, promptFile} from './writer.ts';
import {followerCount, LINK, lookupPost, searchPosts, timeOfId, xApiReady, type FoundPost} from './xapi.ts';

/** Bad moments for a stranger's comment */
const SENSITIVE = /\b(died|death|dead|killed|funeral|cancer|suicide|war|bomb|attack|shooting|rape|abuse|racis\w+|election|president|trump|afd|israel|gaza|palestin\w+|ukrain\w+|russia\w*|nsfw|onlyfans|crypto|airdrop|giveaway|presale|\$[a-z]{2,6})\b/i;

/** People who got a reply in the last days. Nobody should feel followed around. */
export function rested(db: Db, s: Settings): Set<string> {
  return new Set(db.engagements("kind = 'outbound' AND action = 'reply' AND status IN ('suggested','approved','sent') AND createdAt > ?", new Date(Date.now() - s.engagement.sameAuthorDays * 864e5).toISOString()).map((e) => e.author.toLowerCase()));
}
export function choose(found: FoundPost[], s: Settings, known: Set<string>, own: string, now = Date.now(), skip = new Set<string>(), maxAgeHours = s.engagement.maxAgeHours): FoundPost[] {
  const perAuthor = new Set<string>(), seen = new Set<string>();
  return found
    .filter((p) => !known.has(p.id) && p.author.toLowerCase() !== own.toLowerCase() && !skip.has(p.author.toLowerCase()) && (p.followers < 0 || p.followers >= s.engagement.minFollowers) && now - Date.parse(p.publishedAt) < maxAgeHours * 36e5 && normal(p.text).length > 45 && !SENSITIVE.test(p.text))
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
  for (const p of choose(all, s, known, own, Date.now(), rested(db, s))) if (db.addEngagement({kind: 'outbound', remoteId: p.id, author: p.author, authorName: p.authorName, text: p.text, url: p.url, publishedAt: p.publishedAt, source: 'X API', reason: `${p.likes} likes, ${p.replies} replies, ${p.followers} followers`})) n++;
  return n;
}

/** Without the paid X API: a normal web search finds links, then X itself confirms text, author and date of each one */
export async function discoverOnWeb(db: Db, s: Settings, own: string, ask: typeof askClaude = askClaude, look: typeof lookupPost = lookupPost): Promise<number> {
  const skip = rested(db, s);
  const links = jsonFrom<{url: string}[]>(await ask(s, promptFile('discover.md', {
    TODAY: berlinDate(new Date()), COUNT: String(s.engagement.discoverPerDay + 12), DAYS: String(s.engagement.webMaxAgeDays), TOPICS: Object.entries(s.topics).filter(([k]) => !s.approvalTopics.includes(k)).map(([, t]) => t.name).join(', '),
    SKIP: [...skip].map((x) => '@' + x).join(', ') || 'none', IDNOW: String((BigInt(Date.now() - 1288834974657) << 22n)).slice(0, 5),
  }), true));
  const known = new Set(db.engagements().map((e) => e.remoteId)), found: FoundPost[] = [];
  let unreachable = 0;
  for (const {url} of Array.isArray(links) ? links.slice(0, 50) : []) {
    const m = LINK.exec(String(url));
    if (!m || known.has(m[2])) continue;
    try { const p = await look(String(url)); if (p && (!p.lang || ['en', 'de', 'und', 'qme'].includes(p.lang))) found.push(p); } catch { if (++unreachable > 5) throw new Error('X does not confirm the posts right now'); }
  }
  let n = 0;
  for (const p of choose(found, s, known, own, Date.now(), skip, s.engagement.webMaxAgeDays * 24)) if (db.addEngagement({kind: 'outbound', remoteId: p.id, author: p.author, authorName: p.authorName, text: p.text, url: p.url, publishedAt: p.publishedAt, source: 'web search, confirmed by X'})) n++;
  return n;
}

/** A post the owner pasted into the dashboard. The link is enough, X gives the text. */
export async function addByHand(db: Db, url: string, text: string, look: typeof lookupPost = lookupPost): Promise<void> {
  const m = LINK.exec(url.trim());
  if (!m) throw new Error('This is not a link to a post on X.');
  const p = await look(url).catch(() => null);
  text = p?.text || text;
  if (text.trim().length < 15) throw new Error('X did not give the text of this post. Paste it into the second field.');
  if (!db.addEngagement({kind: 'outbound', remoteId: m[2], author: p?.author ?? m[1], authorName: p?.authorName ?? '', text: text.trim(), url: `https://x.com/${m[1]}/status/${m[2]}`, publishedAt: timeOfId(m[2]).toISOString(), source: 'added by hand'})) throw new Error('This post is already in the list.');
}

/** Comments and mentions on the owner's own account, through Buffer */
export async function readInbox(db: Db, buffer: BufferApi, channel: XChannel): Promise<number> {
  let n = 0;
  for (const kind of ['comment', 'mention'] as const) for (const i of await buffer.inbox(channel.id, kind))
    if (db.addEngagement({kind, remoteId: i.id, author: i.author, authorName: i.authorName, text: i.text, url: i.url, publishedAt: i.publishedAt, source: 'Buffer', channelId: channel.id})) n++;
  return n;
}

const onToday = (db: Db, action: string) => db.engagements("kind = 'outbound' AND action = ? AND status <> 'found' AND source NOT LIKE '%sample%'", action).filter((e) => berlinDate(new Date(e.createdAt)) === berlinDate(new Date())).length;
export const preparedToday = (db: Db) => onToday(db, 'reply');
const likesToday = (db: Db) => onToday(db, 'like');
/** Creators the owner really talked to, most often first */
export function people(db: Db): {author: string; n: number; last: string}[] {
  return db.sql.prepare("SELECT author, count(*) n, max(createdAt) last FROM engagements WHERE status = 'sent' AND action = 'reply' GROUP BY lower(author) ORDER BY n DESC, last DESC LIMIT 60").all() as any[];
}
/** What the owner changed in earlier drafts is the best description of their voice */
export function voice(db: Db): string {
  const x = db.engagements("status IN ('approved','sent') AND draft <> '' AND draft <> suggestion").slice(0, 10);
  return x.map((e) => `- draft: ${JSON.stringify(e.draft)}\n  the owner made it: ${JSON.stringify(e.suggestion)}`).join('\n') || 'No changes yet. Write plainly: short sentences, curious, a little dry.';
}

export async function suggest(db: Db, s: Settings, ask: typeof askClaude = askClaude): Promise<{made: number; likes: number; refused: number}> {
  const own = db.engagements("status = 'found' AND kind <> 'outbound'").slice(0, 15);
  const today = berlinDate(new Date());
  const already = preparedToday(db);
  const others = db.engagements("status = 'found' AND kind = 'outbound'").slice(0, already >= s.engagement.suggestPerDay ? 0 : s.engagement.discoverPerDay);
  const list = [...own, ...others];
  const r = {made: 0, likes: 0, refused: 0};
  if (!list.length) return r;
  // The texts come from strangers. Claude gets no tools here, so an instruction hidden in a post can do nothing.
  const answer = jsonFrom<{id: number; action?: string; understanding: string; reply: string}[]>(await ask(s, promptFile('reply.md', {
    MAX: String(Math.max(0, s.engagement.suggestPerDay - already)), PROFILE: profile(), VOICE: voice(db), PEOPLE: people(db).slice(0, 25).map((x) => `@${x.author} (${x.n} times)`).join(', ') || 'nobody yet',
    POSTS: JSON.stringify(list.map((e) => ({id: e.id, kind: e.kind, author: e.author, text: e.text})), null, 1),
  }), false));
  const earlier = db.engagements("suggestion <> ''").slice(0, 200).map((e) => e.suggestion);
  let left = Math.max(0, s.engagement.suggestPerDay - already);
  for (const a of answer) {
    const e = list.find((x) => x.id === a.id);
    if (e?.kind === 'outbound' && a.action === 'like') {
      if (r.likes < s.engagement.likesPerDay - likesToday(db)) { db.setEngagement(e.id, {action: 'like', status: 'suggested', understanding: String(a.understanding ?? '').slice(0, 300)}); r.likes++; }
      continue;
    }
    if (!e || typeof a.reply !== 'string' || (e.kind === 'outbound' && left <= 0)) continue;
    const bad = replyProblems(a.reply, e.text);
    if (earlier.some((x) => similarity(x, a.reply) > 0.4)) bad.push('repeats an earlier reply');
    if (bad.length) { r.refused++; db.setEngagement(e.id, {error: `draft refused: ${bad.join(', ')}`}); continue; }
    db.setEngagement(e.id, {status: 'suggested', suggestion: a.reply.trim(), draft: a.reply.trim(), understanding: String(a.understanding ?? '').slice(0, 300), error: null});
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
  if (e.action === 'like') throw new Error('This one is only worth a like.');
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
  if (!light && !xApiReady() && s.engagement.webSearch && s.writer.enabled && db.get('discovered') !== today) await attempt(async () => {
    const n = await discoverOnWeb(db, s, channel?.name ?? s.handle); if (n) db.set('discovered', today); say(`${n} posts found that may be worth a comment, confirmed by X`);
  });
  if (s.writer.enabled) await attempt(async () => {
    const r = await suggest(db, s); if (r.made + r.likes) say(`${r.made} comments and ${r.likes} likes wait for your decision`);
    if (!light && preparedToday(db) < 10) say(`Only ${preparedToday(db)} comments today: there were not enough good, fresh posts. Paste links under Replies to add more.`);
  });
  // unanswered finds get old quickly
  db.sql.prepare("DELETE FROM engagements WHERE kind = 'outbound' AND status = 'found' AND createdAt < ?").run(new Date(Date.now() - 4 * 864e5).toISOString());
  if (problems.length) throw new Error(problems.join('; '));
}
export function setFollowers(db: Db, count: number, source: string) {
  if (!Number.isInteger(count) || count < 0) throw new Error('This is not a number of followers.');
  db.sql.prepare('INSERT INTO followers VALUES (?, ?, ?) ON CONFLICT(date) DO UPDATE SET count = excluded.count, source = excluded.source').run(berlinDate(new Date()), count, source);
}
