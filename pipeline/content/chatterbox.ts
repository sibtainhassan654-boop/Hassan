// Runs Chatterbox: detects the hardware, picks model/workers, and caches finished lines.
import {execFileSync, spawn, spawnSync} from 'node:child_process';
import {createHash, randomUUID} from 'node:crypto';
import {copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {availableParallelism, freemem, totalmem} from 'node:os';
import {join} from 'node:path';
import {activeDelivery, type Delivery} from './voices';

const SCRIPT = join(process.cwd(), 'pipeline', 'content', 'chatterbox_tts.py');
const python = () => process.env.CHATTERBOX_PYTHON ?? join(process.cwd(), '.cache', 'venv-cb', 'bin', 'python');

export interface Hardware {
  cuda: boolean;
  mps: boolean;
  gpu: string | null;
  vramGb: number;
  cores: number;
  freeGb: number;
}
export interface Plan {
  device: 'cuda' | 'mps' | 'cpu';
  workers: number;
  threads: number;
}

export function detectHardware(): Hardware {
  const r = existsSync(python()) ? spawnSync(python(), [SCRIPT, 'probe'], {encoding: 'utf8'}) : null;
  if (!r || r.status !== 0) throw new Error(`Chatterbox is not installed. Run: npm run voice -- setup${r?.stderr ? `\n${r.stderr.slice(-600)}` : ''}`);
  // os.freemem() ignores reclaimable cache on some systems; MemAvailable is the real figure on Linux.
  const m = existsSync('/proc/meminfo') ? /MemAvailable:\s+(\d+)/.exec(readFileSync('/proc/meminfo', 'utf8')) : null;
  const free = m ? Number(m[1]) * 1024 : Math.max(freemem(), totalmem() * 0.5);
  return {...JSON.parse(r.stdout.trim().split('\n').at(-1)!), cores: availableParallelism(), freeGb: free / 1e9};
}

const WORKER_GB = 5;
/** One worker on a GPU; on a CPU, several small workers beat one big one. */
export function planFor(h: Hardware): Plan {
  if (h.cuda && h.vramGb >= 4) return {device: 'cuda', workers: 1, threads: 1};
  if (h.mps) return {device: 'mps', workers: 1, threads: 1};
  const workers = Math.max(1, Math.min(4, Math.floor(h.cores / 2), Math.floor((h.freeGb - 2) / WORKER_GB)));
  return {device: 'cpu', workers, threads: Math.max(1, Math.floor(h.cores / workers))};
}

export const describePlan = (h: Hardware, p: Plan) =>
  `${p.device === 'cuda' ? `${h.gpu} (${h.vramGb} GB)` : p.device === 'mps' ? 'Apple GPU' : `${h.cores} CPU cores, ${h.freeGb.toFixed(0)} GB free, no GPU`} → ${p.workers} worker(s) × ${p.threads} thread(s)`;

export interface Job {
  text: string;
  file: string;
}

/**
 * The model depends on the voice, never on the machine, so a narrator sounds the same everywhere.
 * Built-in voice: the standard model. Cloned voices: the faster Turbo model.
 */
const modelFor = (ref: string | null) => (ref ? 'turbo' : 'standard');

/** Slow-down that brings a line to `pace` characters per second; never faster, never below 0.72 (artefacts). */
export const tempoFor = (text: string, seconds: number, pace: number) => Math.round(Math.min(1, Math.max(0.72, (pace * seconds) / text.length)) * 1000) / 1000;

const spokenSeconds = (file: string) => {
  const cut = 'silenceremove=start_periods=1:start_threshold=-45dB';
  const raw = execFileSync('ffmpeg', ['-loglevel', 'error', '-i', file, '-af', `${cut},areverse,${cut}`, '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], {maxBuffer: 1 << 26});
  return raw.length / 2 / 8000;
};

// Rubber Band sounds cleaner than atempo when speech is slowed down; not every FFmpeg build has it.
const hasRubberband = /rubberband/.test(spawnSync('ffmpeg', ['-hide_banner', '-filters'], {encoding: 'utf8'}).stdout ?? '');
const STRETCH = (t: number) => (hasRubberband ? `rubberband=tempo=${t}:formant=preserved` : `atempo=${t}`);

/** Render lines. `ref` is the reference WAV, or null for the model's built-in voice. */
export async function chatterboxSpeak(jobs: Job[], ref: string | null, plan: Plan, style: Delivery = activeDelivery()): Promise<void> {
  const model = modelFor(ref);
  const cache = join(process.cwd(), '.cache', 'voices', 'lines');
  mkdirSync(cache, {recursive: true});
  const voiceId = ref ? createHash('sha256').update(readFileSync(ref)).digest('hex') : 'built-in';
  const keyed = jobs.map((j) => ({...j, cached: join(cache, createHash('sha256').update(JSON.stringify([1, model, voiceId, j.text, ...(model === 'standard' && (style.emotion !== 0.5 || style.cfg !== 0.5) ? [style.emotion, style.cfg] : [])])).digest('hex').slice(0, 24) + '.wav')}));
  const todo = [...new Map(keyed.filter((j) => !existsSync(j.cached)).map((j) => [j.cached, j])).values()].sort((a, b) => b.text.length - a.text.length);
  const workers = Math.min(plan.workers, todo.length);
  // Longest first, always to the least busy worker.
  const buckets = Array.from({length: workers}, () => ({load: 0, jobs: [] as {text: string; file: string; seed: number}[]}));
  for (const j of todo) {
    const b = buckets.reduce((x, y) => (y.load < x.load ? y : x));
    b.jobs.push({text: j.text, file: j.cached, seed: 7});
    b.load += j.text.length + 15;
  }
  await Promise.all(
    buckets.map(
      (b, i) =>
        new Promise<void>((resolve, reject) => {
          const cfg = join(cache, `jobs-${randomUUID()}.json`);
          writeFileSync(cfg, JSON.stringify({model, device: plan.device, threads: plan.threads, ref, ...style, jobs: b.jobs}));
          // HF_HUB_DISABLE_XET: fetch model files over plain HTTPS. Only the first run needs the network.
          const p = spawn(python(), [SCRIPT, 'run', cfg], {env: {...process.env, HF_HUB_DISABLE_XET: '1', OMP_NUM_THREADS: String(plan.threads), PYTHONWARNINGS: 'ignore'}});
          let err = '';
          p.stderr.on('data', (d) => (err = (err + d).slice(-3000)));
          p.stdout.on('data', (d) => {
            for (const l of String(d).split('\n')) if (l.startsWith('WARN') || process.env.VOICE_DEBUG) console.log(`  ${l.startsWith('WARN') ? '⚠' : `[${i}]`} ${l}`);
          });
          p.on('error', reject);
          p.on('close', (code) => (code === 0 ? resolve() : reject(new Error(`Chatterbox failed:\n${err}`))));
        }),
    ),
  );
  for (const j of keyed) {
    const tempo = style.pace ? tempoFor(j.text, spokenSeconds(j.cached), style.pace) : 1;
    if (tempo === 1) copyFileSync(j.cached, j.file);
    else execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', j.cached, '-af', STRETCH(tempo), j.file]);
  }
}
