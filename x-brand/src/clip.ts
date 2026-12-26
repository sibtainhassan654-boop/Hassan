// Downloads free footage, looks at it, and edits it into a commented clip
import {copyFileSync, mkdtempSync, rmSync} from 'node:fs';
import {availableParallelism, tmpdir} from 'node:os';
import {extname, join} from 'node:path';
import {ROOT} from './config.ts';
import {browserPath} from './render.ts';
import {fontFaces, LOOKS} from './templates.ts';
import type {Note} from './video/Clip.tsx';

export const MAX_SECONDS = 75; // X takes 140 s without Premium. Shorter clips get watched to the end.
export async function probe(file: string): Promise<{seconds: number; width: number; height: number}> {
  const {getVideoMetadata} = await import('@remotion/renderer');
  const m = await getVideoMetadata(file, {logLevel: 'error'});
  if (!m.durationInSeconds) throw new Error('the length of the video is unknown');
  return {seconds: m.durationInSeconds, width: m.width, height: m.height};
}
async function withFootage<T>(file: string, f: (o: {serveUrl: string; name: string; browserExecutable: string}) => Promise<T>): Promise<T> {
  const browserExecutable = browserPath();
  if (!browserExecutable) throw new Error('No browser found for the video.');
  const publicDir = mkdtempSync(join(tmpdir(), 'xb-clip-'));
  const name = `footage${extname(file)}`;
  copyFileSync(file, join(publicDir, name));
  let serveUrl: string | undefined;
  try {
    const {bundle} = await import('@remotion/bundler');
    serveUrl = await bundle({entryPoint: join(ROOT, 'src', 'video', 'index.tsx'), publicDir, onProgress: () => {}});
    return await f({serveUrl, name, browserExecutable});
  } finally { rmSync(publicDir, {recursive: true, force: true}); if (serveUrl) rmSync(serveUrl, {recursive: true, force: true}); }
}
/** Moments spread over a part of the video */
export const moments = (from: number, to: number, n = 9) => Array.from({length: n}, (_, i) => Math.round((from + ((to - from) * (i + 0.5)) / n) * 10) / 10);
export async function contactSheet(file: string, times: number[], ratio: number, out: string): Promise<void> {
  await withFootage(file, async ({serveUrl, name, browserExecutable}) => {
    const {renderStill, selectComposition} = await import('@remotion/renderer');
    const o = {serveUrl, id: 'sheet', inputProps: {file: name, times, ratio}, browserExecutable, chromeMode: 'chrome-for-testing' as const, logLevel: 'error' as const, timeoutInMilliseconds: 90000};
    await renderStill({...o, composition: await selectComposition(o), output: out});
  });
}
export interface Edit {start: number; end: number; title: string; notes: Note[]; subtitles?: Note[]; mute?: boolean}
export function checkEdit(e: Edit, seconds: number): Edit {
  const start = Math.max(0, Number(e.start) || 0), end = Math.min(seconds, Number(e.end) || 0), length = end - start;
  if (length < 4) throw new Error('the clip is shorter than four seconds');
  if (length > MAX_SECONDS) throw new Error(`the clip is longer than ${MAX_SECONDS} seconds`);
  if (!e.title?.trim() || e.title.length > 60) throw new Error('the clip needs a title of up to 60 letters');
  if (!Array.isArray(e.notes) || !e.notes.length) throw new Error('without own notes it would only be a copy');
  const part = (n: Note) => Number.isFinite(n?.x) && Number.isFinite(n?.y) && n.x! > 0.05 && n.x! < 0.95 && n.y! > 0.05 && n.y! < 0.95;
  const tidy = (l: Note[], max: number) => l.filter((n) => n?.text && Number(n.to) > Number(n.from) && Number(n.from) < length).map((n) => { if (n.text.length > max) throw new Error(`a note is too long: "${n.text.slice(0, 40)}"`); return {from: Math.max(0, +n.from), to: Math.min(length, +n.to), text: n.text, ...(part(n) ? {x: n.x, y: n.y} : {})}; }).sort((a, b) => a.from - b.from);
  return {start, end, title: e.title.trim(), notes: tidy(e.notes, 130), subtitles: tidy(e.subtitles ?? [], 160), mute: !!e.mute};
}
export async function renderClip(o: {file: string; edit: Edit; topic: string; handle: string; credit: string; ratio: number; out: string}): Promise<void> {
  const look = LOOKS[o.topic] ?? LOOKS.news;
  await withFootage(o.file, async ({serveUrl, name, browserExecutable}) => {
    const {renderMedia, selectComposition} = await import('@remotion/renderer');
    const inputProps = {file: name, start: o.edit.start, end: o.edit.end, title: o.edit.title, notes: o.edit.notes, subtitles: o.edit.subtitles ?? [], mute: !!o.edit.mute, credit: o.credit, ratio: o.ratio, section: look.name, handle: o.handle.replace(/^@/, ''), look, fonts: fontFaces()};
    const c = {serveUrl, id: 'clip', inputProps, browserExecutable, chromeMode: 'chrome-for-testing' as const, logLevel: 'error' as const, timeoutInMilliseconds: 90000};
    await renderMedia({...c, composition: await selectComposition(c), codec: 'h264', crf: 21, pixelFormat: 'yuv420p', colorSpace: 'bt709', audioCodec: 'aac', outputLocation: o.out, concurrency: Math.max(1, Math.min(6, availableParallelism() - 1))});
  });
}
