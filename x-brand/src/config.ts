import {existsSync, mkdirSync, readFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
export const DATA = process.env.XBRAND_DATA || join(ROOT, 'data');

export interface Settings {
  timezone: string; handle: string; queueDays: number;
  postsPerDay: {min: number; target: number; max: number};
  threadsPerWeek: number; slots: string[]; slotPool: string[]; threadSlot: string;
  jitterMinutes: number; minGapMinutes: number; resultsPerSlotBeforeTuning: number;
  topics: Record<string, {name: string; share: number}>;
  writer: {enabled: boolean; command: string; timeoutMinutes: number};
  aiLabel: boolean;
  engagement: {discoverPerDay: number; suggestPerDay: number; maxAgeHours: number; minFollowers: number; searches: string[]};
  dashboardPort: number;
}

export function loadSettings(): Settings {
  return JSON.parse(readFileSync(join(ROOT, 'settings.json'), 'utf8'));
}

/** Reads .env. Values that are already set in the environment win. */
export function loadEnv() {
  const file = join(ROOT, '.env');
  if (existsSync(file)) process.loadEnvFile(file);
  mkdirSync(DATA, {recursive: true});
}

const SECRETS = ['BUFFER_API_KEY', 'X_BEARER_TOKEN', 'NOTIFY_WEBHOOK_URL'];
/** Takes every key out of a text before it is logged, stored or shown */
export function redact(s: string): string {
  let out = s;
  for (const k of SECRETS) {
    const v = process.env[k]?.trim();
    if (v && v.length > 5) out = out.split(v).join('[hidden]');
  }
  return out.replace(/Bearer\s+[\w.~+/=-]+/gi, 'Bearer [hidden]');
}
