// Buffer API (GraphQL at api.buffer.com, file uploads at uploads.buffer.com).
// Docs: https://developers.buffer.com/guides/posts-and-scheduling.html and /guides/hosting-media.html
import {open, stat} from 'node:fs/promises';
import {basename} from 'node:path';
import type {Platform} from '../social/types';
import {PublishError, type Channel, type Metrics, type NewPost, type Publisher, type RemotePost} from './types';

const API = 'https://api.buffer.com';
const UPLOADS = 'https://uploads.buffer.com/uploads';
const PART = 24 * 1024 * 1024; // Buffer takes up to 100 MB per request; small parts survive a weak line
const SERVICES: Record<string, Platform> = {instagram: 'instagram', tiktok: 'tiktok', youtube: 'youtube'};
const TRAVEL = '19'; // YouTube category "Travel & Events"

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export interface BufferOptions {
  key: string;
  fetch?: typeof fetch;
  /** Waiting times between tries, in ms */
  waits?: number[];
}

export function bufferFromEnv(): Publisher {
  const key = process.env.BUFFER_API_KEY?.trim();
  if (!key) throw new PublishError('auth', 'BUFFER_API_KEY is empty. Copy .env.example to .env and put the key there.');
  return new Buffer_({key});
}

/** Text of an error answer without anything that could be secret or endless */
const brief = (s: string) => s.replace(/\s+/g, ' ').slice(0, 300);

function httpError(status: number, body: string, headers: Headers): PublishError {
  if (status === 401) return new PublishError('auth', 'the key is wrong or was revoked. Make a new one at https://publish.buffer.com/settings/api');
  if (status === 403) return new PublishError('auth', /insufficient_scope/.test(body) ? 'the key may not upload files. Make a new key with all permissions, assets:read and assets:write too, at https://publish.buffer.com/settings/api' : `access refused (${brief(body)})`);
  if (status === 429) return new PublishError('temporary', 'too many requests, Buffer asks to wait', Number(headers.get('retry-after')) || 900);
  if (status >= 500 || status === 408) return new PublishError('temporary', `Buffer has a problem (HTTP ${status})`);
  return new PublishError('invalid', `HTTP ${status}: ${brief(body)}`);
}

class Buffer_ implements Publisher {
  private org?: string;
  private readonly http: typeof fetch;
  private readonly waits: number[];
  constructor(private readonly o: BufferOptions) {
    this.http = o.fetch ?? fetch;
    this.waits = o.waits ?? [2000, 8000, 25000];
  }
  private get auth() {
    return {Authorization: `Bearer ${this.o.key}`};
  }

  /** Tries again after short failures. `once` = the call creates something and must not be repeated blindly. */
  private async gql<T>(query: string, variables: Record<string, unknown> = {}, once = false): Promise<T> {
    for (let i = 0; ; i++) {
      try {
        let res: Response;
        let body: string;
        try {
          res = await this.http(API, {method: 'POST', headers: {...this.auth, 'Content-Type': 'application/json'}, body: JSON.stringify({query, variables}), signal: AbortSignal.timeout(60000)});
          body = await res.text();
        } catch {
          throw new PublishError(once ? 'unknown' : 'temporary', 'no answer from Buffer');
        }
        if (!res.ok && !body.includes('"errors"')) {
          const e = httpError(res.status, body, res.headers);
          throw once && res.status >= 500 ? new PublishError('unknown', e.message) : e;
        }
        const j = JSON.parse(body) as {data?: T; errors?: {message: string; extensions?: {code?: string; retryAfterSeconds?: number}}[]};
        const err = j.errors?.[0];
        if (!err && j.data) return j.data;
        const code = err?.extensions?.code;
        if (code === 'UNAUTHORIZED' || code === 'FORBIDDEN') throw new PublishError('auth', brief(err!.message));
        if (code === 'RATE_LIMIT_EXCEEDED' || res.status === 429) throw new PublishError('temporary', 'too many requests, Buffer asks to wait', Number(res.headers.get('retry-after')) || err?.extensions?.retryAfterSeconds || 900);
        if (!code || code === 'UNEXPECTED' || code === 'INTERNAL_SERVER_ERROR') throw new PublishError(once ? 'unknown' : 'temporary', brief(err?.message ?? 'empty answer'));
        throw new PublishError('invalid', brief(err!.message));
      } catch (e) {
        const x = e instanceof PublishError ? e : new PublishError(once ? 'unknown' : 'temporary', 'unreadable answer from Buffer');
        if (once || x.kind !== 'temporary' || i >= this.waits.length || (x.retryAfterSeconds ?? 0) > 60) throw x;
        await sleep(Math.max(this.waits[i], (x.retryAfterSeconds ?? 0) * 1000));
      }
    }
  }

  private async organization(): Promise<string> {
    if (this.org) return this.org;
    const want = process.env.BUFFER_ORGANIZATION_ID;
    const d = await this.gql<{account: {organizations: {id: string; channelCount: number}[]}}>('{ account { organizations { id channelCount } } }');
    const all = d.account.organizations;
    const pick = want ? all.find((x) => x.id === want) : [...all].sort((a, b) => b.channelCount - a.channelCount)[0];
    if (!pick) throw new PublishError('invalid', want ? 'BUFFER_ORGANIZATION_ID is not one of your organizations' : 'this Buffer account has no organization');
    return (this.org = pick.id);
  }

  async channels() {
    const organizationId = await this.organization();
    const d = await this.gql<{channels: {id: string; name: string; service: string; type: string; isDisconnected: boolean; isLocked: boolean; isQueuePaused: boolean}[]}>(
      'query($o: OrganizationId!) { channels(input: {organizationId: $o}) { id name service type isDisconnected isLocked isQueuePaused } }', {o: organizationId});
    const channels = d.channels.filter((c) => SERVICES[c.service]).map((c): Channel => ({
      id: c.id, name: c.name, platform: SERVICES[c.service], connected: !c.isDisconnected,
      problem: c.isDisconnected ? undefined
        : c.isLocked ? 'the channel is locked by the Buffer plan'
        : c.isQueuePaused ? 'its queue is paused in Buffer'
        : c.service === 'instagram' && c.type === 'profile' ? 'personal profiles only get reminders. Change it to a business or creator account in the Instagram app'
        : undefined,
    }));
    return {organizationId, channels};
  }

  async posts(channelIds: string[]): Promise<RemotePost[]> {
    if (!channelIds.length) return [];
    const out: RemotePost[] = [];
    let after: string | null = null;
    // results are only refreshed for up to 90 days; everything older stays in our own state file
    const start = new Date(Date.now() - 95 * 864e5).toISOString();
    do {
      const d: {posts: {edges: {node: RawPost}[] | null; pageInfo: {hasNextPage: boolean; endCursor: string | null}}} = await this.gql(
        `query($o: OrganizationId!, $c: [ChannelId!], $after: String, $start: DateTime) {
          posts(first: 50, after: $after, input: {organizationId: $o, sort: [{field: dueAt, direction: desc}], filter: {channelIds: $c, dueAt: {start: $start}}}) {
            edges { node { id channelId status text dueAt sentAt externalLink via notificationStatus error { message } metrics { type value } metricsUpdatedAt } }
            pageInfo { hasNextPage endCursor }
          }
        }`, {o: await this.organization(), c: channelIds, after, start});
      out.push(...(d.posts.edges ?? []).map((e) => toRemote(e.node)));
      after = d.posts.pageInfo.hasNextPage ? d.posts.pageInfo.endCursor : null;
    } while (after);
    return out;
  }

  /** Resumable upload (tus): sends the file in parts and continues after the last part Buffer has. */
  async upload(file: string): Promise<string> {
    const size = (await stat(file)).size;
    const b64 = (s: string) => Buffer.from(s).toString('base64');
    const organizationId = await this.organization();
    const call = async (url: string, init: RequestInit): Promise<{status: number; body: string; headers: Headers}> => {
      let r: Response;
      try {
        r = await this.http(url, {...init, headers: {...this.auth, 'Tus-Resumable': '1.0.0', ...init.headers}, signal: AbortSignal.timeout(300000)});
        const body = await r.text();
        if (!r.ok) throw httpError(r.status, body, r.headers);
        return {status: r.status, body, headers: r.headers};
      } catch (e) {
        throw e instanceof PublishError ? e : new PublishError('temporary', 'the upload was interrupted');
      }
    };
    const again = async <T>(f: (attempt: number) => Promise<T>): Promise<T> => {
      for (let i = 0; ; i++) {
        try { return await f(i); } catch (e) {
          const x = e as PublishError;
          if (x.kind !== 'temporary' || i >= this.waits.length || (x.retryAfterSeconds ?? 0) > 60) throw x;
          await sleep(Math.max(this.waits[i], (x.retryAfterSeconds ?? 0) * 1000));
        }
      }
    };
    const made = await again(() => call(UPLOADS, {method: 'POST', headers: {'Upload-Length': String(size), 'Upload-Metadata': `filename ${b64(basename(file))},organizationId ${b64(organizationId)}`}}));
    const place = made.headers.get('location');
    if (!place) throw new PublishError('temporary', 'Buffer gave no upload address');
    const url = new URL(place, UPLOADS);
    // the key goes to Buffer only, whatever address comes back
    if (url.protocol !== 'https:' || !url.hostname.endsWith('.buffer.com')) throw new PublishError('invalid', `unexpected upload address ${url.hostname}`);

    const fh = await open(file);
    try {
      let offset = 0;
      for (;;) {
        const r = await again(async (attempt) => {
          if (attempt) offset = Number((await call(url.href, {method: 'HEAD'})).headers.get('upload-offset') ?? offset);
          const part = Buffer.alloc(Math.min(PART, size - offset));
          await fh.read(part, 0, part.length, offset);
          return call(url.href, {method: 'PATCH', headers: {'Content-Type': 'application/offset+octet-stream', 'Upload-Offset': String(offset)}, body: part});
        });
        if (r.body.trim()) {
          const a = JSON.parse(r.body) as {id?: string; status?: string; video?: {width: number; height: number}};
          if (!a.id || a.status !== 'ready') throw new PublishError('temporary', `Buffer is not ready with the file (${a.status ?? 'no status'})`);
          if (a.video?.width && (a.video.width !== 1080 || a.video.height !== 1920)) throw new PublishError('invalid', `Buffer reads the video as ${a.video.width}×${a.video.height}`);
          return a.id;
        }
        const next = Number(r.headers.get('upload-offset'));
        if (!(next > offset) || next >= size) throw new PublishError('temporary', 'the upload ended without an answer');
        offset = next;
      }
    } finally {
      await fh.close();
    }
  }

  async create(p: NewPost): Promise<string> {
    const d = await this.gql<{createPost: {__typename: string; post?: {id: string; schedulingType: string}; message?: string}}>(
      `mutation($input: CreatePostInput!) {
        createPost(input: $input) { __typename ... on PostActionSuccess { post { id schedulingType } } ... on MutationError { message } }
      }`, {input: postInput(p)}, true);
    const r = d.createPost;
    if (r.post) return r.post.id;
    const text = brief(r.message ?? r.__typename);
    if (r.__typename === 'UnexpectedError' || r.__typename === 'RestProxyError') throw new PublishError('unknown', text);
    if (r.__typename === 'UnauthorizedError') throw new PublishError('auth', text);
    if (r.__typename === 'LimitReachedError') throw new PublishError('temporary', text, 6 * 3600);
    if (/^Asset .*(not found|failed|still processing)/i.test(text)) throw new PublishError('temporary', text);
    throw new PublishError('invalid', text);
  }

  async selfTest(p: NewPost): Promise<string> {
    const d = await this.gql<{createPost: {__typename: string; post?: {id: string; status: string; schedulingType: string; dueAt: string; assets: {type: string; mimeType: string}[]; metadata: Record<string, unknown>}; message?: string}}>(
      `mutation($input: CreatePostInput!) {
        createPost(input: $input) { __typename ... on PostActionSuccess { post { id status schedulingType dueAt assets { type mimeType } metadata {
          ... on InstagramPostMetadata { type isAiGenerated } ... on TiktokPostMetadata { isAiGenerated } ... on YoutubePostMetadata { title type isAiGenerated }
        } } } ... on MutationError { message } }
      }`, {input: {...postInput(p), saveToDraft: true}}, true);
    const post = d.createPost.post;
    if (!post) throw new PublishError('invalid', brief(d.createPost.message ?? d.createPost.__typename));
    await this.remove(post.id);
    if (post.status !== 'draft') throw new PublishError('invalid', `Buffer made a "${post.status}" post instead of a draft. It was deleted.`);
    return `${post.schedulingType}, ${post.assets.map((a) => a.mimeType).join()}, ${post.dueAt}, ${JSON.stringify(post.metadata)}`;
  }

  async remove(id: string): Promise<void> {
    const d = await this.gql<{deletePost: {__typename: string; message?: string}}>('mutation($id: PostId!) { deletePost(input: {id: $id}) { __typename ... on MutationError { message } } }', {id});
    if (d.deletePost.__typename !== 'DeletePostSuccess') throw new PublishError('invalid', brief(d.deletePost.message ?? 'not deleted'));
  }
}
export const createBuffer = (o: BufferOptions): Publisher => new Buffer_(o);

/** The exact createPost input. Always "automatic": Buffer publishes by itself, no reminder on the phone. */
export function postInput(p: NewPost) {
  const cover = p.channel.platform === 'youtube' ? {} : {metadata: {thumbnailOffset: p.coverMs}}; // YouTube picks its own frame for Shorts
  const metadata = {
    instagram: {instagram: {type: 'reel', shouldShareToFeed: true, isAiGenerated: p.aiLabel}},
    tiktok: {tiktok: {isAiGenerated: p.aiLabel}},
    youtube: {youtube: {title: p.title, categoryId: TRAVEL, type: 'short', privacy: 'public', madeForKids: false, isAiGenerated: p.aiLabel}},
  }[p.channel.platform];
  return {channelId: p.channel.id, text: p.text, schedulingType: 'automatic', mode: 'customScheduled', needsApproval: false, dueAt: p.dueAt, assets: [{video: {id: p.uploadId, ...cover}}], metadata};
}

interface RawPost {
  id: string; channelId: string; status: string; text: string; dueAt?: string; sentAt?: string; externalLink?: string; via?: string;
  notificationStatus?: string; error?: {message: string}; metrics?: {type: string; value: number}[]; metricsUpdatedAt?: string;
}
function toRemote(n: RawPost): RemotePost {
  const m = Object.fromEntries((n.metrics ?? []).map((x) => [x.type, x.value]));
  const metrics: Metrics | undefined = n.metrics?.length && n.metricsUpdatedAt ? {at: n.metricsUpdatedAt, views: m.views ?? m.impressions, likes: m.reactions ?? m.likes, comments: m.comments, shares: m.shares, all: m} : undefined;
  // a reminder that was only sent to a phone is not a published post
  const status = n.status === 'sent' ? (n.notificationStatus === 'notified' ? 'other' : 'published') : n.status === 'scheduled' || n.status === 'sending' ? 'scheduled' : n.status === 'error' ? 'failed' : 'other';
  return {
    id: n.id, channelId: n.channelId, status, text: n.text, metrics, viaBuffer: n.via !== 'network',
    dueAt: n.dueAt ?? undefined, sentAt: n.sentAt ?? undefined, link: n.externalLink?.split('?')[0], error: n.error?.message,
  };
}
