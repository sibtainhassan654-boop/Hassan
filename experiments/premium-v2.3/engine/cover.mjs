// THE Stationwalk cover, version 1. One locked design for every town: only the name, the photo and the two numbers change.
// node engine/cover.mjs <photo root> <out dir> [slug,slug]     towns: covers/towns.json, numbers: public/episodes/<slug>/episode.json
// Everything important stands between y 285 and 1590; the lower left corner of the 3:4 grid stays empty, Instagram writes the views there.
import {createRequire} from 'node:module';
import {existsSync, readFileSync} from 'node:fs';
import {resolve} from 'node:path';
const {chromium} = createRequire(import.meta.url)('playwright');
const root = resolve(import.meta.dirname, '..'), repo = resolve(root, '../..'), [photos, out, only] = process.argv.slice(2);
const uri = (f, t) => `data:${t};base64,${readFileSync(f).toString('base64')}`, vf = (n, k) => uri(`${repo}/node_modules/@fontsource-variable/${n}/files/${n}-latin-wght-${k}.woff2`, 'font/woff2');
const LOCK = {navy: '#0b1322', gold: '#f4c15d', white: '#f5f1e8', name: 172, day: 94, top: 306, line: 'in one day', dots: 8, pill: 1470};
const css = `@font-face{font-family:P;src:url(${vf('playfair-display', 'normal')});font-weight:400 900}@font-face{font-family:P;font-style:italic;src:url(${vf('playfair-display', 'italic')});font-weight:400 900}@font-face{font-family:I;src:url(${vf('inter', 'normal')});font-weight:100 900}
*{margin:0;box-sizing:border-box}body{width:1080px;height:1920px;position:relative;overflow:hidden;background:${LOCK.navy};color:${LOCK.white}}.f{position:absolute;inset:0}
.ph{position:absolute;left:0;width:1080px;background-repeat:no-repeat;filter:contrast(1.05) saturate(1.12)}
.t{position:absolute;left:0;right:0;top:${LOCK.top}px;text-align:center;white-space:nowrap;text-shadow:0 2px 8px rgba(5,9,17,.45),0 0 50px rgba(5,9,17,.5)}
h1{display:inline-block;font:700 ${LOCK.name}px/1 P;letter-spacing:-.02em}.d{font:italic 500 ${LOCK.day}px/1.1 P;color:${LOCK.gold};margin-top:4px}svg{display:block;margin:26px auto 0}
.p{position:absolute;left:0;right:0;top:${LOCK.pill}px;text-align:center}.p span{display:inline-block;padding:20px 44px 23px;border-radius:60px;background:rgba(11,19,34,.93);border:3px solid ${LOCK.gold};font:600 50px/1 I;letter-spacing:-.015em}.p b{color:${LOCK.gold};font-weight:700}`;
const b = await chromium.launch(), page = await b.newPage({viewport: {width: 1080, height: 1920}, deviceScaleFactor: 1});
for (const c of JSON.parse(readFileSync(`${root}/covers/towns.json`, 'utf8')).towns) {
  if (only && !only.split(',').includes(c.slug)) continue;
  const f = `${photos}/${c.photo.includes('/') ? c.photo.replace('/', '/raw/') : `v23dl/raw/${c.photo}`}.jpg`; if (!existsSync(f)) { console.log('no photo', c.slug); continue; }
  const t = JSON.parse(readFileSync(`${repo}/public/episodes/${c.slug}/episode.json`, 'utf8')).totals, L = 560, step = L / (LOCK.dots - 1);
  await page.setContent(`<style>${css}</style><div class="ph" id="ph" style="top:${c.top}px;height:${1920 - c.top}px;background-image:url(${uri(f, 'image/jpeg')});background-size:auto ${c.h}px;-webkit-mask-image:linear-gradient(180deg,transparent 0,#000 ${c.fade ?? 330}px)"></div>
    <div class="f" style="background:linear-gradient(180deg,rgba(11,19,34,.9) 0,rgba(11,19,34,.55) 560px,rgba(11,19,34,0) 860px,rgba(11,19,34,0) 1400px,rgba(11,19,34,.72) 1920px)"></div>
    <div class="t"><h1 id="n">${c.name}</h1><div class="d">${LOCK.line}</div><svg width="${L + 30}" height="30"><path d="M15 15H${L + 15}" stroke="${LOCK.gold}" stroke-width="4"/>${Array.from({length: LOCK.dots}, (_, i) => `<circle cx="${15 + i * step}" cy="15" r="${i ? 8 : 12}" fill="${i ? LOCK.gold : LOCK.white}"/>`).join('')}</svg></div>
    <div class="p"><span><b>${t.stops}</b> stops · <b>${t.walkMinutes}</b> min on foot</span></div>`);
  await page.evaluate(async ({x, h}) => { await document.fonts.ready; const e = document.getElementById('ph'), i = new Image(); i.src = e.style.backgroundImage.slice(5, -2); await i.decode(); const w = (i.width / i.height) * h; e.style.backgroundPosition = `${Math.min(0, Math.max(1080 - w, 540 - x * w))}px 0`; if (w < 1080) throw new Error('photo too narrow'); if (h < e.offsetHeight) throw new Error('photo ends too early'); const n = document.getElementById('n'); if (n.offsetWidth > 960) throw new Error('name too wide: ' + n.offsetWidth); }, c);
  await page.waitForTimeout(80); await page.screenshot({path: `${out}/${c.slug}.jpg`, type: 'jpeg', quality: 92});
}
await b.close();
