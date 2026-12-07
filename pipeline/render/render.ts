// Programmatic Remotion rendering (video, preview, thumbnail, frame checks).
import {bundle} from '@remotion/bundler';
import {renderFrames, renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import {existsSync} from 'node:fs';
import {join} from 'node:path';
import type {EpisodeData} from '../../src/types';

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

const chromiumOptions = {gl, enableMultiProcessOnLinux: true} as const;

export async function renderEpisode(opts: {
  data: EpisodeData;
  outFile: string;
  scale?: number;
  concurrency?: number;
  crf?: number;
  onProgress?: (p: number) => void;
}) {
  const serveUrl = await getBundle();
  const inputProps = {data: opts.data};
  const composition = await selectComposition({serveUrl, id: 'TravelEpisode', inputProps, browserExecutable, chromiumOptions});
  await renderMedia({
    serveUrl,
    composition,
    inputProps,
    codec: 'h264',
    crf: opts.crf ?? 18,
    pixelFormat: 'yuv420p',
    outputLocation: opts.outFile,
    scale: opts.scale ?? 1,
    concurrency: opts.concurrency ?? 2,
    browserExecutable,
    chromiumOptions,
    imageFormat: 'jpeg',
    jpegQuality: 92,
    timeoutInMilliseconds: 180000,
    onProgress: ({progress}) => opts.onProgress?.(progress),
  });
  return composition.durationInFrames;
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
