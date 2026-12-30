// Three cover ideas for one film. node engine/covers.mjs <raw photo dir> <episode.json> <out dir>
// Everything important stands between y 285 and 1635: that is what the 3:4 (and nearly all of what the 4:5) profile grid shows.
import {createRequire} from 'node:module';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
const {chromium} = createRequire(import.meta.url)('playwright');
const root = resolve(import.meta.dirname, '..'), [raw, ep, out] = process.argv.slice(2);
const uri = (f, t) => `data:${t};base64,${readFileSync(f).toString('base64')}`, img = (n) => uri(`${raw}/${n}.jpg`, 'image/jpeg');
const E = JSON.parse(readFileSync(ep, 'utf8')), R = E.legs.flatMap((l) => l.coords), P = E.stops.map((s) => s.coord);
const vf = (n, k = 'normal') => uri(`${root}/../../node_modules/@fontsource-variable/${n}/files/${n}-latin-wght-${k}.woff2`, 'font/woff2');
const face = `@font-face{font-family:P;src:url(${vf('playfair-display')});font-weight:400 900}@font-face{font-family:P;font-style:italic;src:url(${vf('playfair-display', 'italic')});font-weight:400 900}@font-face{font-family:I;src:url(${vf('inter')});font-weight:100 900}`;
/** the true shape of the walk, north up */
function route(w, h, line = 13, r = 34) {
  const k = Math.cos((R[0][1] * Math.PI) / 180), X = R.map((q) => q[0] * k), Y = R.map((q) => -q[1]), x0 = Math.min(...X), y0 = Math.min(...Y), s = Math.min(w / (Math.max(...X) - x0), h / (Math.max(...Y) - y0)), f = (q) => [(q[0] * k - x0) * s, (-q[1] - y0) * s];
  const d = R.map((q, i) => (i ? 'L' : 'M') + f(q).map((v) => v.toFixed(1)).join(' ')).join('');
  return `<svg width="${w}" height="${h}" style="overflow:visible;position:absolute;left:0;top:0"><path d="${d}" fill="none" stroke="#0b1322" stroke-width="${line + 12}" stroke-linejoin="round" stroke-linecap="round"/><path d="${d}" fill="none" stroke="#f4c15d" stroke-width="${line}" stroke-linejoin="round" stroke-linecap="round"/>${P.map((q, i) => { const [x, y] = f(q); return `<circle cx="${x}" cy="${y}" r="${i ? r : r * 1.25}" fill="${i ? '#f4c15d' : '#f5f1e8'}" stroke="#0b1322" stroke-width="7"/><text x="${x}" y="${y + r * 0.42}" text-anchor="middle" font-family="I" font-weight="700" font-size="${i ? r * 1.15 : r * 0.78}" fill="#0b1322">${i || 'Hbf'}</text>`; }).join('')}</svg>`;
}
const dots = `<svg width="560" height="24" style="display:block;margin:0 auto"><rect x="12" y="11" width="536" height="2.5" fill="#f4c15d"/>${P.map((_, i) => `<circle cx="${12 + (536 * i) / (P.length - 1)}" cy="12" r="${i ? 7 : 10}" fill="${i ? '#f4c15d' : '#f5f1e8'}"/>`).join('')}</svg>`;
const page = {
  'A-bold-city': `<div class="ph" style="background:url(${img('ph_view')}) 43% 100%/auto 100%;filter:contrast(1.06) saturate(1.08)"></div>
    <div class="ph" style="background:linear-gradient(180deg,rgba(11,19,34,.82) 0,rgba(11,19,34,.68) 660px,rgba(11,19,34,0) 960px,rgba(11,19,34,0) 1500px,rgba(11,19,34,.7) 1920px)"></div>
    <div class="c" style="top:318px"><div class="k">One day on foot</div><h1 style="font-size:176px;margin:14px 0 30px">Frankfurt</h1>${dots}<div class="s" style="margin-top:26px">7 stops · 52 minutes of walking</div></div>`,
  'B-golden-route': `<div class="ph" style="background:#0b1322"></div><div class="ph" style="top:930px;background:url(${img('ph_front')}) 52% 100%/auto 100%;filter:contrast(1.05) saturate(1.04)"></div>
    <div class="ph" style="background:linear-gradient(180deg,#0b1322 0,#0b1322 930px,rgba(11,19,34,0) 1240px,rgba(11,19,34,0) 1500px,rgba(11,19,34,.75) 1920px)"></div>
    <div class="c" style="top:306px"><h1 style="font-size:150px">Frankfurt</h1><div style="font:italic 500 62px/1.2 P;color:#f4c15d;margin-top:8px">in one day, from the station</div></div>
    <div style="position:absolute;left:170px;top:680px;width:740px;height:420px">${route(740, 420, 8, 24)}</div>`,
  'C-curiosity': `<div class="ph" style="right:50%;background:url(${img('ph_waold')}) 46% 0/auto 1560px no-repeat;filter:contrast(1.05)"></div><div class="ph" style="left:50%;background:url(${img('ph_wanew')}) 40% 0/auto 1600px no-repeat;filter:contrast(1.05) saturate(1.15)"></div>
    <div style="position:absolute;left:538px;width:4px;top:0;bottom:0;background:#f4c15d"></div>
    <div class="ph" style="background:linear-gradient(180deg,rgba(11,19,34,.45) 0,rgba(11,19,34,0) 420px,rgba(11,19,34,0) 860px,rgba(11,19,34,.9) 1200px,#0b1322 1480px)"></div>
    <div class="c" style="bottom:318px"><div class="k">Frankfurt in one day</div><h1 style="font-size:112px;line-height:1.1;margin:20px 0 30px">This old town<br><em>opened in 2018.</em></h1>${dots}</div>`,
};
const b = await chromium.launch(), p = await b.newPage({viewport: {width: 1080, height: 1920}, deviceScaleFactor: 1});
for (const [k, html] of Object.entries(page)) {
  await p.setContent(`<style>${face}.k{font:600 36px/1 I;letter-spacing:.2em;text-transform:uppercase;color:#f4c15d}.s{font:600 42px/1.2 I;color:#f5f1e8;text-shadow:0 1px 10px #0b1322}em{font-style:italic;font-weight:600;color:#f4c15d}*{margin:0;box-sizing:border-box}i{font-style:normal;display:block}body{width:1080px;height:1920px;overflow:hidden;position:relative;background:#0b1322;color:#f5f1e8;font-family:I}.ph{position:absolute;inset:0}.c{position:absolute;left:0;right:0;text-align:center;white-space:nowrap}h1{font:700 100px/1 P;letter-spacing:-.018em;text-shadow:0 3px 26px rgba(5,9,17,.55)}</style>${html}`);
  await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(250); await p.screenshot({path: `${out}/frankfurt-${k}.jpg`, type: 'jpeg', quality: 93});
}
await b.close();
