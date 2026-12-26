import {existsSync, readFileSync} from 'node:fs';
import {join} from 'node:path';
import {z} from 'zod';

const Time = z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/);
const PlatformCfg = z.object({enabled: z.boolean(), times: z.array(Time).min(1)});
const Config = z.object({
  timezone: z.string(),
  /** How many days ahead Buffer is filled */
  queueDays: z.number().int().min(1).max(10),
  minLeadMinutes: z.number().min(5),
  lowStockDays: z.number().int(),
  platforms: z.object({instagram: PlatformCfg, tiktok: PlatformCfg, youtube: PlatformCfg}),
  learning: z.object({minSamplesPerTime: z.number().int().min(1), metricAgeHours: z.number(), exploreEvery: z.number().int().min(2)}),
  producer: z.object({enabled: z.boolean(), writer: z.enum(['manual', 'claude']), targetStockDays: z.number().int()}),
  dashboardPort: z.number().int(),
});
export type Config = z.infer<typeof Config>;

export const loadConfig = (root = process.cwd()): Config => Config.parse(JSON.parse(readFileSync(join(root, 'social', 'automation.json'), 'utf8')));

const SECRETS = ['BUFFER_API_KEY', 'NOTIFY_WEBHOOK_URL', 'FISH_API_KEY', 'ORS_API_KEY'];

export function loadEnv(root = process.cwd()) {
  const f = join(root, '.env');
  if (existsSync(f)) process.loadEnvFile(f); // variables that are already set win
}

/** Removes every secret value from a text before it is logged, stored or shown. */
export function redact(s: string): string {
  let out = s;
  for (const k of SECRETS) {
    const v = process.env[k];
    if (v && v.length >= 6) out = out.replaceAll(v, `[${k}]`);
  }
  return out.replace(/Bearer\s+[\w.~+/=-]{8,}/gi, 'Bearer [hidden]');
}
