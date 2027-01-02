// Renders the finished film. npx tsx engine/render.ts <edit.json> <public dir> <out.mp4> [--still 0,1.5,3 --to dir] [--scale 0.5]
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import {existsSync, mkdirSync, readFileSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';

const [editFile, pub, out, ...rest] = process.argv.slice(2);
const opt = (k: string) => (rest.includes(k) ? rest[rest.indexOf(k) + 1] : undefined);
const exe = ['/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell'].find(existsSync) ?? null;
const t0 = Date.now(), inputProps = {edit: JSON.parse(readFileSync(editFile, 'utf8'))};
const serveUrl = await bundle({entryPoint: join(resolve(import.meta.dirname, '..'), 'src/index.tsx'), publicDir: resolve(pub), symlinkPublicDir: true} as never);
const common = {serveUrl, browserExecutable: exe, timeoutInMilliseconds: 120000, chromiumOptions: {gl: 'swangle' as const, enableMultiProcessOnLinux: true}};
const composition = await selectComposition({...common, id: opt('--id') ?? 'StationwalkV23', inputProps});
if (opt('--still')) {
  mkdirSync(opt('--to')!, {recursive: true});
  for (const s of opt('--still')!.split(',')) await renderStill({...common, composition, inputProps, frame: Math.min(composition.durationInFrames - 1, Math.round(Number(s) * composition.fps)), output: join(opt('--to')!, `${String(Math.round(Number(s) * 100)).padStart(5, '0')}.jpg`), imageFormat: 'jpeg', jpegQuality: 88, scale: Number(opt('--scale') ?? 0.5)});
} else {
  mkdirSync(dirname(out), {recursive: true}); let last = 0;
  await renderMedia({...common, composition, inputProps, codec: 'h264', videoBitrate: opt('--rate') ?? '14M', x264Preset: 'medium', pixelFormat: 'yuv420p', colorSpace: 'bt709', audioCodec: 'aac', audioBitrate: '256k', sampleRate: 48000, outputLocation: out, concurrency: Number(opt('--jobs') ?? 3), imageFormat: 'jpeg', jpegQuality: 94, scale: Number(opt('--scale') ?? 1),
    onProgress: ({progress}: {progress: number}) => { if (progress - last > 0.1) { last = progress; console.log(Math.round(progress * 100) + ' %', Math.round((Date.now() - t0) / 1000) + ' s'); } }} as never);
}
console.log('done', composition.durationInFrames, 'frames', Math.round((Date.now() - t0) / 1000), 's');
