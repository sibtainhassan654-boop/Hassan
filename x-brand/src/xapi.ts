// Official X API, reading only. Optional: needs X_BEARER_TOKEN (paid). This file has no function that posts, likes or follows.
// Endpoints: GET /2/tweets/search/recent and GET /2/users/by/username/:username (https://docs.x.com/x-api)
const API = 'https://api.x.com/2';
export interface FoundPost {id: string; text: string; author: string; authorName: string; followers: number; publishedAt: string; likes: number; replies: number; url: string}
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
/** X writes the time of posting into every post ID. Works without any API. */
export const timeOfId = (id: string) => new Date(Number(BigInt(id) >> 22n) + 1288834974657);
/** X's official reply link: opens X with the text filled in. The person presses "Reply" there. */
export const replyLink = (id: string, text: string) => `https://x.com/intent/post?${new URLSearchParams({in_reply_to: id, text})}`;
