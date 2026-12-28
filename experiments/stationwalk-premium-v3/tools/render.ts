// npx tsx tools/render.ts <composition> <out.mp4> [--still 0,1.5 --to dir] [--size 1080] [--sound file in public] [--jobs 2]
import {bundle} from '@remotion/bundler'; import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import {existsSync, mkdirSync, writeFileSync} from 'node:fs'; import {join, resolve} from 'node:path';
const [id, out, ...rest] = process.argv.slice(2), opt = (k: string) => (rest.includes(k) ? rest[rest.indexOf(k) + 1] : undefined), root = resolve(import.meta.dirname, '..');
const exe = ['/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell'].find(existsSync) ?? null;
const inputProps = opt('--sound') ? {sound: opt('--sound')} : {}, serveUrl = await bundle({entryPoint: join(root, 'src/index.tsx'), publicDir: join(root, 'public'), symlinkPublicDir: true} as never);
const common = {serveUrl, browserExecutable: exe, timeoutInMilliseconds: 240000, chromiumOptions: {gl: 'swangle' as const, enableMultiProcessOnLinux: true}, onBrowserLog: (l: any) => { if (l.type === 'error') console.log(l.text.slice(0, 600)); }};
const composition = await selectComposition({...common, id, inputProps}), scale = Number(opt('--size') ?? 720) / 720; const t0 = Date.now();
if (opt('--still')) { mkdirSync(opt('--to')!, {recursive: true}); for (const s of opt('--still')!.split(',')) { const t = Date.now(); await renderStill({...common, composition, inputProps, scale, frame: Math.min(composition.durationInFrames - 1, Math.round(+s * 30)), output: join(opt('--to')!, `${id}-${String(Math.round(+s * 100)).padStart(4, '0')}.jpg`), imageFormat: 'jpeg', jpegQuality: 93}); console.log(s, 's', ((Date.now() - t) / 1000).toFixed(1), 's render'); } }
else { await renderMedia({...common, composition, inputProps, scale, codec: 'h264', crf: 17, x264Preset: 'medium', pixelFormat: 'yuv420p', colorSpace: 'bt709', imageFormat: 'jpeg', jpegQuality: 95, audioCodec: 'aac', audioBitrate: '256k', concurrency: Number(opt('--jobs') ?? 2), outputLocation: out} as never);
  const s = (Date.now() - t0) / 1000; console.log(JSON.stringify({id, frames: composition.durationInFrames, seconds: +s.toFixed(1), perFrame: +(s / composition.durationInFrames).toFixed(3)})); if (opt('--stats')) writeFileSync(opt('--stats')!, JSON.stringify({frames: composition.durationInFrames, seconds: s})); }
process.exit(0);
