// The look of the account: like pages of one magazine. Every page has a spine with the section name and the handle.
// Two typefaces: Gloock for culture, Archivo (narrow and heavy) for tech and politics. Every section has its own colours.
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {ROOT} from './config.ts';
import type {Aspect} from './db.ts';

export const SIZE: Record<Aspect, [number, number]> = {'16:9': [1600, 900], '4:5': [1080, 1350], '1:1': [1080, 1080]};
interface Look {name: string; bg: string; ink: string; accent: string; second: string; spine: string; spineInk: string; display: 'gloock' | 'archivo'}
export const LOOKS: Record<string, Look> = {
  ai: {name: 'AI and technology', bg: '#e6ebe4', ink: '#10211b', accent: '#00684a', second: '#c9d5c8', spine: '#10211b', spineInk: '#e6ebe4', display: 'archivo'},
  film: {name: 'Film', bg: '#16120f', ink: '#f2e7d6', accent: '#e8963a', second: '#33291f', spine: '#e8963a', spineInk: '#16120f', display: 'gloock'},
  politics: {name: 'World affairs', bg: '#e2e7ed', ink: '#14233a', accent: '#b8291d', second: '#c9d2dd', spine: '#b8291d', spineInk: '#ffffff', display: 'archivo'},
  germany: {name: 'Germany', bg: '#f2c230', ink: '#17140d', accent: '#8f1d12', second: '#dfae1c', spine: '#17140d', spineInk: '#f2c230', display: 'gloock'},
  news: {name: 'Commentary', bg: '#f3f0e8', ink: '#15171c', accent: '#0a5cab', second: '#dedacd', spine: '#0a5cab', spineInk: '#ffffff', display: 'archivo'},
  sport: {name: 'Sport', bg: '#cfe64a', ink: '#142012', accent: '#0c5a35', second: '#bad03a', spine: '#0c5a35', spineInk: '#ffffff', display: 'archivo'},
  growth: {name: 'Getting better', bg: '#46203a', ink: '#f8e8df', accent: '#f5a184', second: '#5e3150', spine: '#f5a184', spineInk: '#46203a', display: 'gloock'},
  facts: {name: 'Good to know', bg: '#1d3b8b', ink: '#f5f2e8', accent: '#ffcb52', second: '#2d4da3', spine: '#ffcb52', spineInk: '#1d3b8b', display: 'gloock'},
};
const esc = (s: unknown) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const need = (d: Record<string, any>, ...keys: string[]) => { for (const k of keys) if (d[k] === undefined || d[k] === '' || (Array.isArray(d[k]) && !d[k].length)) throw new Error(`the graphic needs "${k}"`); };
const between = (list: unknown, name: string, min: number, max: number): any[] => { if (!Array.isArray(list) || list.length < min || list.length > max) throw new Error(`"${name}" needs ${min} to ${max} entries`); return list; };
const HEX = /^#[0-9a-f]{6}$/i;
const light = (hex: string) => { const [r, g, b] = [1, 3, 5].map((i) => { const v = parseInt(hex.slice(i, i + 2), 16) / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
const on = (hex: string) => (light(hex) > 0.3 ? '#14110f' : '#f7f1e7');

let fontCss: string;
export function fontFaces(): string {
  const f = (p: string) => readFileSync(join(ROOT, 'node_modules', p)).toString('base64');
  return (fontCss ??= `@font-face{font-family:Gloock;src:url(data:font/woff2;base64,${f('@fontsource/gloock/files/gloock-latin-400-normal.woff2')})}
@font-face{font-family:Gloock;src:url(data:font/woff2;base64,${f('@fontsource/gloock/files/gloock-latin-ext-400-normal.woff2')});unicode-range:U+0100-02BA,U+1E00-1EFF}
@font-face{font-family:Archivo;font-weight:100 900;font-stretch:62% 125%;src:url(data:font/woff2;base64,${f('@fontsource-variable/archivo/files/archivo-latin-standard-normal.woff2')})}
@font-face{font-family:Archivo;font-weight:100 900;font-stretch:62% 125%;src:url(data:font/woff2;base64,${f('@fontsource-variable/archivo/files/archivo-latin-ext-standard-normal.woff2')});unicode-range:U+0100-02BA,U+1E00-1EFF}`);
}

// ---- drawings for film craft. Simple top views and side views, drawn for this account.
const person = (x: number, y: number, s = 1, fill = 'var(--ink)') => `<g transform="translate(${x} ${y}) scale(${s})" fill="${fill}"><circle cy="-62" r="24"/><path d="M-36 40v-32a36 36 0 0 1 72 0v32z"/></g>`;
const camera = (x: number, y: number, angle: number, s = 1) => `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${s})" fill="var(--accent)"><rect x="-42" y="-24" width="60" height="48" rx="6"/><path d="M18 -11l26 -14v50l-26 -14z"/></g>`;
const label = (x: number, y: number, t: string, a = 'middle', c = 'var(--ink)', size = 27) => `<text x="${x}" y="${y}" text-anchor="${a}" fill="${c}" font-size="${size}" font-weight="600">${esc(t)}</text>`;
const DIAGRAMS: Record<string, () => string> = {
  'three-point': () => `<svg viewBox="0 0 900 620">
<path d="M160 455L418 252L482 338Z" fill="#ffd9a0" opacity=".55"/><path d="M745 455L418 338L482 252Z" fill="#8fc3c4" opacity=".3"/><path d="M668 70L412 262L488 318Z" fill="#ffffff" opacity=".3"/>
<circle cx="450" cy="290" r="46" fill="var(--ink)"/><path d="M438 334h24l-12 20z" fill="var(--ink)"/>
<circle cx="160" cy="465" r="34" fill="#ffd9a0"/><circle cx="750" cy="465" r="26" fill="#8fc3c4"/><circle cx="674" cy="62" r="24" fill="#ffffff"/>${camera(450, 540, -90)}
${label(160, 535, 'Key: shapes the face')}${label(750, 535, 'Fill: softens shadows')}${label(634, 58, 'Back: lifts the person', 'end')}${label(634, 92, 'off the background', 'end')}${label(450, 612, 'Camera')}</svg>`,
  angles: () => `<svg viewBox="0 60 900 500">${([[150, 'Low', 'power, threat', 348, -28], [450, 'Eye level', 'equal, neutral', 262, 0], [750, 'High', 'small, vulnerable', 128, 45]] as const).map(([x, a, b, y, r]) => { const cx = x - 84, px = x + 66, k = Math.hypot(px - cx, 262 - y); return `<g>${person(px, 330, 1.1)}<path d="M${cx + (px - cx) * (44 / k)} ${y + (262 - y) * (44 / k)}L${px - (px - cx) * (34 / k)} ${262 - (262 - y) * (34 / k)}" stroke="var(--accent)" stroke-width="4" stroke-dasharray="2 11" stroke-linecap="round"/>${camera(cx, y, r, .85)}${label(x, 462, a, 'middle', 'var(--ink)', 38)}${label(x, 504, b, 'middle', 'var(--accent)', 29)}</g>`; }).join('')}<path d="M20 376h860" stroke="var(--ink)" stroke-width="3" opacity=".5"/></svg>`,
  lenses: () => { const cone = (cy: number, half: number, c: string) => { const h = Math.tan((half * Math.PI) / 180) * 560; return `<path d="M170 ${cy}L730 ${cy - h}V${cy + h}Z" fill="${c}" opacity=".5"/>`; };
    // horizontal angle of view on full frame (36 mm): 24 mm = 73.7°, 85 mm = 23.9°
    return `<svg viewBox="0 0 900 620"><clipPath id="a"><rect width="900" height="290"/></clipPath><clipPath id="b"><rect y="320" width="900" height="290"/></clipPath><g clip-path="url(#a)">${cone(145, 36.9, '#e8963a')}</g><g clip-path="url(#b)">${cone(465, 11.95, '#33908f')}</g>${camera(130, 145, 0, .95)}${camera(130, 465, 0, .95)}${person(330, 165, .75)}${person(620, 490, .75)}<path d="M0 305h900" stroke="var(--ink)" stroke-width="2" opacity=".35"/>${label(752, 130, '24 mm', 'start', 'var(--ink)', 38)}${label(752, 170, '74° wide', 'start')}${label(752, 450, '85 mm', 'start', 'var(--ink)', 38)}${label(752, 490, '24° wide', 'start')}</svg>`; },
  ratios: () => { const box = (w: number, y: number, h: number, n: string, t: string) => `<rect x="0" y="${y}" width="${w}" height="${h}" fill="none" stroke="var(--accent)" stroke-width="5"/><text x="26" y="${y + 58}" font-family="Gloock" font-size="50" fill="var(--ink)">${n}</text><text x="26" y="${y + 96}" font-size="26" fill="var(--ink)" opacity=".85">${t}</text>`;
    return `<svg viewBox="-3 -3 906 626">${box(243, 0, 183, '1.33', 'Classic')}${box(389, 207, 210, '1.85', 'Widescreen')}${box(430, 440, 180, '2.39', 'Anamorphic scope')}<g transform="translate(480 0)">${label(0, 40, 'Tall frame: faces and', 'start')}${label(0, 76, 'bodies fill the space', 'start')}${label(0, 270, 'The everyday cinema', 'start')}${label(0, 306, 'format', 'start')}${label(0, 500, 'Landscapes, groups,', 'start')}${label(0, 536, 'loneliness', 'start')}</g></svg>`; },
};
export const DIAGRAM_NAMES = Object.keys(DIAGRAMS);

type T = (d: Record<string, any>, a: Aspect) => string;
const head = (t: string, max: number, cls = '') => `<h1 class="${cls}" data-fit="${max}">${esc(t)}</h1>`;
const TEMPLATES: Record<string, {about: string; draw: T}> = {
  stat: {about: 'one big number', draw: (d) => { need(d, 'title', 'big'); return `<p class="lead" data-fit="50">${esc(d.title)}</p><div class="big" data-fit="330" data-one>${esc(d.big)}</div>${d.body ? `<p class="body" data-fit="48">${esc(d.body)}</p>` : ''}`; }},
  list: {about: '2 to 6 short points or steps', draw: (d) => { need(d, 'title'); const n = String(d.ordered) !== 'false'; return `${head(d.title, 92)}<${n ? 'ol' : 'ul'} class="list">${between(d.items, 'items', 2, 6).map((x, i) => `<li><b>${n ? i + 1 : ''}</b><span data-fit="44">${esc(x)}</span></li>`).join('')}</${n ? 'ol' : 'ul'}>`; }},
  idea: {about: 'one strong sentence with a short explanation', draw: (d) => { need(d, 'title'); return `<div class="mid">${head(d.title, 150)}</div>${d.body ? `<p class="body" data-fit="44">${esc(d.body)}</p>` : ''}`; }},
  poster: {about: 'typographic poster, up to 12 words', draw: (d) => { need(d, 'title'); return `<div class="mid">${head(d.title, 260, 'huge')}</div>${d.body ? `<p class="body" data-fit="40">${esc(d.body)}</p>` : ''}`; }},
  compare: {about: 'two things side by side, 2 to 5 rows', draw: (d) => { need(d, 'title'); const c = between(d.cols, 'cols', 2, 2); return `${head(d.title, 84)}<div class="cmp"><i></i><b data-fit="46">${esc(c[0])}</b><b class="two" data-fit="46">${esc(c[1])}</b>${between(d.rows, 'rows', 2, 5).map((r) => `<em data-fit="30">${esc(r.label)}</em><span data-fit="36">${esc(r.a)}</span><span class="two" data-fit="36">${esc(r.b)}</span>`).join('')}</div>`; }},
  timeline: {about: '3 to 7 dated events', draw: (d) => { need(d, 'title'); return `${head(d.title, 84)}<ol class="time">${between(d.events, 'events', 3, 7).map((e) => `<li><b data-fit="48" data-one>${esc(e.when)}</b><span data-fit="36">${esc(e.text)}</span></li>`).join('')}</ol>`; }},
  bars: {about: '2 to 6 values, negative ones allowed', draw: (d) => { need(d, 'title'); const b = between(d.bars, 'bars', 2, 6); if (b.some((x) => typeof x.value !== 'number')) throw new Error('every bar needs a number'); const lo = Math.min(0, ...b.map((x) => x.value)), hi = Math.max(0, ...b.map((x) => x.value)), w = hi - lo || 1; return `${head(d.title, 80)}<div class="bars">${b.map((x) => `<div><span data-fit="36">${esc(x.label)}</span><p><i style="left:${(((Math.min(0, x.value) - lo) / w) * 100).toFixed(2)}%;width:${((Math.abs(x.value) / w) * 100).toFixed(2)}%" class="${x.strong ? 'strong' : ''}"></i></p><b data-one data-fit="52">${esc(x.show ?? x.value)}</b></div>`).join('')}</div>${d.body ? `<p class="body" data-fit="36">${esc(d.body)}</p>` : ''}`; }},
  palette: {about: '3 to 6 colours with their job in the picture', draw: (d) => { need(d, 'title'); const c = between(d.colors, 'colors', 3, 6); if (c.some((x) => !HEX.test(x.hex))) throw new Error('a colour is not written like #1a2b3c'); return `<div class="row">${head(d.title, 84)}${d.body ? `<p class="body" data-fit="34">${esc(d.body)}</p>` : ''}</div><div class="pal">${c.map((x) => `<div style="background:${x.hex};color:${on(x.hex)};flex:${Number(x.weight) || 1}"><b data-fit="38">${esc(x.name)}</b><span data-fit="28">${esc(x.use)}</span><em>${esc(x.hex)}</em></div>`).join('')}</div>`; }},
  camera: {about: `film craft drawing: ${DIAGRAM_NAMES.join(', ')}`, draw: (d) => { need(d, 'title', 'diagram'); if (!Object.hasOwn(DIAGRAMS, d.diagram)) throw new Error(`unknown drawing "${d.diagram}"`); return `<div class="cam"><div>${head(d.title, 92)}${d.body ? `<p class="body" data-fit="36">${esc(d.body)}</p>` : ''}</div>${DIAGRAMS[d.diagram]()}</div>`; }},
};
export const TEMPLATE_INFO = Object.fromEntries(Object.entries(TEMPLATES).map(([k, v]) => [k, v.about]));

const CSS = `*{box-sizing:border-box;margin:0;padding:0}html,body{height:100%}
body{font-family:Archivo;font-weight:450;background:var(--bg);color:var(--ink);display:grid;grid-template-columns:var(--sp) minmax(0,1fr);font-feature-settings:"lnum";-webkit-font-smoothing:antialiased}
.spine{background:var(--spine);color:var(--spineInk);writing-mode:vertical-rl;transform:rotate(180deg);display:flex;justify-content:space-between;align-items:center;padding:40px 0;font-size:25px;font-weight:650}
main{display:flex;flex-direction:column;height:100vh;padding:var(--pad);gap:var(--gap);min-width:0}
h1{font-weight:400;line-height:1.04;text-wrap:balance;letter-spacing:-.008em}
.gloock h1,.gloock .big{font-family:Gloock}.archivo h1,.archivo .big{font-weight:800;font-stretch:76%;line-height:.98;letter-spacing:-.012em}
.lead{font-weight:600;line-height:1.2}.big{color:var(--accent);line-height:.95;white-space:nowrap;margin:auto 0;font-weight:400;padding-bottom:.04em}
.body{line-height:1.36;text-wrap:pretty}.mid{flex:1;display:flex;align-items:center;min-height:0}
.huge{line-height:.94}.archivo .huge{font-stretch:66%;font-weight:900}
.src{margin-top:auto;font-size:23px;opacity:.78}
.list{list-style:none;flex:1;display:flex;flex-direction:column;justify-content:space-evenly;min-height:0}.list li{display:grid;grid-template-columns:78px minmax(0,1fr);align-items:baseline;line-height:1.24;border-top:3px solid var(--second);padding-top:18px}.list b{font-size:44px;color:var(--accent);font-weight:800}
ul.list li{grid-template-columns:minmax(0,1fr)}ul.list b{display:none}
.cmp{flex:1;display:grid;grid-template-columns:minmax(0,.62fr) repeat(2,minmax(0,1fr));gap:0;min-height:0;align-content:stretch}.cmp>*{padding:16px 22px;display:flex;align-items:center;line-height:1.22;border-top:3px solid var(--second)}.cmp>i,.cmp>b{border:0}.cmp>b{font-weight:800;font-stretch:80%}.cmp em{font-style:normal;font-weight:600;opacity:.8;padding-left:0}.cmp .two{background:var(--second)}.cmp b{color:var(--accent)}
.time{list-style:none;flex:1;display:flex;flex-direction:column;justify-content:space-between;min-height:0}.time li{display:grid;grid-template-columns:var(--when) minmax(0,1fr);gap:26px;align-items:center;line-height:1.22;flex:1;border-top:3px solid var(--second)}.time b{color:var(--accent);font-weight:800;font-stretch:80%;white-space:nowrap}
.bars{flex:1;display:flex;flex-direction:column;justify-content:space-evenly}.bars>div{display:grid;grid-template-columns:minmax(0,1fr) max-content;gap:10px 24px;align-items:end;line-height:1.2}.bars p{grid-column:1/-1;position:relative;height:46px;background:var(--second)}.bars i{position:absolute;top:0;bottom:0;background:var(--ink)}.bars i.strong{background:var(--accent)}.bars b{font-weight:800;font-stretch:80%}
.pal{flex:1;display:flex;min-height:0;margin:0 calc(-1*var(--pad)) calc(-1*var(--pad)) calc(-1*var(--pad))}.pal div{display:flex;flex-direction:column;gap:10px;padding:26px 24px 30px;min-width:0;line-height:1.24}.pal b{font-weight:750}.pal em{margin-top:auto;font-style:normal;font-size:24px;opacity:.85}
.row{display:grid;grid-template-columns:1.1fr 1fr;gap:48px;align-items:end}.cam{flex:1;display:grid;grid-template-columns:.8fr 1.2fr;gap:56px;align-items:center;min-height:0}.cam h1{margin-bottom:26px}.cam svg,.tall .cam svg{width:100%;font-family:Archivo}
.tall .row,.tall .cam{grid-template-columns:minmax(0,1fr)}.tall .row{gap:20px}.tall .pal{flex-direction:column}.tall .pal div{padding:18px var(--pad);flex-direction:row;flex-wrap:wrap;align-items:center;column-gap:24px;row-gap:2px}.tall .pal b{flex:0 0 280px}.tall .pal span{flex:1}.tall .pal em{margin:0}
.pic{position:relative;overflow:hidden;background:#000}.pic img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.framed main{padding:0;gap:0}.framed .pic{flex:1}.cap{padding:22px 34px 24px;display:flex;justify-content:space-between;gap:30px;align-items:baseline;font-size:27px;line-height:1.28}.cap b{font-weight:700}.cap span{font-size:23px;opacity:.8;text-align:right;max-width:46%}`;

/** Shrinks each text until it fits and reports everything that still does not */
const FIT = `(async()=>{await document.fonts.ready;const m=document.querySelector('main'),out=[];
const over=()=>{const r=m.getBoundingClientRect();for(const e of m.querySelectorAll('*')){if(e.closest('svg'))continue;const b=e.getBoundingClientRect();if(e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).display!=='inline'||b.right>r.right+1||b.bottom>r.bottom+1||b.top<r.top-1)return e}
for(const p of m.querySelectorAll('.mid,.pal div,.cmp>*,.list li,.time li'))if(p.scrollHeight>p.clientHeight+2)return p;
const k=[...m.children];for(let i=1;i<k.length;i++)if(k[i].getBoundingClientRect().top<k[i-1].getBoundingClientRect().bottom-2)return k[i];return m.scrollHeight>m.clientHeight+1?m:null};
const f=[...m.querySelectorAll('[data-fit]')];const min=+document.body.dataset.min;let s=1;
const set=()=>{for(const e of f){const x=+e.dataset.fit;e.style.fontSize=Math.max(x>60?min*1.55:min,x*(x>60?s:Math.max(s,.62)))+'px'}};set();
for(;over()&&s>.2;s-=.02)set();set();const bad=over();if(bad)out.push('text does not fit: "'+bad.textContent.trim().slice(0,60)+'"');
for(const i of document.images)if(!i.naturalWidth)out.push('a picture is missing');window.__done=out})()`;

export interface PageInput {template: string; data: Record<string, any>; topic: string; aspect: Aspect; handle: string}
function shell(look: Look, a: Aspect, handle: string, inner: string, cls = ''): string {
  const [w, h] = SIZE[a], wide = a === '16:9';
  const vars = {bg: look.bg, ink: look.ink, accent: look.accent, second: look.second, spine: look.spine, spineInk: look.spineInk, sp: '64px', pad: wide ? '64px' : '60px', gap: wide ? '34px' : '40px', when: wide ? '200px' : '210px'};
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${fontFaces()}:root{${Object.entries(vars).map(([k, v]) => `--${k}:${v}`).join(';')}}${CSS}</style></head>
<body class="${look.display} ${wide ? '' : 'tall'} ${cls}" data-min="${wide ? 26 : 28}" style="width:${w}px;height:${h}px"><div class="spine"><span>${esc(look.name)}</span><span>${handle ? '@' + esc(handle.replace(/^@/, '')) : ''}</span></div>${inner}<script>${FIT}</script></body></html>`;
}
export function pageHtml(p: PageInput): string {
  const t = Object.hasOwn(TEMPLATES, p.template) ? TEMPLATES[p.template] : null;
  if (!t) throw new Error(`unknown template "${p.template}"`);
  const src = p.data.source && p.template !== 'palette' ? `<p class="src">Source: ${esc(p.data.source)}</p>` : '';
  return shell(LOOKS[p.topic] ?? LOOKS.facts, p.aspect, p.handle, `<main>${t.draw(p.data, p.aspect)}${src}</main>`);
}
/** A picture inside the magazine page, with a visible note about where it comes from */
export function framedHtml(o: {image: string; topic: string; aspect: Aspect; handle: string; caption?: string; note: string}): string {
  return shell(LOOKS[o.topic] ?? LOOKS.facts, o.aspect, o.handle, `<main><div class="pic"><img src="${o.image}" alt=""></div><div class="cap"><b>${esc(o.caption)}</b><span>${esc(o.note)}</span></div></main>`, 'framed');
}
