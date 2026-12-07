// Polite HTTP client: identifies itself, rate-limits per host, retries, and
// caches responses on disk (.cache/http) so re-runs don't hit APIs again.
import {createHash} from 'node:crypto';
import {existsSync, mkdirSync, readFileSync, unlinkSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {EnvHttpProxyAgent, setGlobalDispatcher} from 'undici';

if (process.env.HTTPS_PROXY || process.env.https_proxy) {
  setGlobalDispatcher(new EnvHttpProxyAgent());
}

// Wikimedia & OSM policies ask for a User-Agent with contact details.
// Set TRAVEL_VIDEO_CONTACT (an email or URL) to get friendlier rate limits.
export const USER_AGENT =
  process.env.TRAVEL_VIDEO_UA ??
  `GermanyTravelVideoGen/0.1 (itinerary video generator${process.env.TRAVEL_VIDEO_CONTACT ? `; ${process.env.TRAVEL_VIDEO_CONTACT}` : ''}) Node.js`;

const CACHE_DIR = join(process.cwd(), '.cache', 'http');
mkdirSync(CACHE_DIR, {recursive: true});

// Minimum delay between requests per host (ms) – respects public API policies
// (Nominatim: max 1 req/s; Overpass & Wikimedia: be gentle).
const HOST_DELAY: Record<string, number> = {
  'nominatim.openstreetmap.org': 1100,
  'overpass-api.de': 1500,
  'maps.mail.ru': 1500,
  'overpass.private.coffee': 1500,
  'routing.openstreetmap.de': 600,
  'api.heigit.org': 1600, // ORS free tier: 40 req/min
  'commons.wikimedia.org': 1200,
  'www.wikidata.org': 1000,
  'query.wikidata.org': 2000,
  'en.wikipedia.org': 300,
  'de.wikipedia.org': 300,
  'upload.wikimedia.org': 1500,
  'thumb.wikimedia.org': 1500,
  'tiles.openfreemap.org': 50,
};
const lastHit = new Map<string, number>();

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

const throttle = async (url: string) => {
  const host = new URL(url).host;
  const gap = HOST_DELAY[host] ?? 200;
  const last = lastHit.get(host) ?? 0;
  const wait = last + gap - Date.now();
  lastHit.set(host, Math.max(Date.now(), last + gap));
  if (wait > 0) await sleep(wait);
};

export interface FetchOpts {
  method?: 'GET' | 'POST';
  body?: string;
  headers?: Record<string, string>;
  cache?: boolean;
  retries?: number;
  timeoutMs?: number;
}

const cacheKey = (url: string, o: FetchOpts) =>
  createHash('sha1')
    .update(url + '|' + (o.method ?? 'GET') + '|' + (o.body ?? ''))
    .digest('hex');

export async function fetchBuffer(url: string, o: FetchOpts = {}): Promise<Buffer> {
  const key = cacheKey(url, o);
  const file = join(CACHE_DIR, key);
  if (o.cache !== false && existsSync(file)) return readFileSync(file);
  const retries = o.retries ?? 4;
  let lastErr: unknown;
  for (let attempt = 0; attempt <= retries; attempt++) {
    await throttle(url);
    try {
      const res = await fetch(url, {
        method: o.method ?? 'GET',
        body: o.body,
        headers: {'User-Agent': USER_AGENT, Accept: '*/*', ...o.headers},
        signal: AbortSignal.timeout(o.timeoutMs ?? 60000),
      });
      if (res.status === 429 || res.status >= 500) {
        const ra = Number(res.headers.get('retry-after'));
        await sleep((Number.isFinite(ra) && ra > 0 ? Math.min(ra, 120) : 20 * (attempt + 1)) * 1000);
        throw new Error(`HTTP ${res.status} for ${url}`);
      }
      if (!res.ok) {
        const text = await res.text().catch(() => '');
        const err = new Error(`HTTP ${res.status} for ${url}: ${text.slice(0, 300)}`);
        (err as Error & {fatal?: boolean}).fatal = true;
        throw err;
      }
      const buf = Buffer.from(await res.arrayBuffer());
      if (o.cache !== false) writeFileSync(file, buf);
      return buf;
    } catch (e) {
      lastErr = e;
      if ((e as {fatal?: boolean}).fatal) break;
      await sleep(1500 * 2 ** attempt);
    }
  }
  throw lastErr;
}

export async function fetchJson<T = any>(url: string, o: FetchOpts = {}): Promise<T> {
  const buf = await fetchBuffer(url, {...o, headers: {Accept: 'application/json', ...o.headers}});
  try {
    return JSON.parse(buf.toString('utf8')) as T;
  } catch {
    // never keep an error page in the cache
    const f = join(CACHE_DIR, cacheKey(url, o));
    if (existsSync(f)) unlinkSync(f);
    throw new Error(`Invalid JSON from ${url}: ${buf.toString('utf8').slice(0, 200)}`);
  }
}

export const qs = (params: Record<string, string | number | boolean | undefined>) =>
  Object.entries(params)
    .filter(([, v]) => v !== undefined)
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`)
    .join('&');

export const today = () => new Date().toISOString().slice(0, 10);

export const forgetCached = (url: string, o: FetchOpts = {}) => {
  const f = join(CACHE_DIR, cacheKey(url, {...o, headers: undefined}));
  if (existsSync(f)) unlinkSync(f);
};
