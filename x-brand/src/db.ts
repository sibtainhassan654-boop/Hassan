import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {DatabaseSync} from 'node:sqlite';
import {DATA, redact} from './config.ts';
import {normal} from './text.ts';

export type PostStatus = 'review' | 'planned' | 'sending' | 'scheduled' | 'published' | 'failed' | 'rejected' | 'expired';
export interface Card {kind: 'stat' | 'list' | 'idea'; title: string; big?: string; body?: string; items?: string[]; ordered?: boolean | string; source?: string; alt: string}
export interface Source {url: string; claim: string}
/** What a writer (Claude or a person) hands in */
export interface Draft {
  topic: string; format: 'short' | 'insight' | 'question' | 'fact' | 'list' | 'image' | 'thread';
  texts: string[]; hook?: string; sources?: Source[]; card?: Card; personal?: boolean;
  /** last day the text is still true or relevant, YYYY-MM-DD */ validUntil?: string;
  /** publish on exactly this day */ day?: string; slot?: string;
  experiment?: string; variant?: string; verified?: 'confirmed' | 'opinion' | 'unverified'; note?: string;
}
export interface Post extends Draft {
  id: number; status: PostStatus; dueAt: string | null; bufferId: string | null; assetId: string | null; channelId: string | null; link: string | null;
  error: string | null; attempts: number; sentAt: string | null; metrics: Record<string, number> | null; metricsAt: string | null; problems: string[]; createdAt: string;
}
export interface Engagement {
  id: number; kind: 'outbound' | 'comment' | 'mention'; remoteId: string; author: string; authorName: string; text: string; url: string; publishedAt: string | null;
  source: string; reason: string; understanding: string; suggestion: string; status: 'found' | 'suggested' | 'approved' | 'sending' | 'sent' | 'rejected' | 'failed'; error: string | null; createdAt: string; channelId: string | null;
}

const SCHEMA = `
CREATE TABLE IF NOT EXISTS posts (
  id INTEGER PRIMARY KEY, topic TEXT NOT NULL, format TEXT NOT NULL, texts TEXT NOT NULL, hook TEXT, sources TEXT NOT NULL DEFAULT '[]', card TEXT, personal INTEGER NOT NULL DEFAULT 0,
  validUntil TEXT, day TEXT, slot TEXT, experiment TEXT, variant TEXT, verified TEXT, note TEXT,
  fingerprint TEXT NOT NULL UNIQUE, status TEXT NOT NULL, dueAt TEXT, bufferId TEXT UNIQUE, assetId TEXT, channelId TEXT, link TEXT, error TEXT, attempts INTEGER NOT NULL DEFAULT 0,
  sentAt TEXT, metrics TEXT, metricsAt TEXT, problems TEXT NOT NULL DEFAULT '[]', createdAt TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS posts_due ON posts(status, dueAt);
CREATE TABLE IF NOT EXISTS metric_history (postId INTEGER NOT NULL, at TEXT NOT NULL, metrics TEXT NOT NULL, PRIMARY KEY (postId, at));
CREATE TABLE IF NOT EXISTS engagements (
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL, remoteId TEXT NOT NULL UNIQUE, author TEXT NOT NULL, authorName TEXT NOT NULL DEFAULT '', text TEXT NOT NULL, url TEXT NOT NULL, publishedAt TEXT,
  source TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '', understanding TEXT NOT NULL DEFAULT '', suggestion TEXT NOT NULL DEFAULT '', status TEXT NOT NULL, error TEXT, createdAt TEXT NOT NULL, channelId TEXT);
CREATE TABLE IF NOT EXISTS followers (date TEXT PRIMARY KEY, count INTEGER NOT NULL, source TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS experiments (name TEXT PRIMARY KEY, question TEXT NOT NULL, variants TEXT NOT NULL, startedAt TEXT NOT NULL, endedAt TEXT, result TEXT);
CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, kind TEXT NOT NULL, createdAt TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS log (id INTEGER PRIMARY KEY, at TEXT NOT NULL, level TEXT NOT NULL, message TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
`;
const TABLES = ['posts', 'metric_history', 'engagements', 'followers', 'experiments', 'reports', 'log', 'state'];
type Row = Record<string, any>;
const POST_COLS = ['topic', 'format', 'texts', 'hook', 'sources', 'card', 'personal', 'validUntil', 'day', 'slot', 'experiment', 'variant', 'verified', 'note', 'status', 'dueAt', 'bufferId', 'assetId', 'channelId', 'link', 'error', 'attempts', 'sentAt', 'metrics', 'metricsAt', 'problems'];
const JSONS = new Set(['texts', 'sources', 'card', 'metrics', 'problems']);
const enc = (k: string, v: unknown) => (v === undefined || v === null ? null : JSONS.has(k) ? JSON.stringify(v) : typeof v === 'boolean' ? Number(v) : v) as any;

export class Db {
  readonly sql: DatabaseSync;
  readonly file: string;
  constructor(file = join(DATA, 'xbrand.db')) {
    this.file = file;
    if (file !== ':memory:') mkdirSync(dirname(file), {recursive: true});
    this.sql = new DatabaseSync(file);
    this.sql.exec('PRAGMA busy_timeout = 10000;' + (file === ':memory:' ? '' : 'PRAGMA journal_mode = WAL;'));
    this.sql.exec(SCHEMA);
  }
  close() { this.sql.close(); }
  tx<T>(f: () => T): T {
    this.sql.exec('BEGIN IMMEDIATE');
    try { const r = f(); this.sql.exec('COMMIT'); return r; } catch (e) { this.sql.exec('ROLLBACK'); throw e; }
  }

  // ---- posts
  private post(r: Row): Post {
    const o: Row = {...r, personal: !!r.personal};
    for (const k of JSONS) o[k] = r[k] ? JSON.parse(r[k]) : k === 'card' || k === 'metrics' ? null : [];
    return o as Post;
  }
  posts(where = '1', ...args: any[]): Post[] {
    return this.sql.prepare(`SELECT * FROM posts WHERE ${where} ORDER BY COALESCE(sentAt, dueAt, createdAt), id`).all(...args).map((r) => this.post(r as Row));
  }
  getPost(id: number): Post | undefined { return this.posts('id = ?', id)[0]; }
  addPost(d: Draft & {status: PostStatus; problems?: string[]}): number {
    const row: Row = {...d, sources: d.sources ?? [], problems: d.problems ?? [], personal: d.personal ?? false, attempts: 0};
    const cols = [...POST_COLS, 'fingerprint', 'createdAt'];
    return Number(this.sql.prepare(`INSERT INTO posts (${cols}) VALUES (${cols.map(() => '?')})`)
      .run(...POST_COLS.map((k) => enc(k, row[k])), fingerprint(d.texts), new Date().toISOString()).lastInsertRowid);
  }
  setPost(id: number, change: Partial<Post>) {
    const e = Object.entries(change).filter(([k]) => POST_COLS.includes(k));
    const extra = change.texts ? ', fingerprint = ?' : '';
    this.sql.prepare(`UPDATE posts SET ${e.map(([k]) => `${k} = ?`)}${extra} WHERE id = ?`).run(...e.map(([k, v]) => enc(k, v)), ...(change.texts ? [fingerprint(change.texts)] : []), id);
  }

  // ---- engagement
  engagements(where = '1', ...args: any[]): Engagement[] { return this.sql.prepare(`SELECT * FROM engagements WHERE ${where} ORDER BY id DESC`).all(...args) as unknown as Engagement[]; }
  /** false = we already know it */
  addEngagement(e: Pick<Engagement, 'kind' | 'remoteId' | 'author' | 'text' | 'url' | 'source'> & Partial<Engagement>): boolean {
    const row: Row = {authorName: '', reason: '', understanding: '', suggestion: '', status: 'found', createdAt: new Date().toISOString(), ...e};
    const cols = Object.keys(row).filter((k) => k !== 'id');
    return this.sql.prepare(`INSERT OR IGNORE INTO engagements (${cols}) VALUES (${cols.map(() => '?')})`).run(...cols.map((k) => row[k] ?? null)).changes > 0;
  }
  setEngagement(id: number, c: Partial<Engagement>) {
    const e = Object.entries(c);
    this.sql.prepare(`UPDATE engagements SET ${e.map(([k]) => `${k} = ?`)} WHERE id = ?`).run(...e.map(([, v]) => (v ?? null) as any), id);
  }

  // ---- small things
  get(key: string): string | null { return (this.sql.prepare('SELECT value FROM state WHERE key = ?').get(key) as Row | undefined)?.value ?? null; }
  set(key: string, value: string) { this.sql.prepare('INSERT INTO state VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value').run(key, value); }
  log(level: 'info' | 'warning' | 'error', message: string) {
    this.sql.prepare('INSERT INTO log (at, level, message) VALUES (?, ?, ?)').run(new Date().toISOString(), level, redact(message).slice(0, 1000));
  }

  /** Everything in one private file: for backups and for moving to another computer */
  export(file: string) {
    const out: Row = {xbrand: 1, at: new Date().toISOString()};
    for (const t of TABLES) out[t] = this.sql.prepare(`SELECT * FROM ${t}`).all();
    writeFileSync(file, JSON.stringify(out, null, 1));
  }
  import(file: string) {
    if (!existsSync(file)) throw new Error(`${file} does not exist`);
    const d = JSON.parse(readFileSync(file, 'utf8')) as Row;
    if (d.xbrand !== 1) throw new Error('this is not an x-brand export');
    if ((this.sql.prepare('SELECT count(*) n FROM posts').get() as Row).n) throw new Error('this computer already has posts in its database. Rename data/xbrand.db first if you really want to replace it.');
    this.tx(() => {
      for (const t of TABLES) {
        const known = new Set((this.sql.prepare(`PRAGMA table_info(${t})`).all() as Row[]).map((c) => c.name));
        for (const r of d[t] ?? []) {
          const cols = Object.keys(r).filter((k) => known.has(k));
          this.sql.prepare(`INSERT OR REPLACE INTO ${t} (${cols}) VALUES (${cols.map(() => '?')})`).run(...cols.map((k) => r[k]));
        }
      }
    });
  }
}
export const fingerprint = (texts: string[]) => normal(texts.join(' ')) || texts.join(' ');
