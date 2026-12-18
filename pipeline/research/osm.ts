// OpenStreetMap access: Nominatim geocoding + Overpass queries (with mirrors).
import {fetchJson, forgetCached, qs} from '../lib/http';

const OVERPASS = (process.env.OVERPASS_URLS ?? 'https://maps.mail.ru/osm/tools/overpass/api/interpreter,https://overpass-api.de/api/interpreter,https://overpass.private.coffee/api/interpreter')
  .split(',')
  .map((s) => s.trim());

export interface OsmElement {
  type: 'node' | 'way' | 'relation';
  id: number;
  lat?: number;
  lon?: number;
  center?: {lat: number; lon: number};
  tags: Record<string, string>;
}

// Index of the mirror that last answered; later queries try it first (sticky mirror).
let preferred = 0;

export async function overpass(query: string): Promise<OsmElement[]> {
  let lastErr: unknown;
  const order = OVERPASS.map((_, i) => (preferred + i) % OVERPASS.length);
  // Pass 1: one quick try per mirror (fail fast on 504s / resets). Pass 2: patient retries.
  for (const [retries, timeoutMs] of [[0, 120000], [3, 240000]] as const) {
    for (const i of order) {
      const url = OVERPASS[i];
      try {
        const opts = {
          method: 'POST' as const,
          body: qs({data: query}),
          headers: {'Content-Type': 'application/x-www-form-urlencoded'},
          retries,
          timeoutMs,
        };
        const res = await fetchJson<{elements: OsmElement[]; remark?: string}>(url, opts);
        if (res.remark && /error|timed out/i.test(res.remark)) {
          forgetCached(url, opts);
          throw new Error(`Overpass: ${res.remark}`);
        }
        preferred = i;
        return res.elements.filter((e) => e.tags);
      } catch (e) {
        lastErr = e;
        console.warn(`  overpass mirror failed (${new URL(url).host}): ${String(e).slice(0, 120)}`);
      }
    }
  }
  throw lastErr;
}

export const coordOf = (e: OsmElement): [number, number] | null => {
  if (e.lat !== undefined && e.lon !== undefined) return [e.lon, e.lat];
  if (e.center) return [e.center.lon, e.center.lat];
  return null;
};

export interface Place {
  name: string;
  nameLocal: string;
  displayName: string;
  center: [number, number];
  bbox: [number, number, number, number];
  region: string;
  state: string;
  wikidata?: string;
  osm: {type: string; id: number};
  population?: number;
}

export async function geocodePlace(query: string): Promise<Place> {
  const url =
    'https://nominatim.openstreetmap.org/search?' +
    qs({
      q: query,
      countrycodes: 'de',
      format: 'jsonv2',
      addressdetails: 1,
      extratags: 1,
      namedetails: 1,
      limit: 8,
      'accept-language': 'en',
    });
  const results = await fetchJson<any[]>(url);
  const settlement = results.find(
    (r) =>
      (r.category === 'boundary' && r.type === 'administrative') ||
      (r.category === 'place' && ['city', 'town', 'village', 'municipality', 'suburb', 'hamlet'].includes(r.type)),
  );
  const r = settlement ?? results[0];
  if (!r) throw new Error(`Could not find "${query}" in Germany (Nominatim).`);
  const bb = r.boundingbox.map(Number); // [s, n, w, e]
  const a = r.address ?? {};
  const local = r.namedetails?.name ?? r.name;
  // Prefer the admin_centre / place node as the "centre" (old town), not the polygon centroid.
  return {
    name: r.namedetails?.['name:en'] ?? local,
    nameLocal: local,
    displayName: r.display_name,
    center: [Number(r.lon), Number(r.lat)],
    bbox: [bb[2], bb[0], bb[3], bb[1]],
    region: a.state_district ?? a.county ?? a.state ?? '',
    state: a.state ?? '',
    wikidata: r.extratags?.wikidata,
    osm: {type: r.osm_type, id: r.osm_id},
    population: r.extratags?.population ? Number(r.extratags.population) : undefined,
  };
}

/** Reverse lookup of the place node (better "old town" centre than the boundary centroid). */
export async function placeNodeCentre(place: Place): Promise<[number, number]> {
  const els = await overpass(
    `[out:json][timeout:60];node(around:6000,${place.center[1]},${place.center[0]})["place"~"city|town|village"]["name"="${place.nameLocal.replace(/"/g, '\\"')}"];out tags;`,
  ).catch(() => []);
  const n = els.find((e) => e.lat !== undefined);
  return n ? [n.lon!, n.lat!] : place.center;
}

/** Overpass bbox filter string "(s,w,n,e)" for a point and radius. */
export const bboxAround = (center: [number, number], radiusM: number) => {
  const dLat = radiusM / 111320;
  const dLon = radiusM / (111320 * Math.cos((center[1] * Math.PI) / 180));
  return `(${(center[1] - dLat).toFixed(5)},${(center[0] - dLon).toFixed(5)},${(center[1] + dLat).toFixed(5)},${(center[0] + dLon).toFixed(5)})`;
};
