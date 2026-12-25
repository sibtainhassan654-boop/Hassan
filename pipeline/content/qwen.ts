// Runs Qwen3-TTS (Apache-2.0) in its own Python environment: tools/qwen3-tts/.venv
import {spawn} from 'node:child_process';
import {randomUUID} from 'node:crypto';
import {existsSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {LINE_CACHE, renderLines, type Job} from './lines';
import {activeQwenStyle} from './voices';

const SCRIPT = join(process.cwd(), 'pipeline', 'content', 'qwen_narrate.py');
const VENV = join(process.cwd(), 'tools', 'qwen3-tts', '.venv');
const PYTHON = process.platform === 'win32' ? join(VENV, 'Scripts', 'python.exe') : join(VENV, 'bin', 'python');

// Places of remembrance are never announced in an excited voice.
const CALM_STYLE = 'Speak calmly, quietly and respectfully, in a serious tone.';
export const isSolemn = (text: string) => /\b(holocaust|murdered|concentration camp|victims)\b/i.test(text);

export async function qwenSpeak(jobs: Job[], speaker: string): Promise<void> {
  const {style, pace} = activeQwenStyle();
  await speakInStyle(jobs.filter((j) => !isSolemn(j.text)), speaker, style, pace);
  await speakInStyle(jobs.filter((j) => isSolemn(j.text)), speaker, CALM_STYLE, pace);
}

async function speakInStyle(jobs: Job[], speaker: string, style: string, pace: number): Promise<void> {
  if (!jobs.length) return;
  if (!existsSync(PYTHON)) throw new Error('Qwen3-TTS is not installed. Run: python3 tools/qwen3-tts/make_samples.py --install-only');
  await renderLines(jobs, (text) => ['qwen3-1.7B', speaker, style, text], pace, (missing) => {
    const cfg = join(LINE_CACHE, `jobs-${randomUUID()}.json`);
    writeFileSync(cfg, JSON.stringify({speaker, style, jobs: missing.map((j) => ({...j, seed: 7}))}));
    return new Promise((resolve, reject) => {
      // HF_HUB_DISABLE_XET: fetch model files over plain HTTPS. Only the first run needs the network.
      const p = spawn(PYTHON, [SCRIPT, cfg], {env: {...process.env, HF_HUB_DISABLE_XET: '1'}});
      let err = '';
      p.stderr.on('data', (d) => (err = (err + d).slice(-3000)));
      p.stdout.on('data', (d) => {
        for (const l of String(d).split('\n')) {
          if (l.startsWith('WARN')) console.log(`  ⚠ ${l.slice(5)}`);
          else if (l.startsWith('INFO')) console.log(`  ✓ ${l.slice(5)}`);
          else if (process.env.VOICE_DEBUG && l.trim()) console.log(`  ${l}`);
        }
      });
      p.on('error', reject);
      p.on('close', (code) => (code === 0 ? resolve() : reject(new Error(`Qwen3-TTS failed:\n${err}`))));
    });
  });
}
