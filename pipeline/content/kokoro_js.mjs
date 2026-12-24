// Local Kokoro-82M narration via kokoro-js (ONNX Runtime, CPU). No API key, no account.
// Usage: node pipeline/content/kokoro_js.mjs jobs.json
//   jobs.json: [{"text": "...", "file": "out.wav", "voice": "bm_george", "speed": 0.95}, …]
// The model (Apache-2.0) downloads once into .cache/voices/kokoro-js; later runs load it from there.
import {mkdirSync, readFileSync} from 'node:fs';
import {join} from 'node:path';
import {env} from '@huggingface/transformers';
import {KokoroTTS} from 'kokoro-js';

const MODEL = 'onnx-community/Kokoro-82M-v1.0-ONNX';
env.cacheDir = join(process.cwd(), '.cache', 'voices', 'kokoro-js');
mkdirSync(env.cacheDir, {recursive: true});

const jobs = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const t0 = Date.now();
const tts = await KokoroTTS.from_pretrained(MODEL, {dtype: 'fp32', device: 'cpu'}); // fp32 = best quality
console.log(`model ready in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
for (const j of jobs) {
  const t = Date.now();
  const audio = await tts.generate(j.text, {voice: j.voice, speed: j.speed ?? 0.95});
  await audio.save(j.file);
  console.log(`${j.voice}: ${(audio.audio.length / audio.sampling_rate).toFixed(1)} s audio in ${((Date.now() - t) / 1000).toFixed(1)} s → ${j.file}`);
}
