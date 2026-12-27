// Official X API, reading only. Optional: needs X_BEARER_TOKEN (paid). This file has no function that posts, likes or follows.
// Endpoints: GET /2/tweets/search/recent and GET /2/users/by/username/:username (https://docs.x.com/x-api)
const API = 'https://api.x.com/2';
export interface FoundPost {/** has a picture or video */ media?: boolean; lang?: string; id: string; text: string; author: string; authorName: string; followers: number; publishedAt: string; likes: number; replies: number; url: string}
export const xApiReady = () => !!process.env.X_BEARER_TOKEN?.trim();

async function get(path: string, q: Record<string, string>, http: typeof fetch): Promise<any> {
  const token = process.env.X_BEARER_TOKEN?.trim();
  if (!token) throw new Error('X_BEARER_TOKEN is not set');
  const r = await http(`${API}${path}?${new URLSearchParams(q)}`, {headers: {Authorization: `Bearer ${token}`}, signal: AbortSignal.timeout(30000)});
  if (r.status === 401 || r.status === 403) throw new Error('the X API refused the key or its plan');
  if (r.status === 402 || r.status === 429) throw new Error('the X API limit or credit is used up');
  if (!r.ok) throw new Error(`X API: HTTP ${r.status}`);
  return r.json();
}
export async function searchPosts(query: string, max: number, http: typeof fetch = fetch): Promise<FoundPost[]> {
  const j = await get('/tweets/search/recent', {
    query: `${query} lang:en -is:retweet -is:reply`, max_results: String(Math.min(100, Math.max(10, max))), sort_order: 'relevancy',
    'tweet.fields': 'created_at,public_metrics,author_id,possibly_sensitive', expansions: 'author_id', 'user.fields': 'username,name,public_metrics',
  }, http);
  const users = new Map<string, any>((j.includes?.users ?? []).map((u: any) => [u.id, u]));
  return (j.data ?? []).filter((t: any) => !t.possibly_sensitive && users.has(t.author_id)).map((t: any) => {
    const u = users.get(t.author_id);
    return {id: t.id, text: t.text, author: u.username, authorName: u.name, followers: u.public_metrics?.followers_count ?? 0, publishedAt: t.created_at, likes: t.public_metrics?.like_count ?? 0, replies: t.public_metrics?.reply_count ?? 0, url: `https://x.com/${u.username}/status/${t.id}`};
  });
}
export async function followerCount(handle: string, http: typeof fetch = fetch): Promise<number> {
  const j = await get(`/users/by/username/${encodeURIComponent(handle.replace(/^@/, ''))}`, {'user.fields': 'public_metrics'}, http);
  const n = j.data?.public_metrics?.followers_count;
  if (typeof n !== 'number') throw new Error('the X API gave no follower count');
  return n;
}
/** What X itself says about a public post, through its official embed service (https://docs.x.com/x-for-websites/oembed-api). Needs no key. null = deleted or private. */
export async function lookupPost(url: string, http: typeof fetch = fetch): Promise<FoundPost | null> {
  const m = LINK.exec(url.trim());
  if (!m) throw new Error('This is not a link to a post on X.');
  const r = await http(`https://publish.x.com/oembed?${new URLSearchParams({url: `https://x.com/${m[1]}/status/${m[2]}`, omit_script: '1', hide_thread: 'true', dnt: 'true'})}`, {signal: AbortSignal.timeout(20000)});
  if (r.status === 404 || r.status === 403) return null;
  if (!r.ok) throw new Error(`X did not answer (HTTP ${r.status})`);
  const j = (await r.json()) as {html?: string; author_name?: string; author_url?: string};
  const p = /<p[^>]*>([\s\S]*?)<\/p>/.exec(j.html ?? '')?.[1] ?? '';
  const text = p.replace(/<br\s*\/?>/g, '\n').replace(/<a [^>]*>(https?:\/\/t\.co|pic\.)[\s\S]*?<\/a>/g, '').replace(/<[^>]+>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#0?39;/g, "'").replace(/&amp;/g, '&').trim();
  const lang = /<p[^>]*\blang="(\w+)/.exec(j.html ?? '')?.[1];
  const author = /\/(\w{1,15})\/?$/.exec(j.author_url ?? '')?.[1] ?? m[1];
  return {id: m[2], text, lang, media: /pic\.(twitter|x)\.com|t\.co/.test(p), author, authorName: j.author_name ?? '', followers: -1, publishedAt: timeOfId(m[2]).toISOString(), likes: 0, replies: 0, url: `https://x.com/${author}/status/${m[2]}`};
}
export const LINK = /^https:\/\/(?:www\.|mobile\.)?(?:x|twitter)\.com\/(\w{1,15})\/status\/(\d{10,20})/;
/** X's official like link: opens X, the person presses "Like" there */
export const likeLink = (id: string) => `https://x.com/intent/like?${new URLSearchParams({tweet_id: id})}`;
/** X writes the time of posting into every post ID. Works without any API. */
export const timeOfId = (id: string) => new Date(Number(BigInt(id) >> 22n) + 1288834974657);
/** X's official reply link: opens X with the text filled in. The person presses "Reply" there. */
/** Opens X with a quote of the post. The owner presses Post. */
export const quoteLink = (url: string, text: string) => `https://x.com/intent/post?${new URLSearchParams({text, url})}`;
export const replyLink = (id: string, text: string) => `https://x.com/intent/post?${new URLSearchParams({in_reply_to: id, text})}`;
