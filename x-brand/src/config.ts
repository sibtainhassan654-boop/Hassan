import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
export const DATA = process.env.XBRAND_DATA || join(ROOT, 'data');

export type Role = 'text' | 'graphic' | 'cinematic' | 'analysis';
export interface Settings {
  timezone: string; handle: string; queueDays: number;
  postsPerDay: {min: number; target: number; max: number};
  threadsPerWeek: number; slots: string[]; slotPool: string[]; threadSlot: string;
  jitterMinutes: number; minGapMinutes: number; resultsPerSlotBeforeTuning: number;
  topics: Record<string, {name: string; share: number}>;
  writer: {enabled: boolean; command: string; timeoutMinutes: number};
  aiLabel: boolean;
  /** how many posts of each kind a day should have */ dailyMix: Record<Role, number>;
  /** posts on these topics always wait for the owner */ approvalTopics: string[];
  /** budgets in euros. They count estimated costs; Google's own balance can differ. */
  images: {provider: string; model: string; perDay: number; dayBudget: number; monthBudget: number; totalBudget: number; inspect: boolean};
  video: {enabled: boolean};
  news: {enabled: boolean; maxAgeHours: number; perRun: number; draftsPerRun: number; draftsPerDay: number; countries: string[]};
  videos: {enabled: boolean; maxAgeDays: number; perRun: number; viralPerRun: number; viralMaxAgeHours: number};
  engagement: {discoverPerDay: number; suggestPerDay: number; perRun: number; likesPerDay: number; webSearch: boolean; webMaxAgeHours: number; sameAuthorDays: number; maxAgeHours: number; minFollowers: number; searches: string[]};
  dashboardPort: number;
}

const LOCAL = join(DATA, 'settings.local.json');
type Change = Record<string, unknown>;
const merge = (a: any, b: any): any => {
  if (!b || typeof b !== 'object' || Array.isArray(b)) return b ?? a;
  const out = {...a};
  for (const [k, v] of Object.entries(b)) out[k] = a?.[k] && typeof a[k] === 'object' && !Array.isArray(a[k]) ? merge(a[k], v) : v;
  return out;
};
/** settings.json, plus the owner's own changes from the dashboard (private, in data/) */
export function loadSettings(): Settings {
  const base = JSON.parse(readFileSync(join(ROOT, 'settings.json'), 'utf8'));
  return existsSync(LOCAL) ? merge(base, JSON.parse(readFileSync(LOCAL, 'utf8'))) : base;
}
/** Checks and saves changes made in the dashboard. Only these values can be changed there. */
export function changeSettings(s: Settings, c: {model?: string; perDay?: number; dayBudget?: number; monthBudget?: number; totalBudget?: number; target?: number; shares?: Record<string, number>}, models: string[]): Settings {
  const num = (v: unknown, name: string, min: number, max: number, whole = false) => {
    if (typeof v !== 'number' || !Number.isFinite(v) || v < min || v > max || (whole && !Number.isInteger(v))) throw new Error(`${name} must be ${whole ? 'a whole number ' : ''}between ${min} and ${max}.`);
    return v;
  };
  const images: Change = {}, change: Change = {};
  if (c.model !== undefined) { if (!models.includes(c.model)) throw new Error('This model has no known price, so it cannot be used.'); images.model = c.model; }
  if (c.perDay !== undefined) images.perDay = num(c.perDay, 'Images a day', 0, 10, true);
  if (c.dayBudget !== undefined) images.dayBudget = num(c.dayBudget, 'The daily budget', 0, 5);
  if (c.monthBudget !== undefined) images.monthBudget = num(c.monthBudget, 'The monthly budget', 0, 50);
  if (c.totalBudget !== undefined) images.totalBudget = num(c.totalBudget, 'The total budget', 0, 200);
  if (Object.keys(images).length) change.images = images;
  if (c.target !== undefined) change.postsPerDay = {target: num(c.target, 'Posts a day', 1, 8, true)};
  if (c.shares) {
    const e = Object.entries(c.shares);
    if (e.some(([k]) => !s.topics[k]) || e.length !== Object.keys(s.topics).length) throw new Error('Unknown topic.');
    e.forEach(([k, v]) => num(v, s.topics[k].name, 0, 100));
    const sum = e.reduce((a, [, v]) => a + v, 0);
    if (Math.abs(sum - 100) > 0.5) throw new Error(`The shares must add up to 100, now they are ${sum}.`);
    change.topics = Object.fromEntries(e.map(([k, v]) => [k, {share: v / 100}]));
  }
  mkdirSync(DATA, {recursive: true});
  writeFileSync(LOCAL, JSON.stringify(merge(existsSync(LOCAL) ? JSON.parse(readFileSync(LOCAL, 'utf8')) : {}, change), null, 2));
  return loadSettings();
}

/** Reads .env. Values that are already set in the environment win. */
export function loadEnv() {
  const file = join(ROOT, '.env');
  if (existsSync(file)) process.loadEnvFile(file);
  mkdirSync(DATA, {recursive: true});
}

const SECRETS = ['BUFFER_API_KEY', 'GEMINI_API_KEY', 'X_BEARER_TOKEN', 'NOTIFY_WEBHOOK_URL'];
/** Takes every key out of a text before it is logged, stored or shown */
export function redact(s: string): string {
  let out = s;
  for (const k of SECRETS) {
    const v = process.env[k]?.trim();
    if (v && v.length > 5) out = out.split(v).join('[hidden]');
  }
  return out.replace(/Bearer\s+[\w.~+/=-]+/gi, 'Bearer [hidden]');
}
