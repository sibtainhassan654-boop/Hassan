// Commentary and Video Discovery Studio. Events and videos are only material. The product is a thought, offered in three versions.
// The owner chooses the version that is really theirs. Nothing from here is published without that choice.
import {existsSync, mkdirSync, rmSync} from 'node:fs';
import {join} from 'node:path';
import {checkEdit, contactSheet, MAX_SECONDS, moments, probe, renderClip} from './clip.ts';
import {DATA, type Settings} from './config.ts';
import type {Db, Draft, Option, Visual} from './db.ts';
import {voice} from './engage.ts';
import {news, readFeeds} from './news.ts';
import {addDrafts} from './plan.ts';
import {styleProblems, xLength} from './text.ts';
import {addDays, berlinDate, berlinTime} from './time.ts';
import {LINK, lookupPost} from './xapi.ts';
import {addVideo, download, fromLink, parseSrt, readChannels, searchCommons, searchNasa, VIDEO_CATEGORIES, videos, type Line, type VideoItem} from './videos.ts';
import {makeVisual, MEDIA} from './visuals.ts';
import {askClaude, cleanVisuals, factCheck, jsonFrom, profile, promptFile, verdictOf, type Verdict} from './writer.ts';

type Ask = typeof askClaude;
const rules = (db: Db) => promptFile('voice.md', {PROFILE: profile(), VOICE: voice(db)});
const stamp = (now: Date) => `${berlinDate(now)} ${berlinTime(now)}`;
interface Take {skip?: string; angle?: string; authentic?: string; options?: Option[]; facts?: string; speculation?: string; sources?: {url: string; claim: string}[]; visuals?: Visual[]; edit?: any; alt?: string}

/** Versions that keep the rules. A link needs room for 24 more letters. */
export function goodOptions(list: Option[] | undefined, link: boolean, short = false): {good: Option[]; bad: string[]} {
  const good: Option[] = [], bad: string[] = [];
  for (const o of (Array.isArray(list) ? list : []).slice(0, 4)) {
    const text = String(o?.text ?? '').replace(/https?:\/\/\S+/g, '').trim();
    const p = [...styleProblems(text), ...(xLength(text) > 280 - (link ? 24 : 0) ? [`too long (${xLength(text)}, allowed ${280 - (link ? 24 : 0)})`] : []), ...(text.length < (short ? 12 : 40) ? ['too short'] : []), ...(short && text.length > 180 ? ['too long for a caption'] : [])];
    p.length ? bad.push(`"${text.slice(0, 60)}": ${p.join(', ')}`) : good.push({stance: String(o.stance ?? 'Take').slice(0, 70), text});
  }
  return {good, bad};
}

interface Job {topic: string; validUntil: string; link?: string; quoteId?: string; short?: boolean; newsId?: number; videoId?: number; baseSources: {url: string; claim: string}[]; ask: (correction: string) => Promise<Take>; build?: (t: Take) => Promise<Visual[]>; seen?: string}
/** Writing, checking, one correction, checking again. The same for events and videos. */
async function produce(db: Db, s: Settings, job: Job, ask: Ask): Promise<{postId: number | null; note: string; take?: Take}> {
  let correction = '', last: {draft: Draft; v?: Verdict; take: Take} | undefined;
  for (let round = 0; round < 2; round++) {
    const t = await job.ask(correction);
    if (t.skip) return {postId: null, note: `Skipped: ${t.skip}`};
    const {good, bad} = goodOptions(t.options, !!job.link, job.short);
    const again = (why: string) => { correction = `\n\nYour first version was stopped:\n${JSON.stringify({options: t.options, visuals: t.visuals, edit: t.edit})}\nReason: ${why}\nCorrect exactly that, or leave the doubtful part out.`; };
    if (good.length < 2) { again(bad.join('; ') || 'at least two options are needed'); if (!round) continue; if (!good.length) throw new Error(`no usable version: ${bad.join('; ')}`); }
    let visuals: Visual[] = [];
    try { visuals = job.build ? await job.build(t) : cleanVisuals(t.visuals).filter((v) => v.kind === 'graphic'); if (!job.build) visuals = await Promise.all(visuals.map((v, i) => makeVisual({db, s, handle: db.get('channelName') ?? s.handle, paid: false}, {id: `t${Date.now().toString(36)}`, topic: job.topic}, v, i))); } catch (e) {
      again(`The picture or clip cannot be used: ${(e as Error).message}`);
      if (!round) continue;
      if (job.build) throw e;
      visuals = [];
    }
    const full = (o: Option) => (job.link ? `${o.text}\n${job.link}` : o.text);
    const options = good.map((o) => ({...o, text: full(o)}));
    const draft: Draft = {topic: job.topic, format: visuals.length ? 'image' : 'insight', texts: [options[0].text], options, visuals, hook: 'observation', validUntil: job.validUntil, newsId: job.newsId, videoId: job.videoId, quoteId: job.quoteId, ownerOk: false, personal: false,
      about: {angle: t.angle ?? '', facts: t.facts ?? '', speculation: t.speculation ?? '', authentic: t.authentic ?? '', seen: job.seen}, sources: [...(t.sources ?? []), ...job.baseSources].filter((x, i, l) => /^https:\/\//.test(x?.url ?? '') && x.claim && l.findIndex((y) => y.url === x.url) === i).slice(0, 10)};
    const v = (await factCheck(s, [draft], ask)).find((x) => x.index === 0);
    last = {draft, v, take: t};
    if (verdictOf(v) !== 'unverified') break;
    // only single versions are wrong: after the second round they are taken out, the confirmed ones stay
    const wrong = new Set((v?.badVersions ?? []).map((x) => String(x).replace(/[[\]]/g, '').toLowerCase()));
    const rest = options.filter((o) => !wrong.has(o.stance.toLowerCase()));
    if (round && rest.length && rest.length < options.length && wrong.size === options.length - rest.length) {
      last = {draft: {...draft, options: rest, texts: [rest[0].text]}, v: {index: 0, verdict: 'confirmed', reason: `Taken out: ${[...wrong].join(', ')} (${v?.reason ?? ''}). The other versions were confirmed.`}, take: t};
      break;
    }
    again(v?.reason ?? 'the facts were not confirmed');
  }
  const {draft, v, take} = last!;
  const r = addDrafts(db, s, [{...draft, verified: verdictOf(v), note: v?.reason}]);
  if (r.refused.length) return {postId: null, note: r.refused[0]};
  const id = Number((db.sql.prepare('SELECT max(id) m FROM posts').get() as {m: number}).m);
  return {postId: id, note: v?.reason ?? '', take};
}

const NEWS_TOPIC: Record<string, string> = {politics: 'politics', conflict: 'politics', sport: 'sport', film: 'film', technology: 'ai'};
export async function commentNews(db: Db, s: Settings, id: number, ask: Ask = askClaude, now = new Date()): Promise<{postId: number | null; note: string}> {
  const n = news(db, 'id = ?', id)[0];
  if (!n) throw new Error('This event does not exist.');
  if (n.status === 'drafted') throw new Error('There is already a commentary on this.');
  const save = (status: string, postId: number | null, note: string) => db.sql.prepare('UPDATE news SET status = ?, postId = ?, note = ? WHERE id = ?').run(status, postId, note.slice(0, 300), id);
  try {
    const item = JSON.stringify({event: n.title, background: n.summary, country: n.country, category: n.category, kind: n.claim, status: n.verification, firstIdea: n.commentary, sources: n.sources}, null, 1);
    const r = await produce(db, s, {topic: NEWS_TOPIC[n.category] ?? 'news', validUntil: addDays(berlinDate(now), 2), newsId: id, baseSources: n.sources.map((x) => ({url: x.url, claim: x.title ?? n.title})),
      ask: async (c) => jsonFrom<Take>(await ask(s, promptFile('take.md', {VOICE_RULES: rules(db), NOW: stamp(now), ITEM: item + c}), true))}, ask);
    save(r.postId ? 'drafted' : 'new', r.postId, r.note);
    return r;
  } catch (e) { save('new', null, (e as Error).message); throw e; }
}

const VIDEO_TOPIC: Record<string, string> = {sport: 'sport', film: 'film', speech: 'politics', politics: 'politics', conflict: 'politics', world: 'politics', technology: 'ai', viral: 'news', comedy: 'news', accident: 'news', culture: 'film'};
const itemOf = (v: VideoItem) => JSON.stringify({title: v.title, description: v.description, owner: v.owner, published: v.publishedAt ?? 'unknown', platform: v.platform, url: v.url, checked: v.verified, category: v.category, country: v.country, idea: v.why, licence: v.licence}, null, 1);
export async function commentVideo(db: Db, s: Settings, id: number, o: {ask?: Ask; http?: typeof fetch; now?: Date; say?: (l: string) => void} = {}): Promise<{postId: number | null; note: string}> {
  const ask = o.ask ?? askClaude, now = o.now ?? new Date(), say = o.say ?? (() => {});
  const v = videos(db, 'id = ?', id)[0];
  if (!v) throw new Error('This video does not exist.');
  if (v.status === 'drafted') throw new Error('There is already a commentary on this video.');
  if (v.platform === 'instagram' && v.description.length < 40) throw new Error('Instagram confirms nothing about this video. Describe in a few sentences what it shows.');
  const save = (status: string, postId: number | null, note: string) => db.sql.prepare('UPDATE videos SET status = ?, postId = ?, note = ? WHERE id = ?').run(status, postId, note.slice(0, 400), id);
  save('working', null, `since ${new Date().toISOString()}`);
  try {
    const job: Omit<Job, 'ask'> = {topic: VIDEO_TOPIC[v.category] ?? 'news', validUntil: addDays(berlinDate(now), v.rights === 'reusable' ? 14 : v.platform === 'x' ? 1 : 3), videoId: id, baseSources: [{url: v.url, claim: `${v.title}, by ${v.owner}`}]};
    let r: {postId: number | null; note: string};
    if (v.rights === 'link only') {
      r = await produce(db, s, {...job, ...(v.platform === 'x' ? {quoteId: v.remoteId, short: true} : {link: v.url}), ask: async (c) => jsonFrom<Take>(await ask(s, promptFile(v.platform === 'x' ? 'caption.md' : 'video-take.md', {VOICE_RULES: rules(db), NOW: stamp(now), ITEM: itemOf(v) + c}), true))}, ask);
    } else {
      const file = await download(v, MEDIA, o.http);
      const m = await probe(file), ratio = m.width / m.height;
      say(`footage: ${Math.round(m.seconds)} s, ${m.width}×${m.height}`);
      const lines: Line[] = v.captions ? await (o.http ?? fetch)(v.captions, {signal: AbortSignal.timeout(30000)}).then(async (x) => (x.ok ? parseSrt(await x.text()) : [])).catch(() => []) : [];
      const transcript = lines.map((l) => `${l.from.toFixed(1)}: ${l.text}`).join('\n').slice(0, 12000) || 'none known';
      // two looks: first the whole film, then the most promising part from close up
      const dir = join(DATA, 'writer'); mkdirSync(dir, {recursive: true});
      const look = async (from: number, to: number, n: string) => {
        const names: string[] = [];
        const all = moments(from, to, 18);
        for (const [i, t] of [all.slice(0, 9), all.slice(9)].entries()) { const f = `sheet-${id}-${n}${i}.jpg`; await contactSheet(file, t, ratio, join(dir, f)); names.push(f); }
        try { return jsonFrom<{frames: {at: number; seen: string}[]; best: {from: number; to: number}; problems: string; textInPicture?: boolean}>(await ask(s, promptFile('video-look.md', {FILES: names.join(' and '), ITEM: itemOf(v), TRANSCRIPT: transcript, MIN: '20', MAX: '50'}), 'look')); } finally { for (const f of names) rmSync(join(dir, f), {force: true}); }
      };
      const wide = await look(0, m.seconds, 'a');
      const from = Math.max(0, Math.min(m.seconds - 5, Number(wide.best?.from) || 0) - 4), to = Math.min(m.seconds, Math.max(from + 20, (Number(wide.best?.to) || from + 40) + 4), from + MAX_SECONDS + 8);
      const near = m.seconds > 45 ? await look(from, to, 'b') : wide;
      say(`looked at ${near === wide ? 18 : 36} frames, best part ${Math.round(from)} to ${Math.round(to)} s`);
      const seen = JSON.stringify({overview: near === wide ? undefined : wide.frames, closer: near.frames, suggested: near.best ?? wide.best, problems: [wide.problems, near.problems]}, null, 1);
      r = await produce(db, s, {...job, seen: seen.slice(0, 6000), ask: async (c) => jsonFrom<Take>(await ask(s, promptFile('video-edit.md', {VOICE_RULES: rules(db), NOW: stamp(now), ITEM: itemOf(v) + c, SEEN: seen, TRANSCRIPT: transcript}), true)),
        build: async (t) => {
          const e = checkEdit(t.edit, m.seconds);
          // subtitles only from real captions of the source, never invented
          if (!e.mute && !wide.textInPicture && !near.textInPicture) e.subtitles = lines.filter((l) => l.to > e.start && l.from < e.end).map((l) => ({from: Math.max(0, l.from - e.start), to: Math.min(e.end, l.to) - e.start, text: l.text.slice(0, 160)}));
          const bad = styleProblems([e.title, ...e.notes.map((n) => n.text)].join('\n')).filter((p) => !p.includes('emoji'));
          if (bad.length) throw new Error(bad.join(', '));
          const name = `clip-${id}-${Date.now().toString(36)}.mp4`;
          await renderClip({file, edit: e, topic: job.topic, handle: db.get('channelName') ?? s.handle, credit: v.credit, ratio, out: join(MEDIA, name)});
          return [{kind: 'video', template: 'clip', aspect: '4:5', data: {title: e.title, steps: e.notes.map((n) => ({title: `${n.from.toFixed(0)} s`, text: n.text})), source: v.credit, edit: e}, alt: String(t.alt || t.angle || v.title).slice(0, 900), file: name, credit: v.credit}];
        }}, ask);
    }
    save(r.postId ? 'drafted' : 'dismissed', r.postId, r.note);
    return r;
  } catch (e) { save('new', null, (e as Error).message); throw e; }
}

interface Pick {channel?: {id: number; why: string; category: string; country: string}[]; web?: {url: string; why: string; category: string; country: string}[]; free?: {source: string; query: string; why: string; category: string}[]}
export async function discoverVideos(db: Db, s: Settings, say: (l: string) => void, o: {ask?: Ask; http?: typeof fetch; now?: Date} = {}): Promise<number> {
  const now = o.now ?? new Date(), http = o.http ?? fetch;
  const {videos: all, failed} = await readChannels(s.videos.maxAgeDays, undefined, http, now.getTime());
  const known = new Set(videos(db).map((v) => `${v.platform}:${v.remoteId}`));
  const fresh = all.filter((v) => !known.has(`youtube:${v.remoteId}`)).sort((a, b) => b.publishedAt!.localeCompare(a.publishedAt!)).slice(0, 110);
  db.set('videos:channels', JSON.stringify({at: now.toISOString(), found: fresh.length, failed}));
  const pick = jsonFrom<Pick>(await (o.ask ?? askClaude)(s, promptFile('videos.md', {NOW: stamp(now), COUNTRIES: s.news.countries.join(', '), COUNT: String(s.videos.perRun), KNOWN: videos(db).slice(0, 60).map((v) => v.title).join('; ') || 'nothing yet', ITEMS: fresh.map((v, i) => `${i + 1} | ${v.owner} | ${v.category} | ${v.publishedAt!.slice(0, 10)} | ${v.title} | ${v.description.slice(0, 220)}`).join('\n')}), true));
  const cat = (c: string, d: string) => (VIDEO_CATEGORIES.includes(c) ? c : d);
  let n = 0;
  for (const p of (pick.channel ?? []).slice(0, s.videos.perRun)) { const v = fresh[Number(p.id) - 1]; if (v && addVideo(db, {...v, why: String(p.why ?? '').slice(0, 300), category: cat(p.category, v.category), country: String(p.country || v.country).slice(0, 40)})) n++; }
  for (const p of (pick.web ?? []).slice(0, 5)) try {
    const v = await fromLink(String(p.url), http);
    // an old video that is going round again is the most common trap
    if (v.publishedAt && now.getTime() - Date.parse(v.publishedAt) > 10 * 864e5) { db.log('info', `video left out, it is from ${v.publishedAt.slice(0, 10)}: ${v.url}`); continue; }
    if (addVideo(db, {...v, why: String(p.why ?? '').slice(0, 300), category: cat(p.category, 'viral'), country: String(p.country || 'World').slice(0, 40)})) n++;
  } catch (e) { db.log('info', `video link not confirmed: ${(e as Error).message}`); }
  for (const p of (pick.free ?? []).slice(0, 3)) try { n += (await addFree(db, 'commons', p.query, {why: p.why, category: cat(p.category, 'culture')}, http)).length; } catch (e) { say(`free footage "${p.query}": ${(e as Error).message}`); }
  return n;
}
const idAt = (ms: number) => String(BigInt(Math.round(ms) - 1288834974657) << 22n);
/** things nobody should turn into a caption */
const HARM = /\b(died|dies|dead|death|killed|fatal|murder\w*|corpse|suicide|rape\w*|beheaded|tot|getötet|gestorben|tödlich)\b/i;
/** Posts with a video that people share right now. X itself confirms that the post exists, its author and its date. */
export async function discoverViral(db: Db, s: Settings, o: {ask?: Ask; http?: typeof fetch; now?: Date; kinds?: string[]} = {}): Promise<number> {
  const now = o.now ?? new Date();
  const since = new Date(now.getTime() - 20 * 36e5).toISOString();
  // fresh headlines tell what people are talking about today
  const ideas = await readFeeds(db, {...s, news: {...s.news, maxAgeHours: 20}}, undefined, o.http, now).then((x) => x.fresh.filter((h) => ['en', 'de', 'fr'].includes(h.lang)).slice(0, 90).map((h) => `${h.publisher}: ${h.title}`), () => []);
  const missing = o.kinds ?? ['comedy', 'film', 'politics', 'conflict', 'accident', 'sport', 'viral'].filter((k) => videos(db, "platform = 'x' AND category = ? AND foundAt > ?", k, since).length < 2);
  const found = jsonFrom<{url: string; category: string; country: string; why: string; official?: boolean}[]>(await (o.ask ?? askClaude)(s, promptFile('viral.md', {NOW: stamp(now), COUNTRIES: s.news.countries.join(', '), COUNT: String(s.videos.viralPerRun + 6), HOURS: String(s.videos.viralMaxAgeHours), IDNOW: idAt(now.getTime()), IDMIN: idAt(now.getTime() - s.videos.viralMaxAgeHours * 36e5), DATES: `${addDays(berlinDate(now), -1)}, ${berlinDate(now)}`, NOWLIST: ideas.join('\n') || 'none', MISSING: missing.join(', ') || 'none, take the best of all kinds', KNOWN: videos(db, "platform = 'x'").slice(0, 60).map((v) => v.url).join(' ') || 'nothing yet'}), true));
  let n = 0;
  for (const p of (Array.isArray(found) ? found : []).slice(0, 30)) {
    if (n >= s.videos.viralPerRun) break;
    try {
      if (!LINK.test(String(p.url))) continue;
      const x = await lookupPost(String(p.url), o.http ?? fetch);
      if (!x || !x.media || HARM.test(`${x.text} ${p.why}`) || now.getTime() - Date.parse(x.publishedAt) > s.videos.viralMaxAgeHours * 36e5) { db.log('info', `viral post left out: ${p.url} (${!x ? 'gone' : !x.media ? 'no video or picture' : HARM.test(`${x.text} ${p.why}`) ? 'deaths or harm' : `from ${x.publishedAt.slice(0, 10)}`})`); continue; }
      const id = addVideo(db, {platform: 'x', remoteId: x.id, url: x.url, title: (x.text.replace(/https?:\/\/\S+/g, '').trim() || 'Video post').slice(0, 200), description: x.text, owner: `@${x.author}`, publishedAt: x.publishedAt, category: VIDEO_CATEGORIES.includes(p.category) ? p.category : 'viral', country: String(p.country || 'World').slice(0, 40), rights: 'link only', licence: 'stays with the owner', rightsNote: 'Quote repost: the video plays under your caption and the maker keeps the credit.', download: null, captions: null, credit: `@${x.author}`, verified: `Author and date confirmed by X. ${p.official ? 'Said to be the original source.' : 'Not known whether this is the first source.'}`, why: String(p.why ?? '').slice(0, 300), seconds: null});
      if (id) n++;
    } catch { /* X did not answer for this one */ }
  }
  return n;
}
/** Adds up to two free videos of a sensible length */
export async function addFree(db: Db, source: string, query: string, o: {why?: string; category?: string} = {}, http: typeof fetch = fetch): Promise<number[]> {
  const found = source === 'nasa' ? await searchNasa(query, http) : await searchCommons(query, http);
  const ids: number[] = [];
  for (const v of found) { if (ids.length >= 2) break; if (v.seconds && v.seconds > 5400) continue; const id = addVideo(db, {...v, why: String(o.why ?? '').slice(0, 300), category: o.category ?? v.category}); if (id) ids.push(id); }
  return ids;
}

/** One round of the studio: find videos once a day, comment on the best event and the best video */
export async function studioRun(db: Db, s: Settings, say: (l: string) => void, ask: Ask = askClaude): Promise<void> {
  if (!s.videos.enabled && !s.news.enabled) return;
  // a computer that was switched off in the middle of a job must not block that subject for ever
  const hourAgo = `since ${new Date(Date.now() - 36e5).toISOString()}`;
  db.sql.prepare("UPDATE videos SET status = 'new', note = NULL WHERE status = 'working' AND note < ?").run(hourAgo);
  db.sql.prepare("UPDATE news SET status = 'new', note = NULL WHERE status = 'drafting' AND note < ?").run(hourAgo);
  const today = berlinDate(new Date());
  if (s.videos.enabled && db.get('videos:day') !== today) {
    try { const n = await discoverVideos(db, s, say, {ask}); db.set('videos:day', today); say(`${n} new videos in the studio`); } catch (e) { db.log('error', `videos: ${(e as Error).message}`); say(`videos: ${(e as Error).message}`); }
  }
  // viral posts get old within hours, so they are looked for in every run
  if (s.videos.enabled) try { say(`${await discoverViral(db, s, {ask})} viral posts found`); } catch (e) { db.log('error', `viral: ${(e as Error).message}`); }
  const made = db.posts('newsId IS NOT NULL OR videoId IS NOT NULL').filter((p) => berlinDate(new Date(p.createdAt)) === today).length;
  let left = Math.min(s.news.draftsPerRun, s.news.draftsPerDay - made);
  const attempt = async (name: string, f: () => Promise<{postId: number | null; note: string}>) => { try { const r = await f(); say(r.postId ? `commentary ${r.postId} waits for your choice: ${name}` : `no commentary on "${name}": ${r.note}`); if (r.postId) left--; } catch (e) { db.log('error', `${name}: ${(e as Error).message}`); } };
  const recent = new Date(Date.now() - 4 * 864e5).toISOString();
  const lastTopic = db.posts('videoId IS NOT NULL').at(-1)?.topic;
  const vids = videos(db, "status = 'new' AND note IS NULL AND foundAt > ?", recent).sort((a, b) => Number(VIDEO_TOPIC[a.category] === lastTopic) - Number(VIDEO_TOPIC[b.category] === lastTopic));
  // mostly viral posts with captions, one longer thought
  const viral = vids.filter((v) => v.platform === 'x' && Date.now() - Date.parse(v.publishedAt!) < s.videos.viralMaxAgeHours * 36e5).sort((a, b) => b.publishedAt!.localeCompare(a.publishedAt!)), kinds = new Set<string>();
  for (const v of viral) { if (left <= 1) break; if (kinds.has(v.category)) continue; kinds.add(v.category); await attempt(v.title, () => commentVideo(db, s, v.id, {ask, say})); }
  const other = vids.find((v) => v.platform !== 'x');
  if (left > 1 && other) await attempt(other.title, () => commentVideo(db, s, other.id, {ask, say}));
  if (!s.news.enabled) return;
  const events = news(db, "status = 'new' AND note IS NULL AND importance >= 3 AND foundAt > ?", new Date(Date.now() - 20 * 36e5).toISOString()).filter((n) => /^Reported by|^Allegation/.test(n.verification!)).sort((a, b) => b.importance - a.importance);
  for (const e of events.slice(0, 1)) if (left > 0) await attempt(e.title, () => commentNews(db, s, e.id, ask));
}
export const sourceFile = (id: number) => ['mp4', 'webm'].map((x) => join(MEDIA, `source-${id}.${x}`)).find((f) => existsSync(f));
