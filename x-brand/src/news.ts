// The news desk. Titles, links and times come from the publishers' own feeds. Claude sorts, translates and looks for a second source.
// Nothing found here is ever published without the owner's click.
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {ROOT, type Settings} from './config.ts';
import type {Db, Draft, Visual} from './db.ts';
import {addDrafts} from './plan.ts';
import {similarity} from './text.ts';
import {addDays, berlinDate, berlinTime} from './time.ts';
import {makeVisual} from './visuals.ts';
import {askClaude, cleanVisuals, factCheck, jsonFrom, promptFile, verdictOf, type Verdict} from './writer.ts';
import {LINK, lookupPost} from './xapi.ts';

export interface Feed {name: string; publisher: string; lang: string; url: string}
export interface Headline {id: number; feed: string; publisher: string; lang: string; title: string; teaser: string; url: string; at: string}
export interface Media {url: string; kind: 'youtube' | 'x post'; id: string; title: string; owner: string; at: string | null; note: string}
export interface NewsItem {
  id: number; title: string; summary: string; country: string; category: string; claim: 'fact' | 'allegation' | 'opinion'; importance: number; commentary: string; format: string;
  sources: {url: string; publisher: string; from: 'feed' | 'web'; at?: string; title?: string}[]; media: Media[]; publishedAt: string; foundAt: string; status: 'new' | 'drafting' | 'drafted' | 'dismissed'; postId: number | null; note: string | null; verification?: string;
}
export const CATEGORIES = ['breaking', 'politics', 'conflict', 'sport', 'film', 'technology', 'viral', 'economy'];
const TOPIC: Record<string, string> = {politics: 'politics', conflict: 'politics', sport: 'sport', film: 'film', technology: 'ai'};
export const feeds = (): Feed[] => JSON.parse(readFileSync(join(ROOT, 'news-feeds.json'), 'utf8'));

const clean = (s: string) => s.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/<[^>]+>/g, ' ')
  .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(Math.min(0x10ffff, Number(n)))).replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(Math.min(0x10ffff, parseInt(n, 16)))).replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
/** RSS 2.0 and RDF. Items without a title, link or date are left out: without a date nothing can be called current. */
export function parseFeed(xml: string, f: Feed): Omit<Headline, 'id'>[] {
  const out: Omit<Headline, 'id'>[] = [];
  for (const [, block] of xml.matchAll(/<item[\s>]([\s\S]*?)<\/item>/g)) {
    const get = (t: string) => clean(new RegExp(`<${t}(?:\\s[^>]*)?>([\\s\\S]*?)</${t}>`).exec(block)?.[1] ?? '');
    const at = Date.parse(get('pubDate') || get('dc:date'));
    let url: URL;
    try { url = new URL(get('link')); } catch { continue; }
    if (!get('title') || !Number.isFinite(at) || url.protocol !== 'https:') continue;
    out.push({feed: f.name, publisher: f.publisher, lang: f.lang, title: get('title').slice(0, 240), teaser: get('description').slice(0, 280), url: url.origin + url.pathname, at: new Date(at).toISOString()});
  }
  return out;
}

export async function readFeeds(db: Db, s: Settings, list = feeds(), http: typeof fetch = fetch, now = new Date()): Promise<{fresh: Headline[]; failed: string[]; ok: number}> {
  const failed: string[] = [];
  const all = await Promise.all(list.map(async (f) => {
    try {
      const r = await http(f.url, {headers: {'User-Agent': 'x-brand/1.0 (personal feed reader)'}, signal: AbortSignal.timeout(20000)});
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const items = parseFeed(await r.text(), f);
      if (!items.length) throw new Error('empty');
      return items;
    } catch { failed.push(f.name); return []; }
  }));
  const seen = db.sql.prepare('SELECT 1 FROM news_seen WHERE url = ?');
  const limit = now.getTime() - s.news.maxAgeHours * 36e5;
  const per = all.map((x) => x.filter((i) => Date.parse(i.at) > limit && Date.parse(i.at) < now.getTime() + 15 * 60000 && !seen.get(i.url)).sort((a, b) => b.at.localeCompare(a.at)));
  // take turns, so that a feed with 120 items does not push the others out
  const fresh: Headline[] = [], known = new Set<string>();
  for (let i = 0; fresh.length < 150 && per.some((x) => i < x.length); i++) for (const x of per) if (x[i] && !known.has(x[i].url) && fresh.length < 150) { known.add(x[i].url); fresh.push({id: fresh.length + 1, ...x[i]}); }
  db.set('news:feeds', JSON.stringify({at: now.toISOString(), ok: list.length - failed.length, failed}));
  return {fresh, failed, ok: list.length - failed.length};
}

/** "Confirmed" is counted here, not claimed by a model: at least two different publishers */
export function verification(n: Pick<NewsItem, 'sources' | 'claim'>): string {
  const publishers = new Set(n.sources.map((x) => publisherKey(x)));
  if (n.claim === 'allegation') return `Allegation, ${publishers.size} ${publishers.size === 1 ? 'source' : 'sources'}`;
  if (n.claim === 'opinion') return 'Opinion';
  return publishers.size >= 2 ? `Reported by ${publishers.size} publishers` : 'Only one source so far';
}
const publisherKey = (x: {url: string; publisher: string}) => {
  const host = new URL(x.url).hostname.split('.').slice(-3).join('.');
  return /bbc\.|bbci\./.test(host) ? 'bbc' : /(^|\.)dw\.com$/.test(host) ? 'dw' : host.replace(/^(www|edition|amp|m|en|news)\./, '');
};

/** Checks a video link with the platform itself. Such videos are linked or quoted, never downloaded. */
export async function checkMedia(url: string, newsAt: string, http: typeof fetch = fetch): Promise<Media | null> {
  if (LINK.test(url)) {
    const p = await lookupPost(url, http);
    if (!p) return null;
    const older = Date.parse(newsAt) - Date.parse(p.publishedAt) > 36 * 36e5;
    return {url: p.url, kind: 'x post', id: p.id, title: p.text.slice(0, 200), owner: `@${p.author}`, at: p.publishedAt, note: older ? 'Older than the news. Do not show it as current.' : 'Quote or link only'};
  }
  const id = /^https:\/\/(?:www\.)?(?:youtube\.com\/(?:watch\?v=|shorts\/|live\/)|youtu\.be\/)([\w-]{11})/.exec(url)?.[1];
  if (!id) return null;
  const r = await http(`https://www.youtube.com/oembed?${new URLSearchParams({url: `https://www.youtube.com/watch?v=${id}`, format: 'json'})}`, {signal: AbortSignal.timeout(15000)});
  if (!r.ok) return null;
  const j = (await r.json()) as {title?: string; author_name?: string};
  return {url: `https://www.youtube.com/watch?v=${id}`, kind: 'youtube', id, title: j.title ?? '', owner: j.author_name ?? '', at: null, note: 'Link only. YouTube gives no date here: check that it is current.'};
}

const row = (r: any): NewsItem => { const n = {...r, sources: JSON.parse(r.sources), media: JSON.parse(r.media)} as NewsItem; return {...n, verification: verification(n)}; };
export const news = (db: Db, where = '1', ...args: any[]): NewsItem[] => db.sql.prepare(`SELECT * FROM news WHERE ${where} ORDER BY foundAt DESC, importance DESC`).all(...args).map(row);

interface Found {ids: number[]; extra?: {url: string; publisher: string}[]; title: string; summary: string; country: string; category: string; claim: string; importance: number; commentary: string; format: string; video?: {url: string}[]}
export async function monitor(db: Db, s: Settings, say: (l: string) => void, o: {ask?: typeof askClaude; http?: typeof fetch; list?: Feed[]; now?: Date} = {}): Promise<number> {
  const now = o.now ?? new Date();
  const {fresh, failed, ok} = await readFeeds(db, s, o.list, o.http, now);
  if (!ok) throw new Error('no news feed can be reached');
  say(`${fresh.length} new headlines from ${ok} feeds${failed.length ? `, not reachable: ${failed.join(', ')}` : ''}`);
  if (fresh.length < 5) return 0;
  const recent = news(db, 'foundAt > ?', new Date(now.getTime() - 3 * 864e5).toISOString());
  const found = jsonFrom<Found[]>(await (o.ask ?? askClaude)(s, promptFile('news.md', {
    NOW: `${berlinDate(now)} ${berlinTime(now)}`, COUNTRIES: s.news.countries.join(', '), COUNT: String(s.news.perRun), KNOWN: recent.map((n) => n.title).join('; ') || 'nothing yet',
    ITEMS: fresh.map((h) => `${h.id} | ${h.publisher} | ${h.at.slice(5, 16)} UTC | ${h.lang} | ${h.title} | ${h.teaser}`).join('\n'),
  }), true));
  if (!Array.isArray(found)) throw new Error('the news desk gave no usable answer');
  let n = 0;
  for (const f of found.slice(0, s.news.perRun)) {
    // only ids from the real feeds count. An invented one has no headline behind it and is dropped.
    const heads = (Array.isArray(f.ids) ? f.ids : []).map((id) => fresh.find((h) => h.id === id)).filter((h) => !!h);
    if (!heads.length || !f.title || !f.summary || recent.some((r) => similarity(`${r.title}`, f.title) > 0.5)) continue;
    const newest = heads.map((h) => h.at).sort().at(-1)!;
    const sources: NewsItem['sources'] = heads.map((h) => ({url: h.url, publisher: h.publisher, from: 'feed', at: h.at, title: h.title}));
    for (const x of f.extra ?? []) try { const u = new URL(x.url); if (u.protocol === 'https:' && !/(^|\.)(x|twitter|facebook|reddit|youtube|tiktok|instagram)\.com$/.test(u.hostname) && !sources.some((y) => y.url === x.url)) sources.push({url: x.url, publisher: String(x.publisher ?? u.hostname).slice(0, 60), from: 'web'}); } catch { /* not a link */ }
    const media: Media[] = [];
    for (const v of (f.video ?? []).slice(0, 3)) { const m = await checkMedia(String(v.url), newest, o.http).catch(() => null); if (m) media.push(m); }
    const claim = ['allegation', 'opinion'].includes(f.claim) ? f.claim : 'fact';
    db.sql.prepare('INSERT INTO news (title, summary, country, category, claim, importance, commentary, format, sources, media, publishedAt, foundAt, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)')
      .run(String(f.title).slice(0, 200), String(f.summary).slice(0, 700), String(f.country || 'World').slice(0, 40), CATEGORIES.includes(f.category) ? f.category : 'breaking', claim, Math.min(5, Math.max(1, Math.round(Number(f.importance) || 1))), String(f.commentary ?? '').slice(0, 500), String(f.format ?? 'text').slice(0, 30), JSON.stringify(sources), JSON.stringify(media), newest, now.toISOString(), 'new');
    n++;
  }
  const mark = db.sql.prepare('INSERT OR IGNORE INTO news_seen VALUES (?, ?)');
  db.tx(() => { for (const h of fresh) mark.run(h.url, now.toISOString()); });
  db.sql.prepare('DELETE FROM news_seen WHERE at < ?').run(new Date(now.getTime() - 5 * 864e5).toISOString());
  return n;
}

/** Turns one development into a post. It always lands in "Needs your look". */
export async function draftNews(db: Db, s: Settings, id: number, ask: typeof askClaude = askClaude, now = new Date()): Promise<{postId: number | null; note: string}> {
  const n = news(db, 'id = ?', id)[0];
  if (!n) throw new Error('This news item does not exist.');
  if (n.status === 'drafted') throw new Error('There is already a post for this.');
  const done = (postId: number | null, note: string) => { db.sql.prepare('UPDATE news SET status = ?, postId = ?, note = ? WHERE id = ?').run(postId ? 'drafted' : 'new', postId, note, id); return {postId, note}; };
  try {
    const item = JSON.stringify({title: n.title, summary: n.summary, country: n.country, category: n.category, claim: n.claim, verification: n.verification, context: n.commentary, suggestedFormat: n.format, sources: n.sources, media: n.media.map(({url, kind, id: mediaId, title, owner, at, note}) => ({url, kind, id: mediaId, title, owner, at, note}))}, null, 1);
    let draft!: Draft, v: Verdict | undefined;
    // a graphic whose words do not fit is found out now, not when the owner wants to publish
    const draw = async (list: Visual[]): Promise<Visual[]> => { const out: Visual[] = []; for (const [i, x] of list.entries()) out.push(x.kind === 'graphic' ? await makeVisual({db, s, handle: db.get('channelName') ?? s.handle, paid: false}, {id: `n${id}`, topic: draft.topic}, x, i) : x); return out; };
    // one correction is allowed: the writer hears what the fact check found, then everything is checked again from the start
    for (let round = 0; round < 2; round++) {
      const correction = round ? `\n\nYour first version was stopped by the fact check:\n${JSON.stringify({texts: draft.texts, visuals: draft.visuals})}\nReason: ${v?.reason}\nCorrect exactly that, or leave the doubtful part out. Fewer details are better than a wrong one.` : '';
      const a = jsonFrom<Draft & {skip?: string; quote?: string | number | null}>(await ask(s, promptFile('news-post.md', {NOW: `${berlinDate(now)} ${berlinTime(now)}`, ITEM: item + correction}), true));
      if (a.skip) { db.sql.prepare("UPDATE news SET status = 'dismissed', note = ? WHERE id = ?").run(String(a.skip).slice(0, 300), id); return {postId: null, note: a.skip}; }
      let visuals: Visual[] = cleanVisuals(a.visuals);
      if (n.category === 'conflict') visuals = visuals.filter((v) => v.kind !== 'ai');
      const quoteId = n.media.find((m) => m.kind === 'x post' && m.id === String(a.quote ?? ''))?.id;
      // only links to the checked media may stand in the text
      const texts = (a.texts ?? []).slice(0, 1).map((t) => t.replace(/https?:\/\/\S+/g, (u) => (n.media.some((m) => m.url === u.replace(/[).,]+$/, '')) ? u : '')).trim());
      draft = {topic: TOPIC[n.category] ?? 'news', format: visuals.length ? 'image' : a.format === 'image' ? 'short' : a.format, texts, hook: a.hook, visuals, sources: [...(a.sources ?? []), ...n.sources.map((x) => ({url: x.url, claim: x.title ?? n.title}))].filter((x, i, l) => l.findIndex((y) => y.url === x.url) === i).slice(0, 8),
        validUntil: addDays(berlinDate(now), ['film', 'technology', 'viral'].includes(n.category) ? 2 : 1), newsId: id, quoteId, ownerOk: false, personal: false};
      try { draft.visuals = await draw(draft.visuals ?? []); } catch (e) {
        v = {index: 0, verdict: 'unclear', reason: `The graphic cannot be used: ${(e as Error).message}. Use fewer or shorter words in it.`};
        if (!round) continue;
        draft.visuals = []; draft.format = 'short'; // the text alone is enough
      }
      v = (await factCheck(s, [draft], ask)).find((x) => x.index === 0);
      if (verdictOf(v) !== 'unverified') break;
    }
    const r = addDrafts(db, s, [{...draft, verified: verdictOf(v), note: v?.reason}]);
    if (r.refused.length) return done(null, r.refused[0]);
    return done(db.posts('newsId = ?', id).at(-1)!.id, v?.reason ?? '');
  } catch (e) { done(null, (e as Error).message.slice(0, 300)); throw e; }
}

/** One round: read, sort, and draft the most important ones */
export async function newsRun(db: Db, s: Settings, say: (l: string) => void, ask: typeof askClaude = askClaude): Promise<void> {
  if (!s.news.enabled) return;
  const n = await monitor(db, s, say, {ask});
  if (n) say(`${n} developments in the news feed`);
  const today = berlinDate(new Date());
  let left = Math.min(s.news.draftsPerRun, s.news.draftsPerDay - db.posts('newsId IS NOT NULL').filter((p) => berlinDate(new Date(p.createdAt)) === today).length);
  const used = new Set<string>();
  for (const x of news(db, "status = 'new' AND note IS NULL AND importance >= 3 AND foundAt > ?", new Date(Date.now() - 8 * 36e5).toISOString()).sort((a, b) => b.importance - a.importance)) {
    if (left <= 0) break;
    // different subjects, and nothing that only one publisher reports
    if (used.has(x.category) || new Set(x.sources.map(publisherKey)).size < 2) continue;
    used.add(x.category); left--;
    try { const r = await draftNews(db, s, x.id, ask); say(r.postId ? `news post ${r.postId} waits for your approval: ${x.title}` : `no post about "${x.title}": ${r.note}`); } catch (e) { db.log('error', `news ${x.id}: ${(e as Error).message}`); }
  }
  // old news is only noise
  db.sql.prepare("DELETE FROM news WHERE foundAt < ? AND status <> 'drafted'").run(new Date(Date.now() - 7 * 864e5).toISOString());
}
