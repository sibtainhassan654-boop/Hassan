// Buffer API client for X only. Based on the client of the Stationwalk project (same key, same error handling), kept separate on purpose.
// Docs: https://developers.buffer.com/guides/posts-and-scheduling.html and /examples/create-threaded-post.html
// It refuses every channel that is not an X account, so it can never touch the Stationwalk channels.
import {readFile} from 'node:fs/promises';
import {basename} from 'node:path';
import {redact} from './config.ts';

const API = 'https://api.buffer.com';
const UPLOADS = 'https://uploads.buffer.com/uploads';

export type Kind = 'auth' | 'temporary' | 'invalid' | 'limit' | 'unknown';
export class BufferError extends Error {
  readonly kind: Kind; readonly waitSeconds: number;
  /** unknown = the answer got lost, the post may exist. Never repeat such a call blindly. */
  constructor(kind: Kind, message: string, waitSeconds = 0) { super(redact(message)); this.kind = kind; this.waitSeconds = waitSeconds; }
}
export interface XChannel {id: string; name: string; connected: boolean; problem?: string; premium: boolean}
export interface Account {organizationId: string; x: XChannel[]; others: string[]; channelLimit: number; channelCount: number; scheduledLimit: number; threadLimit: number}
export interface Remote {id: string; status: string; text: string; dueAt: string | null; sentAt: string | null; link: string | null; error: string | null; metrics: Record<string, number> | null; metricsAt: string | null}
export interface Media {part: number; type: 'image' | 'video'; id: string; alt: string; /** video: moment for the cover picture, in ms */ cover?: number}
export interface Outgoing {channelId: string; texts: string[]; dueAt: string; media?: Media[]; aiLabel: boolean; /** quote post: the X post that is shown below the text */ quoteId?: string}
export interface InboxItem {id: string; kind: 'comment' | 'mention'; text: string; author: string; authorName: string; url: string; publishedAt: string | null}
export interface BufferApi {
  account(): Promise<Account>;
  posts(channelId: string): Promise<Remote[]>;
  atLimit(channelId: string, at: string): Promise<boolean>;
  upload(file: string): Promise<string>;
  create(p: Outgoing): Promise<string>;
  remove(id: string): Promise<void>;
  inbox(channelId: string, kind: 'comment' | 'mention'): Promise<InboxItem[]>;
  reply(id: string, kind: 'comment' | 'mention', text: string): Promise<void>;
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const brief = (s: string) => s.replace(/\s+/g, ' ').slice(0, 300);
function httpError(status: number, body: string, wait: number): BufferError {
  if (status === 401) return new BufferError('auth', 'the Buffer key is wrong or was revoked. Make a new one at https://publish.buffer.com/settings/api');
  if (status === 403) return new BufferError('auth', /insufficient_scope/.test(body) ? 'the Buffer key lacks a permission. Make a new key with all permissions at https://publish.buffer.com/settings/api' : `Buffer refused access (${brief(body)})`);
  if (status === 429) return new BufferError('temporary', 'too many requests, Buffer asks to wait', wait || 900);
  if (status >= 500 || status === 408) return new BufferError('temporary', `Buffer has a problem (HTTP ${status})`);
  return new BufferError('invalid', `HTTP ${status}: ${brief(body)}`);
}

/** The exact createPost input. For threads, Buffer wants every post in `thread` and the first one again in `text`. */
export function postInput(p: Outgoing) {
  // X allows 1000 letters in a picture description.
  const assetsOf = (part: number) => (p.media ?? []).filter((m) => m.part === part).map((m) => (m.type === 'video' ? {video: {id: m.id, metadata: {thumbnailOffset: m.cover ?? 4000}}} : {image: {id: m.id, metadata: {altText: m.alt.slice(0, 1000)}}}));
  const assets = assetsOf(0);
  const twitter: Record<string, unknown> = {isAiGenerated: p.aiLabel};
  if (p.texts.length > 1) twitter.thread = p.texts.map((text, i) => ({text, assets: assetsOf(i)}));
  if (p.quoteId) twitter.retweet = {id: p.quoteId, comment: p.texts[0]};
  return {channelId: p.channelId, text: p.texts[0], schedulingType: 'automatic', mode: 'customScheduled', needsApproval: false, aiAssisted: true, dueAt: p.dueAt, assets, metadata: {twitter}};
}

export function createBuffer(o: {key: string; fetch?: typeof fetch; waits?: number[]}): BufferApi {
  const http = o.fetch ?? fetch;
  const waits = o.waits ?? [2000, 8000, 25000];
  const auth = {Authorization: `Bearer ${o.key}`};
  let known: Account | undefined;

  async function gql<T>(query: string, variables: Record<string, unknown>, once = false): Promise<T> {
    for (let i = 0; ; i++) {
      try {
        let res: Response, body: string;
        try {
          res = await http(API, {method: 'POST', headers: {...auth, 'Content-Type': 'application/json'}, body: JSON.stringify({query, variables}), signal: AbortSignal.timeout(60000)});
          body = await res.text();
        } catch { throw new BufferError(once ? 'unknown' : 'temporary', 'no answer from Buffer'); }
        const wait = Number(res.headers.get('retry-after')) || 0;
        if (!res.ok && !body.includes('"errors"')) {
          const e = httpError(res.status, body, wait);
          throw once && (res.status >= 500 || res.status === 408) ? new BufferError('unknown', e.message) : e;
        }
        let j: {data?: T; errors?: {message: string; extensions?: {code?: string; retryAfterSeconds?: number}}[]};
        try { j = JSON.parse(body); } catch { throw new BufferError(once ? 'unknown' : 'temporary', 'unreadable answer from Buffer'); }
        const err = j.errors?.[0];
        if (!err && j.data) return j.data;
        const code = err?.extensions?.code;
        if (code === 'UNAUTHORIZED' || code === 'FORBIDDEN' || res.status === 401) throw new BufferError('auth', brief(err?.message ?? 'not allowed'));
        if (code === 'RATE_LIMIT_EXCEEDED' || res.status === 429) throw new BufferError('temporary', 'too many requests, Buffer asks to wait', wait || err?.extensions?.retryAfterSeconds || 900);
        if (!code || code === 'UNEXPECTED' || code === 'INTERNAL_SERVER_ERROR') throw new BufferError(once ? 'unknown' : 'temporary', brief(err?.message ?? 'empty answer'));
        throw new BufferError('invalid', brief(err!.message));
      } catch (e) {
        const x = e as BufferError;
        if (once || x.kind !== 'temporary' || i >= waits.length || x.waitSeconds > 60) throw x;
        await sleep(Math.max(waits[i], x.waitSeconds * 1000));
      }
    }
  }

  async function account(): Promise<Account> {
    const d = await gql<{account: {organizations: {id: string; channelCount: number; limits: {channels: number; scheduledPosts: number; scheduledThreadsPerChannel: number}}[]}}>(
      '{ account { organizations { id channelCount limits { channels scheduledPosts scheduledThreadsPerChannel } } } }', {});
    const want = process.env.BUFFER_ORGANIZATION_ID?.trim();
    const orgs = d.account.organizations;
    const org = want ? orgs.find((x) => x.id === want) : [...orgs].sort((a, b) => b.channelCount - a.channelCount)[0];
    if (!org) throw new BufferError('invalid', want ? 'BUFFER_ORGANIZATION_ID is not one of your organizations' : 'this Buffer account has no organization');
    const c = await gql<{channels: {id: string; name: string; service: string; isDisconnected: boolean; isLocked: boolean; isQueuePaused: boolean; metadata: {subscriptionType?: string} | null}[]}>(
      'query($o: OrganizationId!) { channels(input: {organizationId: $o}) { id name service isDisconnected isLocked isQueuePaused metadata { ... on TwitterMetadata { subscriptionType } } } }', {o: org.id});
    known = {
      organizationId: org.id, channelLimit: org.limits.channels, channelCount: org.channelCount, scheduledLimit: org.limits.scheduledPosts, threadLimit: org.limits.scheduledThreadsPerChannel,
      others: c.channels.filter((x) => x.service !== 'twitter').map((x) => `${x.service}: ${x.name}`),
      x: c.channels.filter((x) => x.service === 'twitter').map((x) => ({
        id: x.id, name: x.name, connected: !x.isDisconnected, premium: /basic|premium/i.test(x.metadata?.subscriptionType ?? ''),
        problem: x.isDisconnected ? 'the connection has expired. Reconnect X at https://publish.buffer.com' : x.isLocked ? 'the channel is locked by the Buffer plan' : x.isQueuePaused ? 'the queue is paused in Buffer' : undefined,
      })),
    };
    return known;
  }
  /** The guard: every call for a channel passes here */
  async function onlyX(channelId: string): Promise<string> {
    const a = known ?? await account();
    if (!a.x.some((c) => c.id === channelId)) throw new BufferError('invalid', 'this is not a connected X channel, so nothing was done');
    return a.organizationId;
  }

  return {
    account,
    async posts(channelId) {
      const o = await onlyX(channelId);
      const out: Remote[] = [];
      let after: string | null = null;
      const start = new Date(Date.now() - 30 * 864e5).toISOString(); // Buffer refreshes X results for 20 days
      do {
        const d: any = await gql(`query($o: OrganizationId!, $c: [ChannelId!], $after: String, $start: DateTime) {
          posts(first: 100, after: $after, input: {organizationId: $o, sort: [{field: dueAt, direction: desc}], filter: {channelIds: $c, dueAt: {start: $start}}}) {
            edges { node { id status text dueAt sentAt externalLink error { message } metrics { type value } metricsUpdatedAt } }
            pageInfo { hasNextPage endCursor }
          } }`, {o, c: [channelId], after, start});
        for (const {node: n} of d.posts.edges ?? []) out.push({
          id: n.id, status: n.status, text: n.text, dueAt: n.dueAt ?? null, sentAt: n.sentAt ?? null, link: n.externalLink ?? null, error: n.error?.message ?? null,
          metrics: n.metrics?.length ? Object.fromEntries(n.metrics.map((m: any) => [m.type, m.value])) : null, metricsAt: n.metricsUpdatedAt ?? null,
        });
        after = d.posts.pageInfo.hasNextPage ? d.posts.pageInfo.endCursor : null;
      } while (after);
      return out;
    },
    async atLimit(channelId, at) {
      await onlyX(channelId);
      const d = await gql<{dailyPostingLimits: {isAtLimit: boolean}[]}>('query($c: [ChannelId!]!, $d: DateTime) { dailyPostingLimits(input: {channelIds: $c, date: $d}) { isAtLimit } }', {c: [channelId], d: at});
      return d.dailyPostingLimits.some((x) => x.isAtLimit);
    },
    async upload(file) {
      const org = (known ?? await account()).organizationId;
      const bytes = await readFile(file);
      const b64 = (s: string) => Buffer.from(s).toString('base64');
      for (let i = 0; ; i++) {
        try {
          let r: Response, body: string;
          try {
            r = await http(UPLOADS, {method: 'POST', body: new Uint8Array(bytes), signal: AbortSignal.timeout(300000), headers: {...auth, 'Tus-Resumable': '1.0.0', 'Content-Type': 'application/offset+octet-stream', 'Upload-Length': String(bytes.length), 'Upload-Metadata': `filename ${b64(basename(file))},organizationId ${b64(org)}`}});
            body = await r.text();
          } catch { throw new BufferError('temporary', 'the upload was interrupted'); }
          if (!r.ok) throw httpError(r.status, body, Number(r.headers.get('retry-after')) || 0);
          const a = JSON.parse(body) as {id?: string; status?: string};
          if (!a.id || a.status !== 'ready') throw new BufferError('temporary', 'Buffer is not ready with the file');
          return a.id;
        } catch (e) {
          const x = e instanceof BufferError ? e : new BufferError('temporary', 'unreadable answer to the upload');
          if (x.kind !== 'temporary' || i >= waits.length || x.waitSeconds > 60) throw x;
          await sleep(waits[i]);
        }
      }
    },
    async create(p) {
      await onlyX(p.channelId);
      const d = await gql<{createPost: {__typename: string; post?: {id: string}; message?: string}}>(
        'mutation($input: CreatePostInput!) { createPost(input: $input) { __typename ... on PostActionSuccess { post { id } } ... on MutationError { message } } }', {input: postInput(p)}, true);
      const r = d.createPost;
      if (r.post) return r.post.id;
      const kinds: Record<string, Kind> = {UnexpectedError: 'unknown', RestProxyError: 'unknown', UnauthorizedError: 'auth', LimitReachedError: 'limit'};
      throw new BufferError(kinds[r.__typename] ?? 'invalid', brief(r.message ?? r.__typename));
    },
    async remove(id) {
      const d = await gql<{deletePost: {__typename: string; message?: string}}>('mutation($id: PostId!) { deletePost(input: {id: $id}) { __typename ... on MutationError { message } } }', {id});
      if (d.deletePost.__typename !== 'DeletePostSuccess') throw new BufferError('invalid', brief(d.deletePost.message ?? 'not deleted'));
    },
    async inbox(channelId, kind) {
      const o = await onlyX(channelId);
      const d: any = await gql(`query($i: EngagementInboxByChannelIdsInput!) { engagementInboxByChannelIds(first: 50, input: $i) { edges { node {
        id text publicUrl publishedAt isOwnEngagement author { name username } } } } }`, {i: {organizationId: o, channelIds: [channelId], engagementType: kind, filters: {status: 'unreplied'}}});
      return d.engagementInboxByChannelIds.edges.map((e: any) => e.node).filter((n: any) => !n.isOwnEngagement && n.text)
        .map((n: any) => ({id: n.id, kind, text: n.text, author: n.author.username, authorName: n.author.name ?? '', url: n.publicUrl, publishedAt: n.publishedAt}));
    },
    async reply(id, kind, text) {
      const d = await gql<{replyToEngagement: {__typename: string; message?: string}}>(
        'mutation($i: ReplyToEngagementInput!) { replyToEngagement(input: $i) { __typename ... on MutationError { message } } }', {i: {engagementId: id, engagementType: kind, text}}, true);
      const r = d.replyToEngagement;
      if (r.__typename === 'ReplyToEngagementSuccess') return;
      throw new BufferError(r.__typename === 'LimitReachedError' ? 'limit' : 'invalid', brief(r.message ?? r.__typename));
    },
  };
}
export function bufferFromEnv(): BufferApi {
  const key = process.env.BUFFER_API_KEY?.trim();
  if (!key) throw new BufferError('auth', 'BUFFER_API_KEY is empty. Copy .env.example to .env and put the key there.');
  return createBuffer({key});
}
