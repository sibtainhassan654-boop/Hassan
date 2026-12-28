// Covers for the three platforms: one real photo of the town, one promise, the route line.
// node engine/covers.mjs <town>   reads destinations/<town>/post.json, writes covers/<town>-<platform>.jpg (1080x1920)
// Text stays between y 240 and 1680: Instagram and TikTok cut the profile picture to 3:4.
import {createRequire} from 'node:module';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
const {chromium} = createRequire(import.meta.url)('playwright');
const root = resolve(import.meta.dirname, '..'), town = process.argv[2], P = JSON.parse(readFileSync(`${root}/destinations/${town}/post.json`, 'utf8'));
const uri = (f, t) => `data:${t};base64,${readFileSync(f).toString('base64')}`, font = (n) => uri(`${root}/../../node_modules/@fontsource-variable/${n}/files/${n}-latin-wght-normal.woff2`, 'font/woff2');
const b = await chromium.launch(), page = await b.newPage({viewport: {width: 1080, height: 1920}, deviceScaleFactor: 1});
for (const [k, p] of Object.entries(P.platforms)) {
  const c = p.cover, dots = Array.from({length: P.stops + 1}, (_, i) => `<circle cx="${10 + (700 * i) / P.stops}" cy="14" r="${i === 0 || i === P.stops ? 11 : 7}"/>`).join('');
  await page.setContent(`<style>
    @font-face{font-family:P;src:url(${font('playfair-display')});font-weight:400 900} @font-face{font-family:I;src:url(${font('inter')});font-weight:100 900}
    *{margin:0;box-sizing:border-box} body{width:1080px;height:1920px;overflow:hidden;background:#0b1322;position:relative}
    .ph{position:absolute;inset:0;background:url(${uri(`${root}/.work/${town}/raw/${c.photo}.jpg`, 'image/jpeg')});background-size:${c.size};background-position:${c.pos};filter:${c.filter ?? 'contrast(1.05) saturate(1.06)'}}
    .sh{position:absolute;inset:0;background:linear-gradient(180deg,rgba(11,19,34,.35) 0,rgba(11,19,34,0) 420px,rgba(11,19,34,0) 820px,rgba(11,19,34,.80) 1230px,rgba(11,19,34,.95) 1500px,#0b1322 1920px)}
    .t{position:absolute;left:84px;right:84px;bottom:290px;color:#f5f1e8}
    .e{font:700 40px I;letter-spacing:.14em;color:#f2b84b;margin-bottom:22px;text-transform:uppercase}
    h1{font:800 ${c.px ?? 150}px/1.0 P;letter-spacing:-.02em;text-shadow:0 4px 30px rgba(11,19,34,.7)} h1 b{color:#f2b84b;font-weight:800}
    svg{display:block;margin:38px 0 22px} .s{font:600 42px I;color:rgba(245,241,232,.92)}
  </style><div class="ph"></div><div class="sh"></div><div class="t"><div class="e">${P.town} · Germany</div><h1>${c.title}</h1>
  <svg width="720" height="28" fill="#f2b84b"><rect x="10" y="12" width="700" height="4"/>${dots}</svg><div class="s">${c.sub}</div></div>`);
  await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(200);
  await page.screenshot({path: `${root}/covers/${town}-${k}.jpg`, type: 'jpeg', quality: 93}); console.log(town, k);
}
await b.close();
