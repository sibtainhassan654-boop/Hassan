// Offline narration.
//   English default: Chatterbox TTS (Resemble AI, MIT) – the most natural, human-sounding option.
//   English alternative (--voice am_onyx, bm_lewis, …): Kokoro-82M (Apache-2.0) via kokoro-onnx.
//   German (neither has a German voice here) or fallback: Piper TTS (MIT).
// Install:  see README (Chatterbox lives in its own venv: .cache/venv-cb, or set CHATTERBOX_PYTHON)
// Model files are downloaded on first use. Each subtitle cue is synthesised and
// placed at its exact start time with FFmpeg.
import {execFileSync, spawnSync} from 'node:child_process';
import {existsSync, mkdirSync, rmSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {fetchBuffer} from '../lib/http';
import type {Language} from '../../src/types';
import {speakable, type Cue} from './content';

// Voices with licences that permit commercial use (see each MODEL_CARD on Hugging Face).
const VOICES: Record<Language, {path: string; name: string}> = {
  en: {path: 'en/en_GB/cori/high', name: 'en_GB-cori-high'}, // LibriVox, public domain
  de: {path: 'de/de_DE/thorsten/high', name: 'de_DE-thorsten-high'}, // CC0
};
const HF = 'https://huggingface.co/rhasspy/piper-voices/resolve/main';

// Kokoro model files (Apache-2.0) from the kokoro-onnx project releases
const KOKORO_URL = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0';
const KOKORO_FILES = ['kokoro-v1.0.onnx', 'voices-v1.0.bin'];
/** 'chatterbox' = Chatterbox default voice. Kokoro voices: am_onyx (deepest), bm_lewis, am_michael, bm_fable, am_fenrir, bm_george. */
export const DEFAULT_VOICE = 'chatterbox';
const chatterboxPython = () => {
  const py = process.env.CHATTERBOX_PYTHON ?? join(process.cwd(), '.cache', 'venv-cb', 'bin', 'python');
  return existsSync(py) && spawnSync(py, ['-c', 'import chatterbox, torchaudio']).status === 0 ? py : null;
};
const hasKokoro = () => spawnSync('python3', ['-c', 'import kokoro_onnx, soundfile']).status === 0;

const piperCmd = (): string[] | null => {
  if (spawnSync('piper', ['--help']).status === 0) return ['piper'];
  if (spawnSync('python3', ['-c', 'import piper']).status === 0) return ['python3', '-m', 'piper'];
  return null;
};

const duration = (file: string) =>
  Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString().trim());

type Synth = (jobs: {text: string; file: string}[]) => void;

async function kokoroSynth(voice: string): Promise<Synth> {
  const dir = join(process.cwd(), '.cache', 'voices', 'kokoro');
  mkdirSync(dir, {recursive: true});
  for (const f of KOKORO_FILES) {
    if (!existsSync(join(dir, f))) writeFileSync(join(dir, f), await fetchBuffer(`${KOKORO_URL}/${f}`, {timeoutMs: 600000}));
  }
  const lang = voice.startsWith('b') ? 'en-gb' : 'en-us';
  const script = join(process.cwd(), 'pipeline', 'content', 'kokoro_tts.py');
  return (jobs) => {
    const jf = join(dir, 'jobs.json');
    writeFileSync(jf, JSON.stringify(jobs.map((j) => ({text: speakable(j.text), file: j.file, voice, lang, speed: 0.95}))));
    const r = spawnSync('python3', [script, dir, jf], {encoding: 'utf8', maxBuffer: 1 << 26});
    if (r.status !== 0) throw new Error(`kokoro failed: ${r.stderr}`);
  };
}

function chatterboxSynth(py: string): Synth {
  const script = join(process.cwd(), 'pipeline', 'content', 'chatterbox_tts.py');
  return (jobs) => {
    const jf = join(process.cwd(), '.cache', 'voices', 'cb-jobs.json');
    writeFileSync(jf, JSON.stringify(jobs.map((j) => ({text: speakable(j.text), file: j.file, ref: null, exaggeration: 0.5, cfg_weight: 0.5}))));
    // HF_HUB_DISABLE_XET: download model files over plain HTTPS (the Xet CAS host may be blocked)
    const r = spawnSync(py, [script, jf], {encoding: 'utf8', maxBuffer: 1 << 26, env: {...process.env, HF_HUB_DISABLE_XET: '1'}});
    if (r.status !== 0) throw new Error(`chatterbox failed: ${r.stderr.slice(-2000)}`);
  };
}

async function piperSynth(lang: Language): Promise<Synth | null> {
  const cmd = piperCmd();
  if (!cmd) return null;
  const v = VOICES[lang];
  const dir = join(process.cwd(), '.cache', 'voices');
  mkdirSync(dir, {recursive: true});
  const model = join(dir, `${v.name}.onnx`);
  for (const ext of ['.onnx', '.onnx.json']) {
    const f = join(dir, `${v.name}${ext}`);
    if (!existsSync(f)) writeFileSync(f, await fetchBuffer(`${HF}/${v.path}/${v.name}${ext}`, {timeoutMs: 300000}));
  }
  return (jobs) => {
    for (const j of jobs) {
      const r = spawnSync(cmd[0], [...cmd.slice(1), '--model', model, '--output_file', j.file], {input: speakable(j.text)});
      if (r.status !== 0) throw new Error(`piper failed: ${r.stderr}`);
    }
  };
}

export async function synthesizeNarration(
  cues: Cue[],
  lang: Language,
  outWav: string,
  totalSeconds: number,
  voice: string = DEFAULT_VOICE,
): Promise<string | null> {
  let synth: Synth | null = null;
  let engine = '';
  const cb = lang === 'en' && voice === 'chatterbox' ? chatterboxPython() : null;
  if (cb) {
    synth = chatterboxSynth(cb);
    engine = 'Chatterbox (default voice)';
  } else if (lang === 'en' && hasKokoro()) {
    const kv = voice === 'chatterbox' ? 'am_onyx' : voice;
    if (voice === 'chatterbox') console.warn('  ⚠ Chatterbox not installed – falling back to Kokoro am_onyx (see README).');
    synth = await kokoroSynth(kv);
    engine = `Kokoro (${kv})`;
  } else {
    synth = await piperSynth(lang);
    engine = `Piper (${VOICES[lang].name})`;
  }
  if (!synth) {
    console.warn('  ⚠ No TTS engine installed (pip install kokoro-onnx soundfile, or piper-tts) – skipping voice-over.');
    return null;
  }
  console.log(`  ✓ voice: ${engine}`);
  const tmp = join(process.cwd(), '.cache', 'voices', 'tmp');
  rmSync(tmp, {recursive: true, force: true});
  mkdirSync(tmp, {recursive: true});
  const raw = (i: number) => join(tmp, `c${i}.wav`);
  // Pass 1: full lines. Pass 2: short versions for lines that clearly overrun their slot.
  synth(cues.map((c, i) => ({text: c.text, file: raw(i)})));
  const slot = (c: Cue) => Math.max(0.5, c.end - c.start);
  const redo = cues.map((c, i) => ({c, i})).filter(({c, i}) => c.short && duration(raw(i)) / slot(c) > 1.2);
  if (redo.length) synth(redo.map(({c, i}) => ({text: c.short!, file: raw(i)})));

  const inputs: string[] = [];
  const filters: string[] = [];
  cues.forEach((c, i) => {
    const d = duration(raw(i));
    const tempo = Math.min(1.15, Math.max(1, d / slot(c)));
    if (d / tempo > slot(c) + 0.4) console.warn(`  ⚠ narration line ${i} runs ${(d / tempo - slot(c)).toFixed(1)} s over its slot`);
    const ms = Math.round(c.start * 1000);
    inputs.push('-i', raw(i));
    filters.push(`[${i}:a]aresample=48000,atempo=${tempo.toFixed(3)},adelay=${ms}|${ms},apad[a${i}]`);
  });
  // Documentary polish: gentle low-end warmth, de-harsh the top, light compression, broadcast loudness.
  const polish = 'highpass=f=60,equalizer=f=120:t=q:w=1.1:g=2.5,equalizer=f=5500:t=q:w=1.5:g=-2,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=180:makeup=2';
  const mix = `${filters.join(';')};${cues.map((_, i) => `[a${i}]`).join('')}amix=inputs=${cues.length}:normalize=0,${polish},atrim=0:${totalSeconds.toFixed(2)},loudnorm=I=-16:TP=-1.5[out]`;
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...inputs, '-filter_complex', mix, '-map', '[out]', '-ar', '48000', '-ac', '2', outWav]);
  return engine;
}
