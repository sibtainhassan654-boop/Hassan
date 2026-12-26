// Finds videos worth a comment and settles the question of rights first.
//  reusable  = a licence or public domain that the source itself states in its data. Only these are ever downloaded.
//  link only = everything else. The post quotes or links the original, so the owner keeps the views and the credit.
import {createWriteStream} from 'node:fs';
import {mkdir, rm, stat} from 'node:fs/promises';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {Readable} from 'node:stream';
import {pipeline} from 'node:stream/promises';
import {ROOT, type Settings} from './config.ts';
import type {Db} from './db.ts';
import {polite} from './photo.ts';
import {LINK, lookupPost} from './xapi.ts';

export type Rights = 'reusable' | 'link only';
export interface VideoItem {
  id: number; platform: 'youtube' | 'x' | 'tiktok' | 'reddit' | 'instagram' | 'commons' | 'nasa'; remoteId: string; url: string; title: string; description: string; owner: string; publishedAt: string | null;
  category: string; country: string; rights: Rights; licence: string; rightsNote: string; download: string | null; captions: string | null; credit: string; verified: string; why: string; seconds: number | null;
  status: 'new' | 'working' | 'drafted' | 'dismissed'; postId: number | null; note: string | null; foundAt: string;
}
type NewVideo = Omit<VideoItem, 'id' | 'status' | 'postId' | 'note' | 'foundAt'>;
export const VIDEO_CATEGORIES = ['viral', 'comedy', 'film', 'politics', 'conflict', 'accident', 'sport', 'speech', 'world', 'technology', 'culture'];
const UA = {'User-Agent': 'x-brand/1.0 (personal publishing tool)'};
const plain = (s: string) => s.replace(/<[^>]+>/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#0?39;|&apos;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
const WHY_LINK: Record<string, string> = {
  youtube: 'YouTube does not allow downloads, not even of videos with a free licence. Share the link.',
  x: 'The video belongs to the person who posted it. Quote the original post.', tiktok: 'TikTok videos belong to their creators. Share the link.', reddit: 'Often re-posted by others. Share the link and look for the first source.', instagram: 'Belongs to its creator, and Instagram gives no public check. Share the link.',
};

// ---- official channels, through YouTube's public feeds
export interface Channel {id: string; name: string; category: string; country: string}
export const channels = (): Channel[] => JSON.parse(readFileSync(join(ROOT, 'video-channels.json'), 'utf8'));
export async function readChannels(days: number, list = channels(), http: typeof fetch = fetch, now = Date.now()): Promise<{videos: NewVideo[]; failed: string[]}> {
  const failed: string[] = [];
  const all = await Promise.all(list.map(async (c) => {
    try {
      const r = await http(`https://www.youtube.com/feeds/videos.xml?channel_id=${c.id}`, {headers: UA, signal: AbortSignal.timeout(20000)});
      if (!r.ok) throw new Error();
      const xml = await r.text(), out: NewVideo[] = [];
      for (const [, e] of xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)) {
        const get = (t: string) => plain(new RegExp(`<${t}[^>]*>([\\s\\S]*?)</${t}>`).exec(e)?.[1] ?? '');
        const id = get('yt:videoId'), at = Date.parse(get('published'));
        if (!/^[\w-]{11}$/.test(id) || !Number.isFinite(at) || now - at > days * 864e5) continue;
        out.push({platform: 'youtube', remoteId: id, url: `https://www.youtube.com/watch?v=${id}`, title: get('title').slice(0, 200), description: get('media:description').slice(0, 700), owner: c.name, publishedAt: new Date(at).toISOString(), category: c.category, country: c.country, rights: 'link only', licence: 'all rights with the owner', rightsNote: WHY_LINK.youtube, download: null, captions: null, credit: c.name, verified: `Official channel of ${c.name}, date from YouTube`, why: '', seconds: null});
      }
      return out;
    } catch { failed.push(c.name); return []; }
  }));
  return {videos: all.flat(), failed};
}

/** Any link the owner or the web search brings. The platform itself has to confirm title and owner. */
export async function fromLink(url: string, http: typeof fetch = fetch): Promise<NewVideo> {
  const base = {category: 'viral', country: 'World', rights: 'link only' as const, licence: 'all rights with the owner', download: null, captions: null, why: '', seconds: null, description: ''};
  if (LINK.test(url)) {
    const p = await lookupPost(url, http);
    if (!p) throw new Error('X does not show this post. It was deleted or is private.');
    return {...base, platform: 'x', remoteId: p.id, url: p.url, title: p.text.slice(0, 200), description: p.text, owner: `@${p.author}`, credit: `@${p.author}`, publishedAt: p.publishedAt, rightsNote: WHY_LINK.x, verified: 'Text, author and date confirmed by X. Whether the author filmed it is not known.'};
  }
  const yt = /^https:\/\/(?:www\.|m\.)?(?:youtube\.com\/(?:watch\?(?:.*&)?v=|shorts\/|live\/)|youtu\.be\/)([\w-]{11})/.exec(url)?.[1];
  const tt = /^https:\/\/(?:www\.)?tiktok\.com\/@([\w.]+)\/video\/(\d+)/.exec(url);
  const rd = /^https:\/\/(?:www\.)?reddit\.com\/r\/\w+\/comments\/(\w+)/.exec(url);
  const ig = /^https:\/\/(?:www\.)?instagram\.com\/(?:reel|p)\/([\w-]+)/.exec(url);
  const ask = async (endpoint: string) => { const r = await http(endpoint, {headers: UA, signal: AbortSignal.timeout(20000)}); if (!r.ok) throw new Error('The platform does not confirm this video. It may be private or deleted.'); return (await r.json()) as {title?: string; author_name?: string}; };
  if (yt) { const clean = `https://www.youtube.com/watch?v=${yt}`, j = await ask(`https://www.youtube.com/oembed?${new URLSearchParams({url: clean, format: 'json'})}`); return {...base, platform: 'youtube', remoteId: yt, url: clean, title: j.title ?? '', owner: j.author_name ?? '', credit: j.author_name ?? '', publishedAt: null, rightsNote: WHY_LINK.youtube, verified: 'Title and channel confirmed by YouTube. Date unknown.'}; }
  if (tt) { const j = await ask(`https://www.tiktok.com/oembed?${new URLSearchParams({url})}`); return {...base, platform: 'tiktok', remoteId: tt[2], url: `https://www.tiktok.com/@${tt[1]}/video/${tt[2]}`, title: (j.title ?? '').slice(0, 200), owner: j.author_name ?? tt[1], credit: `@${tt[1]} on TikTok`, publishedAt: new Date(Number(BigInt(tt[2]) >> 32n) * 1000).toISOString(), rightsNote: WHY_LINK.tiktok, verified: 'Title and creator confirmed by TikTok'}; }
  if (rd) { const j = await ask(`https://www.reddit.com/oembed?${new URLSearchParams({url})}`); return {...base, platform: 'reddit', remoteId: rd[1], url: url.split('?')[0], title: (j.title ?? '').slice(0, 200), owner: j.author_name ?? '', credit: j.author_name ?? '', publishedAt: null, rightsNote: WHY_LINK.reddit, verified: 'Title confirmed by Reddit. The poster is often not the maker.'}; }
  if (ig) return {...base, platform: 'instagram', remoteId: ig[1], url: url.split('?')[0], title: 'Instagram video', owner: 'unknown', credit: '', publishedAt: null, rightsNote: WHY_LINK.instagram, verified: 'NOT confirmed: Instagram gives no public check'};
  throw new Error('Use a link to a single video on X, YouTube, TikTok, Reddit or Instagram.');
}

// ---- sources with free footage
const FREE = /^(cc0|public domain|pd\b|cc by(-sa)? \d(\.\d)?)/i;
export async function searchCommons(q: string, http: typeof fetch = fetch): Promise<NewVideo[]> {
  const p = new URLSearchParams({action: 'query', format: 'json', formatversion: '2', generator: 'search', gsrsearch: `${q} filetype:video`, gsrnamespace: '6', gsrlimit: '10', prop: 'videoinfo', viprop: 'url|size|mime|extmetadata|derivatives|timestamp'});
  const r = await polite(http, `https://commons.wikimedia.org/w/api.php?${p}`, {headers: UA, signal: AbortSignal.timeout(30000)});
  if (!r.ok) throw new Error(`Wikimedia Commons: HTTP ${r.status}`);
  const out: NewVideo[] = [];
  for (const x of (((await r.json()) as any).query?.pages ?? []).sort((a: any, b: any) => a.index - b.index)) {
    const i = x.videoinfo?.[0], m = i?.extmetadata ?? {};
    const licence = plain(m.LicenseShortName?.value ?? ''), author = plain(m.Artist?.value ?? '').slice(0, 80);
    if (!i || !FREE.test(licence) || /\b(nc|nd)\b/i.test(licence) || (!author && !/cc0|public|^pd/i.test(licence)) || !(i.duration > 3)) continue;
    // a smaller version is enough for a phone and kinder to Wikimedia
    const small = (i.derivatives ?? []).filter((d: any) => /^video\//.test(d.type ?? '') && d.height >= 360 && d.height <= 720).sort((a: any, b: any) => b.height - a.height)[0];
    const link = String(small?.src ?? i.url), title = String(x.title).replace(/^File:|\.\w+$/g, '');
    if (!/^https:\/\/upload\.wikimedia\.org\//.test(link)) continue;
    out.push({platform: 'commons', remoteId: x.title, url: i.descriptionurl, title, description: plain(m.ImageDescription?.value ?? '').slice(0, 700), owner: author || 'public domain', publishedAt: null, category: 'culture', country: 'World', rights: 'reusable', licence, rightsNote: `Wikimedia Commons states: ${licence}.${/cc by/i.test(licence) ? ' The name must be shown.' : ''}${/sa/i.test(licence) ? ' Your edited version is under the same licence.' : ''}`, download: link.split('?')[0], captions: null, credit: [author, licence, 'Wikimedia Commons'].filter(Boolean).join(', '), verified: 'Licence and author from Wikimedia Commons', why: '', seconds: Math.round(i.duration)});
  }
  return out;
}
/** NASA's own material is free of copyright in the USA and may be used with credit. Not free: material of others inside it, and the NASA logo as an endorsement. */
export async function searchNasa(q: string, http: typeof fetch = fetch): Promise<NewVideo[]> {
  const r = await http(`https://images-api.nasa.gov/search?${new URLSearchParams({q, media_type: 'video'})}`, {headers: UA, signal: AbortSignal.timeout(30000)});
  if (!r.ok) throw new Error(`NASA: HTTP ${r.status}`);
  const out: NewVideo[] = [];
  for (const i of (((await r.json()) as any).collection?.items ?? []).slice(0, 6)) {
    const d = i.data?.[0], text = plain(`${d?.description ?? ''}`);
    // anything that names another owner is not taken
    if (!d || /copyright|©|\bESA\b|SpaceX|courtesy of|getty|music (by|from|provided)|universal production/i.test(`${text} ${d.secondary_creator ?? ''}`)) continue;
    const a = await http(`https://images-assets.nasa.gov/video/${encodeURIComponent(d.nasa_id)}/collection.json`, {headers: UA, signal: AbortSignal.timeout(20000)}).then((x) => (x.ok ? x.json() : [])).catch(() => []) as string[];
    const files = a.map((u) => u.replace(/^http:/, 'https:')).filter((u) => u.startsWith('https://images-assets.nasa.gov/'));
    const file = ['~medium.mp4', '~small.mp4', '~large.mp4', '~mobile.mp4', '~orig.mp4'].map((e) => files.find((u) => u.endsWith(e))).find(Boolean);
    if (!file) continue;
    out.push({platform: 'nasa', remoteId: d.nasa_id, url: `https://images.nasa.gov/details/${encodeURIComponent(d.nasa_id)}`, title: String(d.title).slice(0, 200), description: text.slice(0, 700), owner: `NASA${d.center ? ` ${d.center}` : ''}`, publishedAt: d.date_created ?? null, category: 'technology', country: 'United States', rights: 'reusable', licence: 'NASA media, no copyright in the USA', rightsNote: 'NASA allows use with credit. Do not suggest that NASA supports you, and check for people or music of others.', download: encodeURI(decodeURI(file)), captions: files.find((u) => u.endsWith('.srt')) ?? null, credit: 'NASA', verified: 'From NASA\'s own library', why: '', seconds: null});
  }
  return out;
}

export function addVideo(db: Db, v: NewVideo): number | null {
  const cols = Object.keys(v) as (keyof NewVideo)[];
  const r = db.sql.prepare(`INSERT OR IGNORE INTO videos (${cols}, status, foundAt) VALUES (${cols.map(() => '?')}, 'new', ?)`).run(...cols.map((k) => (v[k] ?? null) as any), new Date().toISOString());
  return r.changes ? Number(r.lastInsertRowid) : null;
}
export const videos = (db: Db, where = '1', ...args: any[]): VideoItem[] => db.sql.prepare(`SELECT * FROM videos WHERE ${where} ORDER BY id DESC`).all(...args) as unknown as VideoItem[];

const HOSTS = ['upload.wikimedia.org', 'images-assets.nasa.gov'];
/** The gate for every download: free licence on record, known host, sane size */
export async function download(v: Pick<VideoItem, 'rights' | 'download' | 'id'>, dir: string, http: typeof fetch = fetch, maxMb = 220): Promise<string> {
  if (v.rights !== 'reusable' || !v.download) throw new Error('This video may only be linked, not downloaded.');
  const u = new URL(v.download);
  if (u.protocol !== 'https:' || !HOSTS.includes(u.hostname)) throw new Error('This source is not on the list of free video sources.');
  await mkdir(dir, {recursive: true});
  const file = join(dir, `source-${v.id}.${/\.mp4$/i.test(u.pathname) ? 'mp4' : 'webm'}`);
  if (await stat(file).then((s) => s.size > 1000, () => false)) return file;
  const r = await polite(http, u, {headers: UA, signal: AbortSignal.timeout(240000)});
  if (!r.ok || !r.body) throw new Error(`the video could not be loaded (HTTP ${r.status})`);
  if (new URL(r.url || u.href).hostname !== u.hostname) throw new Error('the video moved to an unknown address');
  if (Number(r.headers.get('content-length')) > maxMb * 1e6) throw new Error('the video file is too large');
  let size = 0;
  try {
    await pipeline(Readable.fromWeb(r.body as any), async function* (src) { for await (const part of src) { size += part.length; if (size > maxMb * 1e6) throw new Error('the video file is too large'); yield part; } }, createWriteStream(file));
  } catch (e) { await rm(file, {force: true}); throw e; }
  return file;
}
export interface Line {from: number; to: number; text: string}
export function parseSrt(s: string): Line[] {
  const t = (x: string) => { const m = /(\d+):(\d+):(\d+)[,.](\d+)/.exec(x); return m ? +m[1] * 3600 + +m[2] * 60 + +m[3] + +m[4] / 1000 : NaN; };
  return s.replace(/\r/g, '').split(/\n\n+/).map((b) => { const l = b.split('\n'), i = l.findIndex((x) => x.includes('-->')); if (i < 0) return null; const [a, z] = l[i].split('-->'); return {from: t(a), to: t(z), text: plain(l.slice(i + 1).join(' '))}; }).filter((x): x is Line => !!x && Number.isFinite(x.from) && Number.isFinite(x.to) && !!x.text);
}
