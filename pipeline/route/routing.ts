// Pedestrian routing on real OSM streets.
// Primary: openrouteservice (HeiGIT) foot-walking – key injected via env/proxy.
// Fallback: FOSSGIS OSRM foot profile (routing.openstreetmap.de), keyless.
import {fetchJson} from '../lib/http';
import type {LngLat} from '../../src/types';

const ORS_BASE = process.env.ORS_BASE_URL ?? 'https://api.heigit.org/openrouteservice';
const ORS_KEY = process.env.ORS_API_KEY; // optional when a proxy injects the Authorization header
const OSRM_FOOT = 'https://routing.openstreetmap.de/routed-foot';

export interface RouteResult {
  coords: LngLat[];
  distanceM: number;
  durationS: number;
  provider: string;
}

const orsHeaders = () => ({
  'Content-Type': 'application/json',
  Accept: 'application/json, application/geo+json, */*',
  ...(ORS_KEY ? {Authorization: ORS_KEY} : {}),
});

let orsDisabled = process.env.ROUTER === 'osrm';

export async function walkRoute(a: LngLat, b: LngLat): Promise<RouteResult> {
  if (!orsDisabled) {
    try {
      const res = await fetchJson<any>(`${ORS_BASE}/v2/directions/foot-walking/geojson`, {
        method: 'POST',
        headers: orsHeaders(),
        body: JSON.stringify({coordinates: [a, b], preference: 'recommended', instructions: false}),
        retries: 2,
      });
      const f = res.features?.[0];
      if (f) {
        return {
          coords: f.geometry.coordinates,
          distanceM: f.properties.summary?.distance ?? 0,
          durationS: f.properties.summary?.duration ?? 0,
          provider: 'openrouteservice (foot-walking)',
        };
      }
    } catch (e) {
      console.warn('  ORS unavailable, falling back to OSRM foot:', String(e).slice(0, 140));
      orsDisabled = true;
    }
  }
  const url = `${OSRM_FOOT}/route/v1/foot/${a[0]},${a[1]};${b[0]},${b[1]}?overview=full&geometries=geojson`;
  const res = await fetchJson<any>(url);
  const r = res.routes?.[0];
  if (!r) throw new Error(`No walking route between ${a} and ${b}`);
  return {coords: r.geometry.coordinates, distanceM: r.distance, durationS: r.duration, provider: 'OSRM foot (FOSSGIS)'};
}

/** Walking distance matrix (metres) between all points. */
export async function walkMatrix(points: LngLat[]): Promise<{distances: number[][]; durations: number[][]; provider: string}> {
  if (!orsDisabled) {
    try {
      const res = await fetchJson<any>(`${ORS_BASE}/v2/matrix/foot-walking`, {
        method: 'POST',
        headers: orsHeaders(),
        body: JSON.stringify({locations: points, metrics: ['distance', 'duration']}),
        retries: 2,
      });
      if (res.distances) return {distances: res.distances, durations: res.durations, provider: 'openrouteservice'};
    } catch (e) {
      console.warn('  ORS matrix unavailable, falling back to OSRM:', String(e).slice(0, 140));
      orsDisabled = true;
    }
  }
  const coords = points.map((p) => `${p[0]},${p[1]}`).join(';');
  const res = await fetchJson<any>(`${OSRM_FOOT}/table/v1/foot/${coords}?annotations=distance,duration`);
  return {distances: res.distances, durations: res.durations, provider: 'OSRM foot (FOSSGIS)'};
}
