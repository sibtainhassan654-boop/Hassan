// Caches the OpenFreeMap vector tiles (OpenMapTiles schema, © OpenStreetMap
// contributors) and font glyphs for the episode area into /public, so renders
// are deterministic and don't hammer the tile server once per frame.
import {existsSync, mkdirSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import pLimit from 'p-limit';
import {fetchBuffer, fetchJson} from '../lib/http';

const TILEJSON = 'https://tiles.openfreemap.org/planet';
const GLYPHS = 'https://tiles.openfreemap.org/fonts';
export const FONTSTACKS = ['Noto Sans Regular', 'Noto Sans Italic'];
const GLYPH_RANGES = ['0-255', '256-511', '8192-8447'];

const lon2x = (lon: number, z: number) => Math.floor(((lon + 180) / 360) * 2 ** z);
const lat2y = (lat: number, z: number) => {
  const r = (lat * Math.PI) / 180;
  return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * 2 ** z);
};

/** Expand bbox by `km` kilometres on each side. */
export const padBbox = (b: [number, number, number, number], km: number): [number, number, number, number] => {
  const dLat = km / 111.32;
  const dLon = km / (111.32 * Math.cos((((b[1] + b[3]) / 2) * Math.PI) / 180));
  return [b[0] - dLon, b[1] - dLat, b[2] + dLon, b[3] + dLat];
};

/** Map around the route, in km. The opening and closing shots look far past it, further for long routes; too little leaves an empty edge. */
export const tilePadKm = (b: [number, number, number, number]) => {
  const width = (b[2] - b[0]) * 111.32 * Math.cos((((b[1] + b[3]) / 2) * Math.PI) / 180);
  return Math.max(3.5, 1.3 * Math.max(width, (b[3] - b[1]) * 111.32));
};

export async function cacheTiles(opts: {
  bbox: [number, number, number, number];
  outDir: string; // absolute, e.g. public/episodes/<slug>/tiles
  minZoom?: number;
  maxZoom?: number;
}): Promise<{count: number; maxZoom: number; tileUrl: string}> {
  const tj = await fetchJson<{tiles: string[]; maxzoom: number}>(TILEJSON, {cache: false});
  const template = tj.tiles[0];
  const maxZoom = Math.min(opts.maxZoom ?? 14, tj.maxzoom ?? 14);
  const jobs: {z: number; x: number; y: number}[] = [];
  for (let z = opts.minZoom ?? 9; z <= maxZoom; z++) {
    // Wider context at lower zooms for the overview shots
    const b = z <= 12 ? padBbox(opts.bbox, 6) : opts.bbox;
    const x0 = lon2x(b[0], z);
    const x1 = lon2x(b[2], z);
    const y0 = lat2y(b[3], z);
    const y1 = lat2y(b[1], z);
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) jobs.push({z, x, y});
  }
  if (jobs.length > 2500) throw new Error(`Refusing to cache ${jobs.length} tiles – area too large`);
  const limit = pLimit(6);
  let done = 0;
  await Promise.all(
    jobs.map((j) =>
      limit(async () => {
        const file = join(opts.outDir, String(j.z), String(j.x), `${j.y}.pbf`);
        if (existsSync(file)) return;
        const url = template.replace('{z}', String(j.z)).replace('{x}', String(j.x)).replace('{y}', String(j.y));
        try {
          const buf = await fetchBuffer(url);
          mkdirSync(dirname(file), {recursive: true});
          writeFileSync(file, buf);
          done++;
        } catch (e) {
          // empty ocean/forest tiles can 404/204 – that's fine
          if (!/HTTP 404|HTTP 204/.test(String(e))) throw e;
        }
      }),
    ),
  );
  return {count: jobs.length, maxZoom, tileUrl: template};
}

export async function cacheGlyphs(outDir: string) {
  for (const stack of FONTSTACKS) {
    for (const range of GLYPH_RANGES) {
      const file = join(outDir, stack, `${range}.pbf`);
      if (existsSync(file)) continue;
      const buf = await fetchBuffer(`${GLYPHS}/${encodeURIComponent(stack)}/${range}.pbf`);
      mkdirSync(dirname(file), {recursive: true});
      writeFileSync(file, buf);
    }
  }
}
