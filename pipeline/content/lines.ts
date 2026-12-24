// Finished narration lines are cached by text + voice settings, then slowed to an even pace.
import {execFileSync, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {copyFileSync, existsSync, mkdirSync} from 'node:fs';
import {join} from 'node:path';

export interface Job {
  text: string;
  file: string;
}

export const LINE_CACHE = join(process.cwd(), '.cache', 'voices', 'lines');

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

/** Record only the lines that are not cached yet; `key` must cover everything that changes the sound. */
export async function renderLines(jobs: Job[], key: (text: string) => unknown[], pace: number, record: (missing: Job[]) => Promise<void>) {
  mkdirSync(LINE_CACHE, {recursive: true});
  const cached = (text: string) => join(LINE_CACHE, createHash('sha256').update(JSON.stringify(key(text))).digest('hex').slice(0, 24) + '.wav');
  const missing = [...new Set(jobs.map((j) => j.text))].map((text) => ({text, file: cached(text)})).filter((j) => !existsSync(j.file));
  if (missing.length) await record(missing);
  for (const j of jobs) {
    const src = cached(j.text);
    const tempo = pace ? tempoFor(j.text, spokenSeconds(src), pace) : 1;
    if (tempo === 1) copyFileSync(src, j.file);
    else execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', src, '-af', STRETCH(tempo), j.file]);
  }
}
