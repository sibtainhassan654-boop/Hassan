// Vector tiles + episode route -> one small city file in metres (x east, y north, 0 = centre).
// node tools/city.mjs <episode dir> <out.json> <radius m> [centre lon,lat]
import {VectorTile} from '@mapbox/vector-tile'; import * as P from 'pbf'; import fs from 'node:fs'; import path from 'node:path';
const Pbf = P.PbfReader ?? P.default;
const [dir, out, rad, cen] = process.argv.slice(2), R = Number(rad), ep = JSON.parse(fs.readFileSync(path.join(dir, 'episode.json')));
const [lon0, lat0] = cen ? cen.split(',').map(Number) : ep.center, KX = 111320 * Math.cos(lat0 * Math.PI / 180), KY = 110574 + 1115 * Math.sin(lat0 * Math.PI / 180) ** 2;
const m = ([lo, la]) => [(lo - lon0) * KX, (la - lat0) * KY], r1 = p => p.map(v => Math.round(v * 10) / 10), Z = 14, N = 2 ** Z;
const ll = (tx, ty, e) => p => { const y = Math.PI * (1 - 2 * (ty + p.y / e) / N); return m([(tx + p.x / e) / N * 360 - 180, Math.atan(Math.sinh(y)) * 180 / Math.PI]); };
const area = r => r.reduce((s, p, i) => { const q = r[(i + 1) % r.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0) / 2;
function clip(r, E) { // tiles overlap a little: cut every ring at the tile edge
  for (const [k, lim, s] of [['x', 0, 1], ['x', E, -1], ['y', 0, 1], ['y', E, -1]]) { const o = [];
    r.forEach((p, i) => { const q = r[(i + 1) % r.length], a = (p[k] - lim) * s >= 0, b = (q[k] - lim) * s >= 0; if (a) o.push(p); if (a !== b) { const t = (lim - p[k]) / (q[k] - p[k]); o.push({x: p.x + (q.x - p.x) * t, y: p.y + (q.y - p.y) * t}); } });
    r = o; if (r.length < 3) return []; } return r; }
const city = {centre: [lon0, lat0], buildings: [], water: [], green: [], roads: [], route: [], stops: []}, near = r => r.some(p => Math.hypot(p[0], p[1]) < R);
let noH = 0;
for (const x of fs.readdirSync(path.join(dir, 'tiles', '14'))) for (const f of fs.readdirSync(path.join(dir, 'tiles', '14', x))) {
  const t = new VectorTile(new Pbf(fs.readFileSync(path.join(dir, 'tiles', '14', x, f)))), y = parseInt(f);
  const polys = (l, fn) => { const L = t.layers[l]; if (!L) return; for (let i = 0; i < L.length; i++) { const g = L.feature(i); if (g.type !== 3) continue; const to = ll(+x, y, g.extent); let cur = null;
    for (const ring of g.loadGeometry()) { const c = clip(ring.slice(0, -1), g.extent); if (c.length < 3) { if (area(ring.map(p => [p.x, p.y])) > 0) cur = null; continue; } const q = c.map(to), a = area(q);
      if (a < 0 === (cur?.sign ?? a < 0)) { cur = {sign: a < 0, rings: [q], p: g.properties}; fn(cur); } else cur.rings.push(q); } } };
  polys('building', b => { if (b.p.hide_3d || !near(b.rings[0]) || Math.abs(area(b.rings[0])) < 12) return; if (b.p.render_height == null) noH++; city.buildings.push(b); });
  polys('water', b => near(b.rings[0]) && city.water.push(b)); polys('park', b => near(b.rings[0]) && city.green.push(b));
  polys('landcover', b => ['grass', 'wood'].includes(b.p.class) && near(b.rings[0]) && city.green.push(b));
  const L = t.layers.transportation; for (let i = 0; i < L.length; i++) { const g = L.feature(i), c = g.properties.class; if (g.type !== 2 || g.properties.brunnel === 'tunnel') continue; const w = {motorway: 14, trunk: 12, primary: 11, secondary: 9, tertiary: 8, minor: 6, service: 3, path: 2.4, rail: 3}[c]; if (!w) continue;
    for (const l of g.loadGeometry()) { const q = l.map(ll(+x, y, g.extent)); if (near(q)) city.roads.push({w, c, l: q.map(r1)}); } }
}
const tidy = b => ({h: b.p.render_height ?? 8, m: b.p.render_min_height ?? 0, r: b.rings.map(q => q.map(r1))});
city.buildings = city.buildings.map(tidy); city.water = city.water.map(b => b.rings.map(q => q.map(r1))); city.green = city.green.map(b => b.rings.map(q => q.map(r1)));
for (const l of ep.legs) for (const c of l.coords) { const p = r1(m(c)), q = city.route.at(-1); if (!q || Math.hypot(p[0] - q[0], p[1] - q[1]) > .5) city.route.push(p); }
city.stops = ep.stops.map(s => ({name: s.name, at: r1(m(s.coord))}));
fs.writeFileSync(out, JSON.stringify(city)); console.log({buildings: city.buildings.length, noHeight: noH, water: city.water.length, green: city.green.length, roads: city.roads.length, route: city.route.length, kB: fs.statSync(out).size >> 10}, city.stops);
const w = city.stops.at(-1).at; console.log(city.buildings.map(b => ({h: b.h, m: b.m, n: b.r[0].length, a: Math.round(Math.abs(area(b.r[0]))), at: r1(b.r[0].reduce((s, p) => [s[0] + p[0] / b.r[0].length, s[1] + p[1] / b.r[0].length], [0, 0]))})).filter(b => Math.hypot(b.at[0] - w[0], b.at[1] - w[1]) < 110).map(b => `h${b.h}/${b.m} n${b.n} a${b.a} @${b.at}`).join('\n'));
