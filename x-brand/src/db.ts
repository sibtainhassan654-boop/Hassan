import {existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {DatabaseSync} from 'node:sqlite';
import {DATA, redact} from './config.ts';
import {normal} from './text.ts';

export type PostStatus = 'review' | 'planned' | 'sending' | 'scheduled' | 'published' | 'failed' | 'rejected' | 'expired';
export interface Card {kind: 'stat' | 'list' | 'idea'; title: string; big?: string; body?: string; items?: string[]; ordered?: boolean | string; source?: string; alt: string}
export interface Source {url: string; claim: string}
export type Aspect = '16:9' | '4:5' | '1:1';
/** One picture or video of a post. "file" appears when it has been made. */
export interface Visual {
  kind: 'graphic' | 'ai' | 'photo' | 'video';
  /** which part of a thread it belongs to, 0 = the first */ part?: number;
  template?: string; aspect: Aspect; data?: Record<string, any>;
  /** ai */ prompt?: string; style?: string;
  /** photo: file name on Wikimedia Commons */ commons?: string;
  alt: string;
  /** free graphic that is used when an AI image is not possible */ fallback?: {template: string; data: Record<string, any>; alt: string};
  file?: string; assetId?: string; provider?: string; model?: string; costUsd?: number; credit?: string; error?: string; usedFallback?: boolean;
}
export interface Option {stance: string; text: string}
/** What a writer (Claude or a person) hands in */
export interface Draft {
  topic: string; format: 'short' | 'insight' | 'question' | 'fact' | 'list' | 'image' | 'thread';
  texts: string[]; hook?: string; sources?: Source[]; card?: Card; visuals?: Visual[]; personal?: boolean;
  /** the owner has explicitly allowed this post (needed for politics) */ ownerOk?: boolean;
  /** from the news desk: always needs the owner */ newsId?: number;
  /** commentary on a video */ videoId?: number;
  /** versions the owner can choose from */ options?: Option[];
  /** what is fact, what is opinion */ about?: {angle: string; facts: string; speculation: string; authentic: string; /** frames, described by a careful viewer */ seen?: string};
  /** X post that this post quotes */ quoteId?: string;
  /** last fact check */ checkedAt?: string;
  /** last day the text is still true or relevant, YYYY-MM-DD */ validUntil?: string;
  /** publish on exactly this day */ day?: string; slot?: string;
  experiment?: string; variant?: string; verified?: 'confirmed' | 'opinion' | 'unverified'; note?: string;
}
export interface Post extends Draft {
  visuals: Visual[]; ownerOk: boolean;
  id: number; status: PostStatus; dueAt: string | null; bufferId: string | null; assetId: string | null; channelId: string | null; link: string | null;
  error: string | null; attempts: number; sentAt: string | null; metrics: Record<string, number> | null; metricsAt: string | null; problems: string[]; createdAt: string;
}
export interface Engagement {
  id: number; kind: 'outbound' | 'comment' | 'mention'; remoteId: string; author: string; authorName: string; text: string; url: string; publishedAt: string | null;
  source: string; reason: string; understanding: string; suggestion: string; action: 'reply' | 'like'; /** the first draft, before the owner changed it */ draft: string;
  status: 'found' | 'suggested' | 'approved' | 'sending' | 'sent' | 'rejected' | 'failed'; error: string | null; createdAt: string; channelId: string | null;
}

const SCHEMA = `
CREATE TABLE IF NOT EXISTS posts (
  id INTEGER PRIMARY KEY, topic TEXT NOT NULL, format TEXT NOT NULL, texts TEXT NOT NULL, hook TEXT, sources TEXT NOT NULL DEFAULT '[]', card TEXT, personal INTEGER NOT NULL DEFAULT 0, visuals TEXT NOT NULL DEFAULT '[]', ownerOk INTEGER NOT NULL DEFAULT 0,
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
CREATE TABLE IF NOT EXISTS spend (id INTEGER PRIMARY KEY, at TEXT NOT NULL, day TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL, postId INTEGER, purpose TEXT NOT NULL,
  status TEXT NOT NULL, estUsd REAL NOT NULL, tokensIn INTEGER, tokensOut INTEGER, error TEXT);
CREATE TABLE IF NOT EXISTS media (id INTEGER PRIMARY KEY, at TEXT NOT NULL, file TEXT NOT NULL, kind TEXT NOT NULL, topic TEXT NOT NULL, aspect TEXT NOT NULL, template TEXT, prompt TEXT, style TEXT, provider TEXT, model TEXT, estUsd REAL, alt TEXT NOT NULL, credit TEXT, postId INTEGER, note TEXT);
CREATE TABLE IF NOT EXISTS news (id INTEGER PRIMARY KEY, title TEXT NOT NULL, summary TEXT NOT NULL, country TEXT NOT NULL, category TEXT NOT NULL, claim TEXT NOT NULL, importance INTEGER NOT NULL, commentary TEXT NOT NULL, format TEXT NOT NULL,
  sources TEXT NOT NULL, media TEXT NOT NULL, publishedAt TEXT NOT NULL, foundAt TEXT NOT NULL, status TEXT NOT NULL, postId INTEGER, note TEXT);
CREATE TABLE IF NOT EXISTS videos (id INTEGER PRIMARY KEY, platform TEXT NOT NULL, remoteId TEXT NOT NULL, url TEXT NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL, owner TEXT NOT NULL, publishedAt TEXT, category TEXT NOT NULL, country TEXT NOT NULL,
  rights TEXT NOT NULL, licence TEXT NOT NULL, rightsNote TEXT NOT NULL, download TEXT, captions TEXT, credit TEXT NOT NULL, verified TEXT NOT NULL, why TEXT NOT NULL, seconds INTEGER, status TEXT NOT NULL, postId INTEGER, note TEXT, foundAt TEXT NOT NULL, UNIQUE (platform, remoteId));
CREATE TABLE IF NOT EXISTS news_seen (url TEXT PRIMARY KEY, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
`;
const TABLES = ['posts', 'metric_history', 'engagements', 'followers', 'experiments', 'reports', 'log', 'state', 'spend', 'media', 'news', 'news_seen', 'videos'];
type Row = Record<string, any>;
const POST_COLS = ['topic', 'format', 'texts', 'hook', 'sources', 'card', 'visuals', 'personal', 'ownerOk', 'newsId', 'videoId', 'options', 'about', 'quoteId', 'checkedAt', 'validUntil', 'day', 'slot', 'experiment', 'variant', 'verified', 'note', 'status', 'dueAt', 'bufferId', 'assetId', 'channelId', 'link', 'error', 'attempts', 'sentAt', 'metrics', 'metricsAt', 'problems'];
const JSONS = new Set(['texts', 'sources', 'card', 'visuals', 'metrics', 'problems', 'options', 'about']);
const enc = (k: string, v: unknown) => (v === undefined || v === null ? null : JSONS.has(k) ? JSON.stringify(v) : typeof v === 'boolean' ? Number(v) : v) as any;

export class Db {
  readonly sql: DatabaseSync;
  readonly file: string;
  constructor(file = join(DATA, 'xbrand.db')) {
    this.file = file;
    if (file !== ':memory:') mkdirSync(dirname(file), {recursive: true});
    this.sql = new DatabaseSync(file);
    this.sql.exec('PRAGMA busy_timeout = 10000;' + (file === ':memory:' ? '' : 'PRAGMA journal_mode = WAL;'));
    this.migrate();
  }
  /** Brings an older database up to date. A copy of the old one is kept in data/backups. */
  private migrate() {
    const has = (table: string) => !!this.sql.prepare("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?").get(table);
    const old = has('posts') && !(this.sql.prepare('PRAGMA table_info(posts)').all() as Row[]).some((c) => c.name === 'visuals');
    if (old) {
      if (this.file !== ':memory:') this.backup('before-visuals');
      this.sql.exec("BEGIN; ALTER TABLE posts ADD COLUMN visuals TEXT NOT NULL DEFAULT '[]'; ALTER TABLE posts ADD COLUMN ownerOk INTEGER NOT NULL DEFAULT 0; COMMIT;");
    }
    this.sql.exec(SCHEMA);
    const cols = (this.sql.prepare('PRAGMA table_info(posts)').all() as Row[]).map((c) => c.name);
    for (const [name, type] of [['newsId', 'INTEGER'], ['quoteId', 'TEXT'], ['checkedAt', 'TEXT'], ['videoId', 'INTEGER'], ['options', 'TEXT'], ['about', 'TEXT']]) if (!cols.includes(name)) this.sql.exec(`ALTER TABLE posts ADD COLUMN ${name} ${type}`);
    const eng = (this.sql.prepare('PRAGMA table_info(engagements)').all() as Row[]).map((c) => c.name);
    if (!eng.includes('action')) this.sql.exec("ALTER TABLE engagements ADD COLUMN action TEXT NOT NULL DEFAULT 'reply'");
    if (!eng.includes('draft')) this.sql.exec("ALTER TABLE engagements ADD COLUMN draft TEXT NOT NULL DEFAULT ''");
    if (old) this.modernize();
  }
  /** Old cards become visuals, old topics get their new names. Also needed after importing an older export. */
  private modernize() {
    for (const p of this.posts("card IS NOT NULL AND visuals = '[]'")) this.setPost(p.id, {visuals: [cardVisual(p.card!)], card: undefined});
    for (const [a, b] of Object.entries(OLD_TOPICS)) this.sql.prepare('UPDATE posts SET topic = ? WHERE topic = ?').run(b, a);
  }
  backup(name: string): string {
    const dir = join(dirname(this.file), 'backups');
    mkdirSync(dir, {recursive: true});
    const file = join(dir, `${new Date().toISOString().replace(/[:.]/g, '-')}-${name}.db`);
    this.sql.prepare('VACUUM INTO ?').run(file);
    return file;
  }
  close() { this.sql.close(); }
  tx<T>(f: () => T): T {
    this.sql.exec('BEGIN IMMEDIATE');
    try { const r = f(); this.sql.exec('COMMIT'); return r; } catch (e) { this.sql.exec('ROLLBACK'); throw e; }
  }

  // ---- posts
  private post(r: Row): Post {
    const o: Row = {...r, personal: !!r.personal, ownerOk: !!r.ownerOk};
    for (const k of JSONS) o[k] = r[k] ? JSON.parse(r[k]) : k === 'card' || k === 'metrics' || k === 'about' ? null : [];
    return o as Post;
  }
  posts(where = '1', ...args: any[]): Post[] {
    return this.sql.prepare(`SELECT * FROM posts WHERE ${where} ORDER BY COALESCE(sentAt, dueAt, createdAt), id`).all(...args).map((r) => this.post(r as Row));
  }
  getPost(id: number): Post | undefined { return this.posts('id = ?', id)[0]; }
  addPost(d: Draft & {status: PostStatus; problems?: string[]}): number {
    const row: Row = {...d, sources: d.sources ?? [], visuals: d.visuals ?? [], ownerOk: d.ownerOk ?? false, problems: d.problems ?? [], personal: d.personal ?? false, attempts: 0};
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
    // AI pictures cost money and edited clips take long, so they travel along. Everything else is drawn again for free.
    const dir = join(dirname(this.file), 'media');
    const clips = new Set(this.posts("status IN ('review','planned')").flatMap((p) => p.visuals.map((v) => v.file)));
    out.pictures = Object.fromEntries((existsSync(dir) ? readdirSync(dir) : []).filter((f) => AI_FILE.test(f) && (f.startsWith('ai-') || clips.has(f))).map((f) => [f, readFileSync(join(dir, f)).toString('base64')]));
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
    this.modernize();
    const dir = join(dirname(this.file), 'media');
    for (const [f, b] of Object.entries((d.pictures ?? {}) as Record<string, string>)) {
      if (!AI_FILE.test(f)) continue;
      mkdirSync(dir, {recursive: true});
      writeFileSync(join(dir, f), Buffer.from(b, 'base64'));
    }
  }
}
const AI_FILE = /^(ai-\d+\.(png|jpg|webp)|clip-[a-z0-9-]+\.mp4)$/;
const OLD_TOPICS = {tools: 'ai', travel: 'germany', ideas: 'facts', work: 'growth'};
export const cardVisual = (c: Card): Visual => { const {kind, alt, ...data} = c; return {kind: 'graphic', template: kind, aspect: '16:9', data, alt}; };
export const fingerprint = (texts: string[]) => normal(texts.join(' ')) || texts.join(' ');
