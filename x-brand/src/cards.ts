// Draws the image posts as 1600×900 PNG files. Pure text design: no photos, no AI-made scenes, nothing that pretends to be a real picture.
import {mkdirSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {Resvg} from '@resvg/resvg-js';
import {DATA, ROOT} from './config.ts';
import type {Card} from './db.ts';

const FONTS = ['Inter-Regular.otf', 'Inter-SemiBold.otf', 'Inter-Bold.otf'].map((f) => join(ROOT, 'assets', 'fonts', f));
const font = {fontFiles: FONTS, loadSystemFonts: false, defaultFontFamily: 'Inter'};
const LOOK: Record<string, string> = {ai: '#7cc4ff', tools: '#8be0c4', germany: '#ffd166', travel: '#ffa07a', growth: '#c9b6ff', ideas: '#f7b2d0', work: '#b8e986'};
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const tag = (s: string, x: number, y: number, size: number, weight: number, fill: string) => `<text x="${x}" y="${y}" font-family="Inter" font-size="${size}" font-weight="${weight}" fill="${fill}">${esc(s)}</text>`;

const cache = new Map<string, number>();
function width(s: string, size: number, weight: number): number {
  const k = `${weight}|${s}`;
  if (!cache.has(k)) cache.set(k, new Resvg(`<svg xmlns="http://www.w3.org/2000/svg" width="9000" height="200">${tag(s, 0, 120, 100, weight, '#000')}</svg>`, {font}).getBBox()?.width ?? 0);
  return cache.get(k)! * size / 100;
}
function wrap(s: string, max: number, size: number, weight: number): string[] {
  const lines: string[] = [];
  for (const w of s.split(/\s+/)) {
    const t = lines.length ? `${lines.at(-1)} ${w}` : w;
    if (lines.length && width(t, size, weight) <= max) lines[lines.length - 1] = t; else lines.push(w);
  }
  return lines;
}
/** Largest size at which the text fits the box */
function fit(s: string, max: number, height: number, sizes: number[], weight: number, gap = 1.18) {
  for (const size of sizes) {
    const lines = wrap(s, max, size, weight);
    if (lines.length * size * gap <= height && lines.every((l) => width(l, size, weight) <= max)) return {size, lines, height: lines.length * size * gap};
  }
  throw new Error(`the text does not fit on the image: "${s.slice(0, 50)}"`);
}

export function cardSvg(card: Card, topic: string, handle: string): string {
  const accent = LOOK[topic] ?? '#7cc4ff';
  const [L, W] = [120, 1360];
  const out: string[] = [];
  const block = (s: string, y: number, height: number, sizes: number[], weight: number, fill: string, gap = 1.18) => {
    const f = fit(s, W, height, sizes, weight, gap);
    f.lines.forEach((l, i) => out.push(tag(l, L, y + f.size * 0.92 + i * f.size * gap, f.size, weight, fill)));
    return y + f.height;
  };
  if (card.kind === 'stat') {
    if (!card.big) throw new Error('a stat image needs "big"');
    let y = block(card.title, 120, 120, [46, 42, 38], 600, '#c3ccd8');
    y = block(card.big, y + 50, 260, [230, 200, 170, 140, 110, 90], 700, accent, 1.1);
    if (card.body) block(card.body, y + 40, 780 - y - 40, [52, 46, 42, 38], 400, '#f4f6f9', 1.32);
  } else if (card.kind === 'list') {
    const items = card.items ?? [];
    if (items.length < 2 || items.length > 5) throw new Error('a list image needs 2 to 5 items');
    let y = block(card.title, 110, 170, [68, 60, 54], 700, '#f4f6f9') + 45;
    const step = (790 - y) / items.length;
    items.forEach((it, i) => {
      const f = fit(it, W - 90, step - 14, [44, 40, 36, 33, 30], 400, 1.25);
      out.push(String(card.ordered) === 'false' ? `<rect x="${L}" y="${y + f.size * 0.36}" width="${f.size * 0.42}" height="${f.size * 0.42}" rx="4" fill="${accent}"/>` : tag(String(i + 1), L, y + f.size * 0.92, f.size, 700, accent));
      f.lines.forEach((l, j) => out.push(tag(l, L + 90, y + f.size * 0.92 + j * f.size * 1.25, f.size, 400, '#f4f6f9')));
      y += step;
    });
  } else {
    const y = block(card.title, 150, 380, [96, 86, 76, 66, 58], 700, '#f4f6f9', 1.14);
    if (card.body) block(card.body, y + 45, 780 - y - 45, [46, 42, 38, 34], 400, '#c3ccd8', 1.35);
  }
  const foot = [card.source ? `Source: ${card.source}` : '', handle ? `@${handle.replace(/^@/, '')}` : ''];
  if (width(foot[0], 26, 400) > 1050) throw new Error('the source line on the image is too long');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900"><rect width="1600" height="900" fill="#10151d"/>
${out.join('\n')}
${tag(foot[0], L, 846, 26, 400, '#8d99a8')}${foot[1] ? tag(foot[1], 1480 - width(foot[1], 26, 600), 846, 26, 600, '#c3ccd8') : ''}</svg>`;
}
export function drawCard(card: Card, topic: string, handle: string, id: number | string): string {
  const dir = join(DATA, 'images');
  mkdirSync(dir, {recursive: true});
  const file = join(dir, `post-${id}.png`);
  writeFileSync(file, new Resvg(cardSvg(card, topic, handle), {font}).render().asPng());
  return file;
}
