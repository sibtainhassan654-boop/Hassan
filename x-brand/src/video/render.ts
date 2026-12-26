// Makes the MP4 with Remotion (free for individuals). ffmpeg comes with it, nothing else has to be installed.
import {availableParallelism} from 'node:os';
import {join} from 'node:path';
import {ROOT} from '../config.ts';
import {browserPath} from '../render.ts';
import {fontFaces, LOOKS} from '../templates.ts';

export const SCENES = ['dolly-zoom', 'steps', 'cinematic'];
export async function renderVideo(o: {scene: string; photo?: string; credit?: string; data: Record<string, any>; topic: string; handle: string; file: string}): Promise<{seconds: number}> {
  const {data} = o;
  if (!SCENES.includes(o.scene)) throw new Error(`unknown animation "${o.scene}"`);
  if (!data.title || !Array.isArray(data.steps) || data.steps.length < 2 || data.steps.length > 5 || data.steps.some((s: any) => !s.title || !s.text || s.title.length > 40 || s.text.length > 110)) throw new Error('the animation needs a title and 2 to 5 steps (title up to 40, text up to 110 letters)');
  if (data.title.length > 48) throw new Error('the title of the animation is too long');
  const browserExecutable = browserPath();
  if (!browserExecutable) throw new Error('No browser found for the animation.');
  const [{bundle}, {selectComposition, renderMedia}] = await Promise.all([import('@remotion/bundler'), import('@remotion/renderer')]);
  const serveUrl = await bundle({entryPoint: join(ROOT, 'src', 'video', 'index.tsx'), onProgress: () => {}});
  const look = LOOKS[o.topic] ?? LOOKS.facts;
  const inputProps = {scene: o.scene, title: data.title, steps: data.steps, source: data.source, photo: o.photo, credit: o.credit, section: look.name, handle: o.handle.replace(/^@/, ''), look, fonts: fontFaces()};
  const common = {serveUrl, id: 'explainer', inputProps, browserExecutable, chromeMode: 'chrome-for-testing' as const, logLevel: 'error' as const};
  const composition = await selectComposition(common);
  await renderMedia({...common, composition, codec: 'h264', crf: 20, pixelFormat: 'yuv420p', colorSpace: 'bt709', outputLocation: o.file, muted: true, concurrency: Math.max(1, Math.min(6, availableParallelism() - 1))});
  return {seconds: composition.durationInFrames / composition.fps};
}
