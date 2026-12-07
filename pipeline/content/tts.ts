// Optional offline narration with Piper TTS (https://github.com/rhasspy/piper, MIT).
// Install:  pip install piper-tts   (voices are downloaded on first use)
// Each subtitle cue is synthesised and placed at its exact start time with FFmpeg.
import {execFileSync, spawnSync} from 'node:child_process';
import {existsSync, mkdirSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {fetchBuffer} from '../lib/http';
import type {Language} from '../../src/types';
import type {Cue} from './content';

// Voices with licences that permit commercial use (see each MODEL_CARD on Hugging Face).
const VOICES: Record<Language, {path: string; name: string}> = {
  en: {path: 'en/en_GB/alan/medium', name: 'en_GB-alan-medium'},
  de: {path: 'de/de_DE/thorsten/high', name: 'de_DE-thorsten-high'},
};
const HF = 'https://huggingface.co/rhasspy/piper-voices/resolve/main';

const piperCmd = (): string[] | null => {
  if (spawnSync('piper', ['--help']).status === 0) return ['piper'];
  if (spawnSync('python3', ['-c', 'import piper']).status === 0) return ['python3', '-m', 'piper'];
  return null;
};

const duration = (file: string) =>
  Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString().trim());

export async function synthesizeNarration(cues: Cue[], lang: Language, outWav: string, totalSeconds: number): Promise<boolean> {
  const cmd = piperCmd();
  if (!cmd) {
    console.warn('  ⚠ Piper TTS not installed (pip install piper-tts) – skipping voice-over.');
    return false;
  }
  const v = VOICES[lang];
  const dir = join(process.cwd(), '.cache', 'voices');
  mkdirSync(dir, {recursive: true});
  const model = join(dir, `${v.name}.onnx`);
  for (const ext of ['.onnx', '.onnx.json']) {
    const f = join(dir, `${v.name}${ext}`);
    if (!existsSync(f)) writeFileSync(f, await fetchBuffer(`${HF}/${v.path}/${v.name}${ext}`, {timeoutMs: 300000}));
  }
  const tmp = join(dir, 'tmp');
  mkdirSync(tmp, {recursive: true});
  const inputs: string[] = [];
  const filters: string[] = [];
  cues.forEach((c, i) => {
    const raw = join(tmp, `c${i}.wav`);
    const r = spawnSync(cmd[0], [...cmd.slice(1), '--model', model, '--output_file', raw], {input: c.text});
    if (r.status !== 0) throw new Error(`piper failed: ${r.stderr}`);
    const d = duration(raw);
    const slot = Math.max(0.5, c.end - c.start);
    const tempo = Math.min(1.3, Math.max(1, d / slot));
    inputs.push('-i', raw);
    filters.push(`[${i}:a]atempo=${tempo.toFixed(3)},adelay=${Math.round(c.start * 1000)}|${Math.round(c.start * 1000)},apad[a${i}]`);
  });
  const mix = `${filters.join(';')};${cues.map((_, i) => `[a${i}]`).join('')}amix=inputs=${cues.length}:normalize=0,atrim=0:${totalSeconds.toFixed(2)},loudnorm=I=-16:TP=-1.5[out]`;
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...inputs, '-filter_complex', mix, '-map', '[out]', '-ar', '48000', '-ac', '2', outWav]);
  return true;
}
