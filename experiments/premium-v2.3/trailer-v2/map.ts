// The wide map of the channel trailer, made like engine/maps.ts of V2.2.
// npx tsx trailer-v2/map.ts <episode.json> <maps.json> <public dir> [--only id] [--still 0,0.5,1]
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import {createHash} from 'node:crypto';
import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join, resolve} from 'node:path';

const [ep, maps, pub, ...rest] = process.argv.slice(2);
const opt = (k: string) => (rest.includes(k) ? rest[rest.indexOf(k) + 1] : undefined);
const root = resolve(import.meta.dirname, '..');
const exe = ['/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell'].find(existsSync) ?? null;
const data = JSON.parse(readFileSync(ep, 'utf8')); delete data.narration;
const code = ['src/WideMap.tsx', 'src/theme.ts'].map((f) => readFileSync(join(root, f), 'utf8')).join('');
const out = join(pub, 'maps'); mkdirSync(out, {recursive: true});
const serveUrl = await bundle({entryPoint: join(root, 'src/index.tsx'), publicDir: resolve(pub, '..', 'mapdata'), symlinkPublicDir: true} as never);
const common = {serveUrl, browserExecutable: exe, chromiumOptions: {gl: (process.env.REMOTION_GL ?? 'swangle') as never, enableMultiProcessOnLinux: true}, timeoutInMilliseconds: 120000};
for (const shot of JSON.parse(readFileSync(maps, 'utf8')).shots) {
  if (opt('--only') && !opt('--only')!.split(',').includes(shot.id)) continue;
  const inputProps = {data, shot}, composition = await selectComposition({...common, id: 'WideMap', inputProps}), t = Date.now();
  if (opt('--still')) {
    for (const s of opt('--still')!.split(',')) await renderStill({...common, composition, inputProps, frame: Math.round(Number(s) * (composition.durationInFrames - 1)), output: join(out, `${shot.id}_${s}.jpg`), imageFormat: 'jpeg', scale: 0.5, onBrowserLog: (l: {text: string}) => { if (l.text.startsWith('PINS ')) writeFileSync(join(pub, '..', shot.id + '.pins.json'), l.text.slice(5)); }} as never);
    console.log(shot.id, 'stills', Math.round((Date.now() - t) / 1000), 's'); continue;
  }
  const file = join(out, shot.id + '.mp4'), key = createHash('sha1').update(JSON.stringify(shot) + code).digest('hex');
  if (existsSync(file) && existsSync(file + '.key') && readFileSync(file + '.key', 'utf8') === key) continue;
  await renderMedia({...common, composition, inputProps, codec: 'h264', crf: 12, x264Preset: 'veryfast', outputLocation: file, muted: true, concurrency: 2, imageFormat: 'jpeg', jpegQuality: 95, onBrowserLog: (l: {text: string}) => { if (l.text.startsWith('PINS ')) writeFileSync(join(pub, '..', shot.id + '.pins.json'), l.text.slice(5)); }} as never);
  writeFileSync(file + '.key', key); console.log(shot.id, composition.durationInFrames, 'frames in', Math.round((Date.now() - t) / 1000), 's');
}
