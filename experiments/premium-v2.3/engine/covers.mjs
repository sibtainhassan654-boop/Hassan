// Three cover ideas for one film. node engine/covers.mjs <raw photo dir> <episode.json> <out dir>
// Everything important stands between y 285 and 1635: that is what the 3:4 (and nearly all of what the 4:5) profile grid shows.
import {createRequire} from 'node:module';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
const {chromium} = createRequire(import.meta.url)('playwright');
const root = resolve(import.meta.dirname, '..'), [raw, ep, out] = process.argv.slice(2);
const uri = (f, t) => `data:${t};base64,${readFileSync(f).toString('base64')}`, img = (n) => uri(`${raw}/${n}.jpg`, 'image/jpeg');
const E = JSON.parse(readFileSync(ep, 'utf8')), R = E.legs.flatMap((l) => l.coords), P = E.stops.map((s) => s.coord);
const face = [600, 700, 800].map((w) => `@font-face{font-family:B;font-weight:${w};src:url(${uri(`${root}/src/fonts/barlow-condensed-latin-${w}-normal.woff2`, 'font/woff2')})}`).join('');
/** the true shape of the walk, north up */
function route(w, h, line = 13, r = 34) {
  const k = Math.cos((R[0][1] * Math.PI) / 180), X = R.map((q) => q[0] * k), Y = R.map((q) => -q[1]), x0 = Math.min(...X), y0 = Math.min(...Y), s = Math.min(w / (Math.max(...X) - x0), h / (Math.max(...Y) - y0)), f = (q) => [(q[0] * k - x0) * s, (-q[1] - y0) * s];
  const d = R.map((q, i) => (i ? 'L' : 'M') + f(q).map((v) => v.toFixed(1)).join(' ')).join('');
  return `<svg width="${w}" height="${h}" style="overflow:visible;position:absolute;left:0;top:0"><path d="${d}" fill="none" stroke="#0b1322" stroke-width="${line + 12}" stroke-linejoin="round" stroke-linecap="round"/><path d="${d}" fill="none" stroke="#f4c15d" stroke-width="${line}" stroke-linejoin="round" stroke-linecap="round"/>${P.map((q, i) => { const [x, y] = f(q); return `<circle cx="${x}" cy="${y}" r="${i ? r : r * 1.25}" fill="${i ? '#f4c15d' : '#f5f1e8'}" stroke="#0b1322" stroke-width="7"/><text x="${x}" y="${y + r * 0.42}" text-anchor="middle" font-family="B" font-weight="800" font-size="${i ? r * 1.4 : r * 1.05}" fill="#0b1322">${i || 'Hbf'}</text>`; }).join('')}</svg>`;
}
const flap = (t, px, col) => `<div style="display:flex;justify-content:center;gap:5px">${[...t].map((x) => `<i style="width:${px * 0.56}px;height:${px * 1.14}px;font:800 ${px}px/${px * 1.11}px B;color:${col};background:linear-gradient(180deg,#1a2740 0 49%,#070d18 49% 51%,#131e33 51%);border-radius:6px;text-align:center">${x}</i>`).join('')}</div>`;
const page = {
  'A-bold-city': `<div class="ph" style="background:url(${img('ph_view')}) 43% 100%/auto 100%;filter:contrast(1.08) saturate(1.12)"></div>
    <div class="ph" style="background:linear-gradient(180deg,rgba(11,19,34,.72) 0,rgba(11,19,34,.35) 560px,rgba(11,19,34,0) 780px,rgba(11,19,34,0) 1560px,rgba(11,19,34,.85) 1920px)"></div>
    <div class="c" style="top:292px"><h1 style="font-size:252px">FRANKFURT</h1><div class="tag" style="font-size:150px;padding:6px 40px 16px;margin-top:4px">IN ONE DAY</div></div>
    <div class="c" style="bottom:300px"><div style="display:inline-block;background:rgba(11,19,34,.9);border-radius:12px;padding:10px 30px 16px;font:700 84px/1 B">7 STOPS <b>·</b> 52 MIN ON FOOT</div></div>`,
  'B-golden-route': `<div class="ph" style="background:#0b1322"></div><div class="ph" style="top:1010px;background:url(${img('ph_front')}) 52% 100%/auto 100%;filter:contrast(1.06) saturate(1.05)"></div>
    <div class="ph" style="background:linear-gradient(180deg,#0b1322 0,#0b1322 1010px,rgba(11,19,34,0) 1260px,rgba(11,19,34,0) 1500px,rgba(11,19,34,.8) 1920px)"></div>
    <div style="position:absolute;left:40px;right:40px;top:292px;padding:22px 0 24px;border-top:9px solid #f4c15d;background:#060b15;border-radius:14px">${flap('FRANKFURT', 184, '#f5f1e8')}<div style="height:14px"></div>${flap('7 STOPS ON FOOT', 116, '#f4c15d')}</div>
    <div style="position:absolute;left:150px;top:776px;width:800px;height:420px">${route(800, 420, 13, 27)}</div>
    <div class="c" style="bottom:300px"><div class="tag" style="font-size:92px;padding:6px 34px 14px">STARTS AT THE STATION</div></div>`,
  'C-curiosity': `<div class="ph" style="right:50%;background:url(${img('ph_waold')}) 46% 60%/auto 1620px;top:400px;height:1520px;filter:contrast(1.1)"></div><div class="ph" style="left:50%;background:url(${img('ph_wanew')}) 40% 60%/auto 1700px;top:400px;height:1520px;filter:contrast(1.08) saturate(1.25)"></div>
    <div style="position:absolute;left:534px;width:12px;top:400px;bottom:0;background:#f4c15d"></div>
    <div class="ph" style="background:linear-gradient(180deg,#0b1322 0,#0b1322 590px,rgba(11,19,34,0) 680px,rgba(11,19,34,0) 1560px,rgba(11,19,34,.9) 1920px)"></div>
    <div class="c" style="top:290px"><div style="font:800 176px/.9 B;color:#f4c15d">FRANKFURT</div><h1 style="font-size:140px;margin-top:14px">THIS OLD TOWN</h1></div>
    <div class="c" style="bottom:296px"><div class="tag" style="font-size:158px;padding:0 34px 18px">OPENED IN 2018</div></div>`,
};
const b = await chromium.launch(), p = await b.newPage({viewport: {width: 1080, height: 1920}, deviceScaleFactor: 1});
for (const [k, html] of Object.entries(page)) {
  await p.setContent(`<style>${face}*{margin:0;box-sizing:border-box}i{font-style:normal;display:block}body{width:1080px;height:1920px;overflow:hidden;position:relative;background:#0b1322;color:#f5f1e8;font-family:B}.ph{position:absolute;inset:0}.c{position:absolute;left:0;right:0;text-align:center;white-space:nowrap}h1{font-weight:800;line-height:.88;letter-spacing:-.012em;text-shadow:0 5px 16px rgba(5,9,17,.75)}b{color:#f4c15d}.tag{display:inline-block;background:#f4c15d;color:#0b1322;font-weight:800;line-height:1;border-radius:12px;box-shadow:0 8px 30px rgba(5,9,17,.4)}</style>${html}`);
  await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(250); await p.screenshot({path: `${out}/frankfurt-${k}.jpg`, type: 'jpeg', quality: 93});
}
await b.close();
