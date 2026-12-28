import * as THREE from 'three';
import earcut from 'earcut';
/** City generator: footprints + heights (metres, x east, y north) -> one mesh with lit windows, roofs and baked contact shade.
 *  Total heights come from the map data. Pitched roofs are a simplification: they stay inside the given height. */
export type City = {buildings: {h: number; m: number; r: number[][][]}[]; water: number[][][][]; green: number[][][][]; roads: {w: number; c: string; l: number[][]}[]; route: number[][]; stops: {name: string; at: number[]}[]};
const area = (r: number[][]) => r.reduce((s, p, i) => { const q = r[(i + 1) % r.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0) / 2;
const flat = (rings: number[][][], y: number, pos: number[]) => { const v: number[] = [], holes: number[] = []; rings.forEach((r, i) => { if (i) holes.push(v.length / 2); r.forEach(p => v.push(p[0], p[1])); });
  const t = earcut(v, holes); for (let i = 0; i < t.length; i += 3) { const T = [t[i], t[i + 1], t[i + 2]].map(k => [v[2 * k], v[2 * k + 1]]); const a = area(T); for (const p of a > 0 ? T : T.reverse()) pos.push(p[0], y, -p[1]); } };
export function buildings(city: City, high: (x: number, y: number) => boolean) {
  const pos: number[] = [], nor: number[] = [], wall: number[] = [], info: number[] = []; // wall: along, height, seed, kind (1 wall, 0 roof) - info: highlight
  const tri = (a: number[], b: number[], c: number[], k: number, s: number, hi: number, u?: number[]) => { const e = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], f = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], L = Math.hypot(n[0], n[1], n[2]) || 1;
    [a, b, c].forEach((p, i) => { pos.push(p[0], p[1], p[2]); nor.push(n[0] / L, n[1] / L, n[2] / L); wall.push(u ? u[i] : 0, p[1], s, k); info.push(hi); }); };
  city.buildings.forEach((b, bi) => {
    const o = area(b.r[0]) < 0 ? b.r[0].slice().reverse() : b.r[0], A = Math.abs(area(o)), cx = o.reduce((s, p) => s + p[0], 0) / o.length, cy = o.reduce((s, p) => s + p[1], 0) / o.length;
    const hi = high(cx, cy) ? 1 : 0, seed = o.length >= 7 && A < 150 ? 0 : 0.001 + (bi * 0.61803) % 0.99, n = o.length, base = b.m; let top = b.h; if (top <= base) return;
    const point = b.m > 0 && A < 60 && n >= 7, house = !point && b.m === 0 && b.r.length === 1 && n <= 6 && A > 25 && A < 700 && b.h >= 4 && b.h < 24;
    // longest side gives the ridge direction
    let L = 0, dir = [1, 0]; o.forEach((p, i) => { const q = o[(i + 1) % n], l = Math.hypot(q[0] - p[0], q[1] - p[1]); if (l > L) { L = l; dir = [(q[0] - p[0]) / l, (q[1] - p[1]) / l]; } });
    const side = (p: number[]) => (p[0] - cx) * -dir[1] + (p[1] - cy) * dir[0], hw = Math.max(...o.map(p => Math.abs(side(p)))); const rh = house ? Math.min(hw * 1.0, b.h * 0.42, 7) : point ? b.h - base : 0, eave = top - rh;
    if (point) { o.forEach((p, i) => { const q = o[(i + 1) % n]; tri([p[0], base, -p[1]], [q[0], base, -q[1]], [cx, top, -cy], 0, seed, hi); }); return; }
    let run = 0; for (const [ri, r0] of b.r.entries()) { const r = ri === 0 ? o : area(r0) > 0 ? r0.slice().reverse() : r0; r.forEach((p, i) => { const q = r[(i + 1) % r.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]);
      const a = [p[0], base, -p[1]], c = [q[0], base, -q[1]], d = [q[0], eave, -q[1]], e = [p[0], eave, -p[1]]; tri(a, c, d, 1, seed, hi, [run, run + l, run + l]); tri(a, d, e, 1, seed, hi, [run, run + l, run]); run += l; }); }
    if (base > 0) { const f: number[] = []; flat(b.r, base, f); for (let i = 0; i < f.length; i += 9) tri(f.slice(i + 6, i + 9), f.slice(i + 3, i + 6), f.slice(i, i + 3), 0, seed, hi); }
    if (!house) { const f: number[] = []; flat(b.r, top, f); for (let i = 0; i < f.length; i += 9) tri(f.slice(i, i + 3), f.slice(i + 3, i + 6), f.slice(i + 6, i + 9), 0, seed, hi); return; }
    // pitched roof: cut the footprint along the ridge line, the height falls with the distance from it
    const z = (p: number[]) => eave + rh * (1 - Math.abs(side(p)) / hw);
    for (const s of [1, -1]) { const h: number[][] = []; o.forEach((p, i) => { const q = o[(i + 1) % n], a = side(p) * s, c = side(q) * s; if (a >= 0) h.push(p); if (a >= 0 !== c >= 0) { const t = a / (a - c); h.push([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]); } });
      const f: number[] = []; if (h.length > 2) flat([h], 0, f); for (let i = 0; i < f.length; i += 9) { const v = [0, 3, 6].map(k => [f[i + k], z([f[i + k], -f[i + k + 2]]), f[i + k + 2]]); tri(v[0], v[1], v[2], 0, seed, hi); } 
      h.forEach((p, i) => { const q = h[(i + 1) % h.length]; if (Math.abs(side(p)) < 0.01 && Math.abs(side(q)) < 0.01) return; tri([p[0], eave, -p[1]], [q[0], eave, -q[1]], [q[0], z(q), -q[1]], 1, 0, hi); tri([p[0], eave, -p[1]], [q[0], z(q), -q[1]], [p[0], z(p), -p[1]], 1, 0, hi); }); }
  });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('aWall', new THREE.Float32BufferAttribute(wall, 4)); g.setAttribute('aHi', new THREE.Float32BufferAttribute(info, 1)); return g;
}
export function areas(list: number[][][][], y: number) { const p: number[] = []; list.forEach(r => flat(r, y, p)); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.computeVertexNormals(); return g; }
/** Ribbon along a line. The shader widens it, so the route keeps a readable width from every height. */
export function ribbon(lines: {l: number[][]; w: number}[], y: number) {
  const pos: number[] = [], sd: number[] = [], len: number[] = [], idx: number[] = [];
  for (const {l, w} of lines) { let run = 0; l.forEach((p, i) => { const a = l[Math.max(0, i - 1)], b = l[Math.min(l.length - 1, i + 1)], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, n = [-(b[1] - a[1]) / L, (b[0] - a[0]) / L]; if (i) run += Math.hypot(p[0] - l[i - 1][0], p[1] - l[i - 1][1]);
    const k = pos.length / 3; for (const s of [1, -1]) { pos.push(p[0], y, -p[1]); sd.push(n[0] * s * w / 2, -n[1] * s * w / 2, s); len.push(run); } if (i < l.length - 1) idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('aSide', new THREE.Float32BufferAttribute(sd, 3)); g.setAttribute('aLen', new THREE.Float32BufferAttribute(len, 1)); g.setIndex(idx); return g;
}
export function smooth(route0: number[][], step = 3) { // even steps first, then a soft average, so that corners do not make spikes
  const raw: number[][] = []; route0.forEach((p, i) => { if (!i) return raw.push(p); const a = route0[i - 1], l = Math.hypot(p[0] - a[0], p[1] - a[1]), n = Math.max(1, Math.round(l / 4)); for (let k = 1; k <= n; k++) raw.push([a[0] + (p[0] - a[0]) * k / n, a[1] + (p[1] - a[1]) * k / n]); });
  const route = raw.map((_, i) => { let x = 0, y = 0, w = 0; const R = Math.min(4, i, raw.length - 1 - i); for (let k = -R; k <= R; k++) { const g = Math.exp(-k * k / 6); x += raw[i + k][0] * g; y += raw[i + k][1] * g; w += g; } return [x / w, y / w]; });
  const c = new THREE.CatmullRomCurve3(route.map(p => new THREE.Vector3(p[0], p[1], 0)), false, 'centripetal'); const L = c.getLength(), n = Math.round(L / step); c.arcLengthDivisions = n * 2; return {length: L, points: c.getSpacedPoints(n).map(p => [p.x, p.y])}; }
