import {mkdtempSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
process.env.XBRAND_DATA = mkdtempSync(join(tmpdir(), 'xbrand-'));
const {loadSettings} = await import('../src/config.ts');
/** A full plan with fixed numbers. The tests check the engine, not the plan the owner uses at the moment. */
const WEEK = {"postsPerDay": {"min": 6, "target": 7, "max": 8}, "threadsPerWeek": 3, "slots": ["07:40", "09:50", "12:15", "14:30", "16:45", "18:50", "21:10"], "slotPool": ["07:40", "08:40", "09:50", "11:00", "12:15", "13:20", "14:30", "15:40", "16:45", "17:50", "18:50", "20:00", "21:10", "22:10"], "threadSlot": "18:50", "topics": {"ai": {"name": "AI and technology", "share": 0.18}, "film": {"name": "Film and cinematography", "share": 0.22}, "politics": {"name": "Politics and geopolitics", "share": 0.18}, "sport": {"name": "Sport", "share": 0.14}, "news": {"name": "Society and culture", "share": 0.1}, "germany": {"name": "Germany, student life, travel", "share": 0.08}, "growth": {"name": "Growth and productivity", "share": 0.05}, "facts": {"name": "Interesting facts", "share": 0.05}}, "dailyMix": {"text": 3, "graphic": 1, "cinematic": 1, "analysis": 2}};
const {Db} = await import('../src/db.ts');
import type {BufferApi, Remote, Outgoing} from '../src/buffer.ts';
import type {Draft} from '../src/db.ts';
import type {Ctx} from '../src/engine.ts';

export const NOW = new Date(Date.now() + 864e5); NOW.setUTCHours(3, 0, 0, 0); // early morning tomorrow, so all slots of that day are free
export function fake(o: {posts?: number; threads?: number; connected?: boolean; none?: boolean} = {}) {
  const remote: (Remote & {thread?: boolean})[] = [];
  const log: string[] = [], replies: string[] = [];
  let id = 0;
  const f = {remote, log, replies, onCreate: null as null | ((p: Outgoing) => void)};
  const api: BufferApi = {
    account: async () => ({organizationId: 'org', channelLimit: 3, channelCount: 3, scheduledLimit: o.posts ?? 10, threadLimit: o.threads ?? 1, others: ['instagram: station.walk'], x: o.none ? [] : [{id: 'x1', name: 'me', connected: o.connected ?? true, premium: false, problem: o.connected === false ? 'the connection has expired' : undefined}]}),
    posts: async () => structuredClone(remote),
    atLimit: async () => false,
    upload: async (file) => { log.push(`upload ${file.split(/[\\/]/).at(-1)}`); return 'asset1'; },
    create: async (p) => { f.onCreate?.(p); const r = {id: `b${++id}`, status: 'scheduled', text: p.texts[0], dueAt: p.dueAt, sentAt: null, link: null, error: null, metrics: null, metricsAt: null}; remote.push(r); log.push(`create ${p.texts[0]}`); return r.id; },
    remove: async (x) => { const i = remote.findIndex((r) => r.id === x); if (i < 0) throw new Error('gone'); remote.splice(i, 1); log.push(`remove ${x}`); },
    inbox: async (_, kind) => (kind === 'comment' ? [{id: 'c1', kind, text: 'Which regional line would you start with in Bavaria?', author: 'anna', authorName: 'Anna', url: 'https://x.com/anna/status/1', publishedAt: null}] : []),
    reply: async (x, _, t) => { replies.push(`${x}: ${t}`); },
  };
  return {f, api};
}
export function ctx(api: BufferApi) {
  const notes: string[] = [], lines: string[] = [];
  const c: Ctx = {db: new Db(':memory:'), s: {...loadSettings(), ...structuredClone(WEEK), engagement: {...loadSettings().engagement, suggestPerDay: 24, likesPerDay: 8, perRun: 14}}, buffer: api, notify: async (t, b) => { notes.push(`${t}: ${b}`); }, say: (l) => lines.push(l), now: () => NOW};
  return {c, notes, lines};
}
const NOUN = 'river bridge lamp garden violin market ticket mountain bakery signal window harbour candle forest printer kettle ladder compass orchard tunnel blanket lantern station pencil meadow engine carpet library anchor saddle pillow whistle bucket mirror feather basket hammer button cabin statue drawer helmet'.split(' ');
const VERB = 'follows carries hides repairs measures paints counts opens borrows forgets'.split(' ');
export const text = (i: number) => `The ${NOUN[i % 42]} ${VERB[i % 10]} every ${NOUN[(i * 11 + 5) % 42]} near ${NOUN[(i * 17 + 9) % 42]} number ${NOUN[(i * 23 + 1) % 42]}.`;
export const drafts = (n: number, x: Partial<Draft> = {}): Draft[] => Array.from({length: n}, (_, i) => ({topic: ['ai', 'film', 'germany', 'growth', 'facts'][i % 5], format: (['short', 'insight', 'question', 'fact'] as const)[i % 4], texts: [text(i)], verified: 'opinion', ...x}));
