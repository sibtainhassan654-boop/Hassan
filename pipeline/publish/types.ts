import type {Platform} from '../social/types';

export type PostStatus =
  | 'planned' // has a day and time, nothing sent to Buffer
  | 'submitting' // the create call was started and its answer is not known yet
  | 'scheduled' // Buffer has it
  | 'published'
  | 'failed' // needs a person
  | 'cancelled';

export interface Metrics {
  at: string;
  views?: number;
  likes?: number;
  comments?: number;
  shares?: number;
  /** Everything the platform reported, by name */
  all: Record<string, number>;
}

export interface Post {
  /** `${episode}:${platform}`: one episode can exist only once per platform */
  key: string;
  episode: string;
  platform: Platform;
  /** German calendar day and time */
  date: string;
  time: string;
  dueAt: string;
  status: PostStatus;
  attempts: number;
  /** After a temporary failure: do not try again before this time */
  notBefore?: string;
  title?: string;
  text?: string;
  hashtags?: string[];
  videoHash?: string;
  uploadId?: string;
  uploadedAt?: string;
  bufferId?: string;
  error?: string;
  link?: string;
  publishedAt?: string;
  metrics?: Metrics;
  /** Posted by hand, found in the channel */
  external?: boolean;
}

export interface Channel {
  id: string;
  platform: Platform;
  name: string;
  connected: boolean;
  /** Why it cannot publish right now, or undefined */
  problem?: string;
}

export interface Event {
  at: string;
  level: 'info' | 'warn' | 'error';
  text: string;
  /** Same id = same problem; it is announced once a day only */
  id?: string;
}

export interface State {
  version: 1;
  approvals: {test?: string; daily?: string};
  organizationId?: string;
  channels: Partial<Record<Platform, Channel>>;
  posts: Post[];
  events: Event[];
  lastRun?: {at: string; ok: boolean; note: string};
}

export interface NewPost {
  channel: Channel;
  title: string;
  text: string;
  dueAt: string;
  uploadId: string;
  /** Second of the video that becomes the cover */
  coverMs: number;
  /** Switches on the AI label of the platform */
  aiLabel: boolean;
}

export interface RemotePost {
  id: string;
  channelId: string;
  status: 'scheduled' | 'published' | 'failed' | 'other';
  text: string;
  /** Went through Buffer. Buffer marks the posts of this program "buffer", and posts made in the apps "network" */
  viaBuffer?: boolean;
  dueAt?: string;
  sentAt?: string;
  link?: string;
  error?: string;
  metrics?: Metrics;
}

/** Everything the engine needs from Buffer. Tests and the dry run bring their own. */
export interface Publisher {
  channels(): Promise<{organizationId: string; channels: Channel[]}>;
  upload(file: string): Promise<string>;
  create(p: NewPost): Promise<string>;
  /** Private test: makes a draft (never published), reads it back and deletes it. Returns what Buffer stored. */
  selfTest?(p: NewPost): Promise<string>;
  /** Scheduled, sent and failed posts of these channels */
  posts(channelIds: string[]): Promise<RemotePost[]>;
  /** Takes a post that is not out yet back out of the Buffer queue */
  remove(id: string): Promise<void>;
}

export type ErrorKind =
  | 'temporary' // try again later, nothing was created
  | 'unknown' // the answer was lost: the post may exist
  | 'auth' // key or account needs a person
  | 'invalid'; // will fail again in the same way

export class PublishError extends Error {
  constructor(readonly kind: ErrorKind, message: string, readonly retryAfterSeconds?: number) {
    super(message);
  }
}
