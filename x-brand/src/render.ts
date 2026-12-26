// Turns pages into PNG files with a browser that is already on the computer (Edge or Chrome on Windows). Free, no internet needed.
import {existsSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {chromium, type Browser} from 'playwright-core';
import type {Aspect} from './db.ts';
import {SIZE} from './templates.ts';

export function browserPath(): string | null {
  const win = [process.env['ProgramFiles(x86)'], process.env.ProgramFiles, process.env.LOCALAPPDATA].filter(Boolean).flatMap((d) => [join(d!, 'Microsoft/Edge/Application/msedge.exe'), join(d!, 'Google/Chrome/Application/chrome.exe')]);
  const all = [process.env.XBRAND_BROWSER, ...win, '/opt/pw-browsers/chromium', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'];
  return all.find((f): f is string => !!f && existsSync(f)) ?? null;
}
let open: Promise<Browser> | undefined;
async function browser(): Promise<Browser> {
  const executablePath = browserPath();
  if (!executablePath) throw new Error('No browser found. Install Microsoft Edge or Google Chrome, or set XBRAND_BROWSER in .env.');
  return (open ??= chromium.launch({executablePath, args: process.getuid?.() === 0 ? ['--no-sandbox'] : []}));
}
export async function closeBrowser() { const b = open; open = undefined; await (await b)?.close(); }

export async function screenshot(html: string, aspect: Aspect, file: string): Promise<void> {
  const [width, height] = SIZE[aspect];
  const page = await (await browser()).newPage({viewport: {width, height}, deviceScaleFactor: aspect === '16:9' ? 1.25 : 1.5});
  try {
    // the pages carry everything inside them, so nothing may be loaded from outside
    await page.route('**/*', (r) => (/^(data|about|blob):/.test(r.request().url()) ? r.continue() : r.abort()));
    await page.setContent(html, {waitUntil: 'load'});
    const problems = await page.waitForFunction('window.__done', null, {timeout: 20000}).then((h) => h.jsonValue()) as string[];
    if (problems.length) throw new Error(problems.join(', '));
    writeFileSync(file, await page.screenshot({type: 'png'}));
  } finally { await page.close(); }
}
/** Same picture, small enough for X (5 MB per image) */
export async function shrink(bytes: Buffer, mime: string, maxBytes: number): Promise<Buffer> {
  const page = await (await browser()).newPage();
  try {
    for (const quality of [0.92, 0.85, 0.75]) {
      const out = Buffer.from(await page.evaluate(async ([src, q]) => { const i = new Image(); i.src = src as string; await i.decode(); const c = document.createElement('canvas'); c.width = i.naturalWidth; c.height = i.naturalHeight; c.getContext('2d')!.drawImage(i, 0, 0); return c.toDataURL('image/jpeg', q as number).split(',')[1]; }, [`data:${mime};base64,${bytes.toString('base64')}`, quality] as const), 'base64');
      if (out.length <= maxBytes) return out;
    }
  } finally { await page.close(); }
  throw new Error('the picture is too large for X');
}

/** A small copy for the read-only dashboard file */
export async function thumbnail(bytes: Buffer, width: number): Promise<string> {
  const mime = bytes[0] === 0x89 ? 'image/png' : bytes[0] === 0xff ? 'image/jpeg' : 'image/webp';
  const page = await (await browser()).newPage();
  try {
    return await page.evaluate(async ([src, w]) => { const i = new Image(); i.src = src as string; await i.decode(); const k = Math.min(1, (w as number) / i.naturalWidth), c = document.createElement('canvas'); c.width = Math.round(i.naturalWidth * k); c.height = Math.round(i.naturalHeight * k); c.getContext('2d')!.drawImage(i, 0, 0, c.width, c.height); return c.toDataURL('image/jpeg', 0.84); }, [`data:${mime};base64,${bytes.toString('base64')}`, width] as const);
  } finally { await page.close(); }
}
