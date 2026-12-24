// Voice profiles. voices/active.json names the narrator used for every video;
// voices/<name>/ holds a cloned voice (reference.wav + voice.json). Reference recordings
// are personal data, so they are gitignored.
import {execFileSync, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {basename, join} from 'node:path';

const DIR = join(process.cwd(), 'voices');
const ACTIVE = join(DIR, 'active.json');
export const FALLBACK_VOICE = 'bm_daniel';

export interface VoiceProfile {
  name: string;
  /** Who the speaker is and why we may use the voice – required. */
  authorization: string;
  createdAt: string;
  source: string;
  segment: {start: number; length: number};
  referenceSha256: string;
}

export const profileDir = (name: string) => join(DIR, name);
export const referenceFile = (name: string) => join(DIR, name, 'reference.wav');

export function loadProfile(name: string): VoiceProfile | null {
  const f = join(DIR, name, 'voice.json');
  return existsSync(f) && existsSync(referenceFile(name)) ? JSON.parse(readFileSync(f, 'utf8')) : null;
}

export const isKokoroVoice = (name: string) => existsSync(join(process.cwd(), 'node_modules/kokoro-js/voices', `${name}.bin`));
/** Qwen3-TTS built-in voices, used as "qwen-ryan" etc. */
export const QWEN_SPEAKERS = ['ryan', 'aiden', 'uncle_fu', 'dylan', 'eric', 'vivian', 'serena', 'ono_anna', 'sohee'];
export const qwenSpeaker = (name: string) => QWEN_SPEAKERS.find((s) => name === `qwen-${s}`) ?? null;
export const isKnownVoice = (name: string) => name === 'chatterbox' || qwenSpeaker(name) !== null || isKokoroVoice(name) || loadProfile(name) !== null;

/**
 * Delivery of the built-in Chatterbox voice, from voices/active.json.
 * emotion: 0.5 neutral, higher = more expressive. cfg: 0.5 default, lower suits higher emotion.
 * pace: most characters per second the narrator may speak; faster lines are slowed to it, pitch unchanged.
 *   0 = off. About 15 is calm, 18 lively.
 */
export interface Delivery {
  emotion: number;
  cfg: number;
  pace: number;
}
export const activeDelivery = (): Delivery => ({emotion: 0.5, cfg: 0.5, pace: 0, ...(existsSync(ACTIVE) ? JSON.parse(readFileSync(ACTIVE, 'utf8')).delivery : {})});

/** How a Qwen voice should speak, in plain English, from voices/active.json. */
export const activeQwenStyle = (): {style: string; pace: number} => ({
  style: 'Speak warmly, like the narrator of a travel documentary.',
  pace: 0,
  ...(existsSync(ACTIVE) ? JSON.parse(readFileSync(ACTIVE, 'utf8')).qwen : {}),
});

export const activeVoice = (): string => (existsSync(ACTIVE) ? JSON.parse(readFileSync(ACTIVE, 'utf8')).voice : FALLBACK_VOICE);

export function setActiveVoice(name: string) {
  if (!isKnownVoice(name)) throw new Error(`Unknown voice "${name}".`);
  mkdirSync(DIR, {recursive: true});
  writeFileSync(ACTIVE, JSON.stringify({voice: name, delivery: activeDelivery(), qwen: activeQwenStyle()}, null, 1) + '\n');
}

const RATE = 16000;
const FRAME = RATE / 20; // 50 ms

/** Loudness (dB) of each 50 ms frame. */
export const frameLevels = (pcm: Int16Array): number[] => {
  const out: number[] = [];
  for (let i = 0; i + FRAME <= pcm.length; i += FRAME) {
    let s = 0;
    for (let k = i; k < i + FRAME; k++) s += pcm[k] * pcm[k];
    out.push(10 * Math.log10(s / FRAME / 32768 ** 2 + 1e-10));
  }
  return out;
};

const pct = (xs: number[], p: number) => [...xs].sort((a, b) => a - b)[Math.min(xs.length - 1, Math.floor(xs.length * p))];

/** The `seconds`-long window with the most speech, starting in a pause so no word is clipped. */
export function bestWindow(levels: number[], seconds: number): {start: number; length: number; voiced: number; snr: number} {
  const loud = pct(levels, 0.9);
  const quiet = pct(levels, 0.05);
  const thr = Math.max(loud - 25, (loud + quiet) / 2 - 6);
  const v = levels.map((l) => (l > thr ? 1 : 0));
  const n = Math.min(levels.length, Math.round(seconds * 20));
  let sum = v.slice(0, n).reduce<number>((a, b) => a + b, 0);
  let best = {i: 0, score: -1, sum};
  for (let i = 0; i + n <= v.length; i++) {
    if (i) sum += v[i + n - 1] - v[i - 1];
    const score = sum + (v[i] ? 0 : 6) + (v[i + n - 1] ? 0 : 6);
    if (score > best.score) best = {i, score, sum};
  }
  return {start: best.i / 20, length: n / 20, voiced: best.sum / n, snr: loud - quiet};
}

/** Create a voice profile from an audio or video file the user is authorised to clone. */
export function createProfile(o: {name: string; file: string; authorization: string; start?: number; length?: number}): {profile: VoiceProfile; warnings: string[]} {
  if (!/^[a-z0-9][a-z0-9_-]*$/.test(o.name)) throw new Error('Voice name: use lowercase letters, digits, "-" and "_".');
  if (o.name === 'chatterbox' || isKokoroVoice(o.name) || qwenSpeaker(o.name)) throw new Error(`"${o.name}" is a built-in voice; choose another name.`);
  if (loadProfile(o.name)) throw new Error(`Voice "${o.name}" already exists; choose another name or delete voices/${o.name} first.`);
  if (!existsSync(o.file)) throw new Error(`File not found: ${o.file}`);
  if (o.authorization.trim().length < 5) throw new Error('Say whose voice it is and that they agreed, e.g. --authorized "My own voice".');
  const hasAudio = spawnSync('ffprobe', ['-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', o.file], {encoding: 'utf8'});
  if (!hasAudio.stdout?.trim()) throw new Error('This file has no audio track.');

  const raw = execFileSync('ffmpeg', ['-loglevel', 'error', '-i', o.file, '-map', '0:a:0', '-t', '1800', '-ac', '1', '-ar', String(RATE), '-f', 's16le', '-'], {maxBuffer: 1 << 28});
  const pcm = new Int16Array(raw.buffer.slice(raw.byteOffset, raw.byteOffset + (raw.length & ~1)));
  const total = pcm.length / RATE;
  const warnings: string[] = [];
  if (total < 6) throw new Error(`Only ${total.toFixed(1)} s of audio; at least 6 s of clear speech is needed (10–20 s is ideal).`);
  if (total < 10) warnings.push(`Only ${total.toFixed(1)} s of audio; 10–20 s gives a closer match.`);
  const levels = frameLevels(pcm);
  const want = Math.min(o.length ?? 15, total);
  if (want < 6) throw new Error('--length must be at least 6 seconds.');
  const from = o.start ?? 0;
  if (o.start !== undefined && from + want > total + 0.05) throw new Error(`--start ${from} plus ${want} s runs past the end (${total.toFixed(1)} s).`);
  const win = o.start !== undefined ? {...bestWindow(levels.slice(Math.round(from * 20), Math.round((from + want) * 20)), want), start: from} : bestWindow(levels, want);
  if (win.voiced < 0.5) warnings.push(`Only ${Math.round(win.voiced * 100)} % of the chosen part is speech.`);
  if (win.snr < 25) warnings.push('Noticeable background noise or music; a quieter recording will clone better.');
  let clipped = 0;
  for (const x of pcm) if (Math.abs(x) >= 32700) clipped++;
  if (clipped / pcm.length > 0.001) warnings.push('The recording is distorted (too loud at the microphone).');

  mkdirSync(profileDir(o.name), {recursive: true});
  const ref = referenceFile(o.name);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-ss', String(win.start), '-t', String(win.length), '-i', o.file, '-map', '0:a:0', '-af', 'highpass=f=60,loudnorm=I=-20:TP=-2', '-ac', '1', '-ar', '24000', ref]);
  const profile: VoiceProfile = {
    name: o.name,
    authorization: o.authorization.trim(),
    createdAt: new Date().toISOString(),
    source: basename(o.file),
    segment: {start: win.start, length: win.length},
    referenceSha256: createHash('sha256').update(readFileSync(ref)).digest('hex'),
  };
  writeFileSync(join(profileDir(o.name), 'voice.json'), JSON.stringify(profile, null, 1) + '\n');
  return {profile, warnings};
}
