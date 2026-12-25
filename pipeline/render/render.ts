// Programmatic Remotion rendering (video, preview, thumbnail, frame checks).
import {bundle} from '@remotion/bundler';
import {renderFrames, renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import type {EpisodeData} from '../../src/types';
import type {CoverProps, OpenerProps} from '../social/types';
import {FPS as FPS_OUT} from '../../src/lib/timeline';
import {layoutTag} from '../../src/theme';

const PREINSTALLED = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const browserExecutable = process.env.REMOTION_BROWSER ?? (existsSync(PREINSTALLED) ? PREINSTALLED : null);
const gl = (process.env.REMOTION_GL as 'angle' | 'swangle' | 'egl' | undefined) ?? 'swangle';

let bundleUrl: string | null = null;
const getBundle = async () => {
  if (!bundleUrl) {
    bundleUrl = await bundle({
      entryPoint: join(process.cwd(), 'src/index.ts'),
      publicDir: join(process.cwd(), 'public'),
    });
  }
  return bundleUrl;
};

/** Hash of everything that draws the picture: after a change in src/ old chunks must not be reused. */
const sourceHash = () => {
  const h = createHash('sha256');
  for (const f of (readdirSync('src', {recursive: true}) as string[]).sort()) if (/\.(tsx?|css|json)$/.test(f)) h.update(f).update(readFileSync(join('src', f)));
  return h.digest('hex');
};

const chromiumOptions = {gl, enableMultiProcessOnLinux: true} as const;

export async function renderEpisode(opts: {
  data: EpisodeData;
  outFile: string;
  scale?: number;
  concurrency?: number;
  crf?: number;
  /** Render in resumable chunks of N frames, joined with FFmpeg (default 300). 0 = single pass. */
  chunkFrames?: number;
  /** Absolute path of a narration WAV to mux in with FFmpeg. */
  audioFile?: string;
  /** Render only the first N frames (short previews). */
  maxFrames?: number;
  onProgress?: (p: number) => void;
}) {
  const serveUrl = await getBundle();
  // Narration is muxed afterwards by FFmpeg, so render the picture only.
  const data = {...opts.data, narration: undefined};
  const inputProps = {data};
  const composition = await selectComposition({serveUrl, id: 'TravelEpisode', inputProps, browserExecutable, chromiumOptions});
  const total = Math.min(composition.durationInFrames, opts.maxFrames ?? Infinity);
  const chunk = opts.chunkFrames ?? 300;
  const ranges: [number, number][] = [];
  for (let f = 0; f < total; f += chunk || total) ranges.push([f, Math.min(total, f + (chunk || total)) - 1]);
  const workDir = opts.outFile.replace(/\.mp4$/, '') + '.chunks';
  // Resume only chunks of the same episode data and the same design; a new voice or route changes the timing.
  const stamp = createHash('sha256').update(JSON.stringify([{...data, generatedAt: ''}, opts.crf ?? 21, opts.scale ?? 1, sourceHash()])).digest('hex');
  const stampFile = `${workDir}/stamp`;
  if (existsSync(workDir) && (!existsSync(stampFile) || readFileSync(stampFile, 'utf8') !== stamp)) rmSync(workDir, {recursive: true});
  mkdirSync(workDir, {recursive: true});
  writeFileSync(stampFile, stamp);
  const files: string[] = [];
  for (const [i, [a, b]] of ranges.entries()) {
    const file = `${workDir}/part-${String(i).padStart(3, '0')}-${a}-${b}.mp4`;
    files.push(file);
    if (existsSync(file)) continue; // resume support
    await renderMedia({
      serveUrl,
      composition,
      inputProps,
      codec: 'h264',
      crf: opts.crf ?? 21,
      pixelFormat: 'yuv420p',
      outputLocation: file + '.tmp.mp4',
      frameRange: [a, b],
      muted: true,
      scale: opts.scale ?? 1,
      concurrency: opts.concurrency ?? 2,
      browserExecutable,
      chromiumOptions,
      imageFormat: 'jpeg',
      jpegQuality: 92,
      timeoutInMilliseconds: 180000,
      onProgress: ({progress}) => opts.onProgress?.((a + progress * (b - a + 1)) / total),
    });
    renameSync(file + '.tmp.mp4', file);
  }
  // Join chunks losslessly and add the narration track
  const list = `${workDir}/list.txt`;
  writeFileSync(list, files.map((f) => `file '${resolve(f)}'`).join('\n'));
  const args = ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list];
  if (opts.audioFile && existsSync(opts.audioFile)) {
    args.push('-i', opts.audioFile, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-af', 'apad', '-t', (total / FPS_OUT).toFixed(3));
  } else {
    args.push('-c', 'copy');
  }
  // Built inside the work folder, so the output folder only ever holds finished videos
  let done = `${workDir}/joined.mp4`;
  args.push('-metadata', `comment=${layoutTag}`, '-movflags', '+faststart', done);
  execFileSync('ffmpeg', args);
  // Keep the deliverable under GitHub's 100 MB file limit
  if (statSync(done).size > 95e6) {
    const small = `${workDir}/small.mp4`;
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', done, '-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', small]);
    rmSync(done);
    done = small;
  }
  renameSync(done, opts.outFile);
  return total;
}

export async function renderThumbnail(data: EpisodeData, outFile: string) {
  const serveUrl = await getBundle();
  const inputProps = {data};
  const composition = await selectComposition({serveUrl, id: 'Thumbnail', inputProps, browserExecutable, chromiumOptions});
  await renderStill({serveUrl, composition, inputProps, output: outFile, browserExecutable, chromiumOptions, imageFormat: 'jpeg', jpegQuality: 92});
}

/** Render selected frames of the episode as JPEGs (preview contact sheet / QA). */
export async function renderPreviewFrames(data: EpisodeData, frames: number[], outDir: string) {
  const serveUrl = await getBundle();
  const inputProps = {data};
  const composition = await selectComposition({serveUrl, id: 'TravelEpisode', inputProps, browserExecutable, chromiumOptions});
  const files: string[] = [];
  for (const f of frames) {
    const output = join(outDir, `frame-${String(f).padStart(5, '0')}.jpg`);
    await renderStill({serveUrl, composition, inputProps, frame: f, output, browserExecutable, chromiumOptions, imageFormat: 'jpeg', jpegQuality: 85, scale: 0.5, timeoutInMilliseconds: 180000});
    files.push(output);
  }
  void renderFrames;
  return files;
}

/** Cover images for the social packages (no map, so this is fast). */
export async function renderCover(props: CoverProps, outFile: string) {
  const serveUrl = await getBundle();
  const inputProps = {...props};
  const composition = await selectComposition({serveUrl, id: 'SocialCover', inputProps, browserExecutable, chromiumOptions});
  await renderStill({serveUrl, composition, inputProps, output: outFile, browserExecutable, chromiumOptions, imageFormat: 'jpeg', jpegQuality: 92});
}

/** Silent photo opener that is laid over the start of a finished episode. */
export async function renderOpener(props: OpenerProps, outFile: string) {
  const serveUrl = await getBundle();
  const inputProps = {...props};
  const composition = await selectComposition({serveUrl, id: 'HookOpener', inputProps, browserExecutable, chromiumOptions});
  await renderMedia({serveUrl, composition, inputProps, codec: 'h264', crf: 14, pixelFormat: 'yuv420p', outputLocation: outFile, muted: true, concurrency: 2, browserExecutable, chromiumOptions, imageFormat: 'jpeg', jpegQuality: 94});
}
