// Local narration – no API keys, no accounts, no paid services.
// The narrator is set once in voices/active.json (npm run voice -- use <name>):
//   qwen-ryan and the other Qwen voices: Qwen3-TTS (Apache-2.0) in tools/qwen3-tts/.venv
//   a cloned voice, or 'chatterbox': Chatterbox TTS (MIT) in its own venv
//   a Kokoro voice such as bm_daniel: Kokoro-82M (Apache-2.0) through the kokoro-js npm package
//   German (Kokoro has no German voice): Piper TTS (MIT).
// Every line is recorded and measured first; the scenes are then timed to the voice
// (src/lib/timeline.ts), so the audio is never squeezed or cut to fit.
import {execFileSync, spawnSync} from 'node:child_process';
import {existsSync, mkdirSync, rmSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {fetchBuffer} from '../lib/http';
import {buildTimeline, FPS} from '../../src/lib/timeline';
import type {EpisodeData, Language, SpeechTiming} from '../../src/types';
import {chatterboxSpeak, describePlan, detectHardware, planFor} from './chatterbox';
import {qwenSpeak} from './qwen';
import {activeVoice, isKokoroVoice, loadProfile, qwenSpeaker, referenceFile} from './voices';
import {speakable, spokenLines, voicedCues, type Cue, type SpokenLines} from './content';

// Voices with licences that permit commercial use (see each MODEL_CARD on Hugging Face).
const VOICES: Record<Language, {path: string; name: string}> = {
  en: {path: 'en/en_GB/cori/high', name: 'en_GB-cori-high'}, // LibriVox, public domain
  de: {path: 'de/de_DE/thorsten/high', name: 'de_DE-thorsten-high'}, // CC0
};
const HF = 'https://huggingface.co/rhasspy/piper-voices/resolve/main';

/** Longest video we allow the narration to produce. */
const MAX_SECONDS = 90;
const piperCmd = (): string[] | null => {
  if (spawnSync('piper', ['--help']).status === 0) return ['piper'];
  if (spawnSync('python3', ['-c', 'import piper']).status === 0) return ['python3', '-m', 'piper'];
  return null;
};

const duration = (file: string) =>
  Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString().trim());

type Synth = (jobs: {text: string; file: string}[], speed: number) => void | Promise<void>;

function kokoroSynth(voice: string): Synth {
  const script = join(process.cwd(), 'pipeline', 'content', 'kokoro_js.mjs');
  return (jobs, speed) => {
    const jf = join(process.cwd(), '.cache', 'voices', 'tmp', 'jobs.json');
    writeFileSync(jf, JSON.stringify(jobs.map((j) => ({text: speakable(j.text), file: j.file, voice, speed}))));
    // NODE_USE_ENV_PROXY only matters for the one-time model download behind a proxy.
    const r = spawnSync(process.execPath, ['--no-warnings', script, jf], {encoding: 'utf8', maxBuffer: 1 << 26, env: {...process.env, NODE_USE_ENV_PROXY: '1'}});
    if (r.status !== 0) throw new Error(`kokoro-js failed: ${(r.stderr || String(r.error)).slice(-2000)}`);
  };
}

function chatterboxSynth(ref: string | null): Synth {
  const h = detectHardware();
  const plan = planFor(h);
  console.log(`  ✓ ${describePlan(h, plan)}`);
  return (jobs) => chatterboxSpeak(jobs.map((j) => ({text: speakable(j.text), file: j.file})), ref, plan);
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

/** Drop the silence a TTS engine leaves around a line, so measured length = spoken length. */
const trimSilence = (src: string, dst: string) => {
  const cut = 'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03';
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', src, '-af', `aresample=48000,${cut},areverse,${cut},areverse`, '-ac', '1', dst]);
};

type Key = 'hook' | 'start' | 'overview' | 'stats' | 'cta';
const SINGLE: Key[] = ['hook', 'start', 'overview', 'stats', 'cta'];

export interface Narration {
  engine: string;
  speech: SpeechTiming;
  cues: Cue[];
}

/** Record the narration, time the episode to it and write the mixed track to outWav. */
export async function synthesizeNarration(data: EpisodeData, outWav: string, voice: string = activeVoice()): Promise<Narration | null> {
  const lang = data.language;
  let synth: Synth | null = null;
  let engine = '';
  const profile = loadProfile(voice);
  if (lang === 'en' && (profile || voice === 'chatterbox')) {
    synth = chatterboxSynth(profile ? referenceFile(voice) : null);
    engine = profile ? `Chatterbox (cloned voice "${voice}")` : 'Chatterbox (built-in voice)';
  } else if (lang === 'en' && qwenSpeaker(voice)) {
    const speaker = qwenSpeaker(voice)!;
    synth = (jobs) => qwenSpeak(jobs.map((j) => ({text: speakable(j.text), file: j.file})), speaker);
    engine = `Qwen3-TTS (${speaker})`;
  } else if (lang === 'en') {
    if (!isKokoroVoice(voice)) throw new Error(`Voice "${voice}" not found. Cloned voices live in voices/${voice}/; see: npm run voice -- list`);
    synth = kokoroSynth(voice);
    engine = `Kokoro (${voice})`;
  } else {
    synth = await piperSynth(lang);
    engine = `Piper (${VOICES[lang].name})`;
  }
  if (!synth) {
    console.warn('  ⚠ Piper is not installed (pip install piper-tts) – skipping voice-over.');
    return null;
  }
  console.log(`  ✓ voice: ${engine}`);
  const adjustable = engine.startsWith('Kokoro');
  const tmp = join(process.cwd(), '.cache', 'voices', 'tmp');
  rmSync(tmp, {recursive: true, force: true});
  mkdirSync(tmp, {recursive: true});

  const lines: SpokenLines = spokenLines(data);
  const wav = (id: string) => join(tmp, `${id}.wav`);
  type Line = {id: string; text: string};
  /** Record lines and return their measured lengths. */
  const record = async (batch: Line[], speed: number) => {
    const jobs = batch.filter((j) => j.text);
    await synth!(jobs.map((j) => ({text: j.text, file: wav(`${j.id}-raw`)})), speed);
    const len: Record<string, number> = {};
    for (const j of jobs) {
      trimSilence(wav(`${j.id}-raw`), wav(j.id));
      len[j.id] = duration(wav(j.id));
    }
    return len;
  };
  const body: Line[] = [...SINGLE.map((k) => ({id: k as string, text: lines[k]})), ...lines.facts.map((text, i) => ({id: `fact${i}`, text}))];
  const heads: Line[] = lines.heads.map((text, i) => ({id: `head${i}`, text}));
  const shorts: Line[] = lines.shortHeads.map((text, i) => ({id: `short${i}`, text}));
  const timing = (len: Record<string, number>, head: string): SpeechTiming => ({
    hook: len.hook, start: len.start, overview: len.overview, stats: len.stats, cta: len.cta,
    heads: lines.heads.map((_, i) => len[`${head}${i}`]),
    facts: lines.facts.map((_, i) => len[`fact${i}`] ?? 0),
  });
  const seconds = (speech: SpeechTiming) => buildTimeline({...data, speech}).durationInFrames / FPS;

  let headId = 'head';
  let len = await record([...body, ...heads], 0.95);
  let speech = timing(len, headId);
  // Too long? Tighten in the order the listener notices least; a line is never cut mid-sentence.
  if (seconds(speech) > MAX_SECONDS) {
    headId = 'short';
    len = {...len, ...(await record(shorts, 0.95))};
    speech = timing(len, headId);
  }
  if (seconds(speech) > MAX_SECONDS && adjustable) {
    len = await record([...body, ...shorts], 1.08);
    speech = timing(len, headId);
  }
  while (seconds(speech) > MAX_SECONDS && speech.facts.some((x) => x > 0)) {
    const i = speech.facts.indexOf(Math.max(...speech.facts));
    speech = {...speech, facts: speech.facts.map((x, k) => (k === i ? 0 : x))};
    console.log(`  · fact for stop ${i + 1} stays on the card but is not spoken (video would exceed ${MAX_SECONDS} s)`);
  }
  const used: SpokenLines = headId === 'short' ? {...lines, heads: lines.shortHeads} : lines;
  const cues = voicedCues({...data, speech}, used);
  // same order as voicedCues
  const ids = ['hook', 'start', ...data.legs.flatMap((_, i) => [`${headId}${i}`, ...(speech.facts[i] ? [`fact${i}`] : [])]), 'overview', 'stats', 'cta'];
  if (ids.length !== cues.length) throw new Error(`narration mismatch: ${ids.length} recordings for ${cues.length} cues`);

  const inputs = ids.flatMap((id) => ['-i', wav(id)]);
  const placed = cues.map((c, i) => `[${i}:a]adelay=${Math.round(c.start * 1000)},apad[a${i}]`);
  // Documentary polish: gentle low-end warmth, de-harsh the top, light compression, broadcast loudness.
  const polish = 'highpass=f=60,equalizer=f=120:t=q:w=1.1:g=2.5,equalizer=f=5500:t=q:w=1.5:g=-2,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=180:makeup=2';
  const mix = `${placed.join(';')};${cues.map((_, i) => `[a${i}]`).join('')}amix=inputs=${cues.length}:normalize=0,${polish},atrim=0:${seconds(speech).toFixed(3)},loudnorm=I=-16:TP=-1.5[out]`;
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...inputs, '-filter_complex', mix, '-map', '[out]', '-ar', '48000', '-ac', '2', outWav]);
  return {engine, speech, cues};
}
