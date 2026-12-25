// Builds a complete, sourced itinerary for one city.
import * as turf from '@turf/turf';
import {existsSync, readFileSync} from 'node:fs';
import {join} from 'node:path';
import type {EntryInfo, Language, Leg, LngLat, SourceRef, Stop, TourMode, TripLength} from '../../src/types';
import {categoryLabel} from '../content/i18n';
import {today} from '../lib/http';
import {bestOpenPath} from '../route/optimize';
import {walkMatrix, walkRoute} from '../route/routing';
import {geocodePlace, overpass, placeNodeCentre, bboxAround, coordOf, type Place} from './osm';
import {findCandidates, findFoodStops, type Candidate} from './pois';
import {pickFact, wikipediaIntro} from './wikidata';

export interface StopOverride {
  name?: string;
  category?: string;
  fact?: string;
  factSource?: SourceRef;
  spokenFact?: string; // shorter wording of the fact for the narrator
  visitMinutes?: number;
  entry?: EntryInfo;
  openingHours?: string;
  openingHoursSource?: SourceRef;
  photo?: string; // "File:...jpg" on Commons
  photoFocus?: number; // tall photos: 0 = top … 100 = bottom of the picture
  photoSpot?: boolean;
  photoTip?: string;
  coord?: LngLat;
  coordSource?: SourceRef;
  kind?: string; // only for sights that discovery does not find
}

export interface CityOverrides {
  query?: string;
  displayName?: string;
  region?: string;
  centre?: LngLat;
  radiusM?: number;
  station?: {name?: string; coord?: LngLat; osm?: string};
  include?: string[]; // keys (QID, "way/123", or exact name) that must be included, the most interesting first
  /** Stops of the classic one-day episode (5 to 8) when --stops is not given; the first ones of `include` are used */
  stopCount?: number;
  /** Own stop list per tour focus, so a budget or photo episode is not the classic route again */
  modes?: Partial<Record<TourMode, Pick<CityOverrides, 'include' | 'exclude' | 'order' | 'stopCount'>>>;
  exclude?: string[];
  order?: string[]; // optional fixed order of keys
  stops?: Record<string, StopOverride>;
  foodEstimateEur?: Partial<Record<TripLength, [number, number]>>;
  notes?: string[];
}

export interface FoodOption {
  name: string;
  coord: LngLat;
  amenity: string;
  cuisine?: string;
  openingHours?: string;
  website?: string;
  osmUrl: string;
  nearStop: string;
}

export interface ScheduleItem {
  time: string;
  kind: 'walk' | 'visit' | 'food' | 'photo';
  text: string;
  minutes: number;
}

export interface Research {
  place: Place;
  centre: LngLat;
  displayName: string;
  region: string;
  station: {name: string; coord: LngLat; osm?: string; wikidata?: string; usedAsStart: boolean; walkToCentreM?: number};
  candidates: {key: string; name: string; kind: string; score: number; reasons: string[]; selected: boolean}[];
  stops: Stop[];
  legs: Leg[];
  food: FoodOption[];
  schedule: ScheduleItem[];
  sources: SourceRef[];
  warnings: string[];
  routingProvider: string;
}

/** "Dresden Hbf (tief)" → "Dresden Hauptbahnhof": the platform level goes, the short form is spelled out for the voice. */
export const stationName = (n: string) => n.replace(/\s*\((tief|tief gelegen|tiefgleise|hoch|oben|unten)\)$/i, '').replace(/\bHbf\b\.?/, 'Hauptbahnhof');

export const slugify = (s: string) =>
  s
    .toLowerCase()
    .replace(/ä/g, 'ae')
    .replace(/ö/g, 'oe')
    .replace(/ü/g, 'ue')
    .replace(/ß/g, 'ss')
    .normalize('NFKD')
    .replace(/[^\w\s-]/g, '')
    .trim()
    .replace(/[\s_]+/g, '-');

export const loadOverrides = (slug: string): CityOverrides => {
  const f = join(process.cwd(), 'cities', `${slug}.json`);
  return existsSync(f) ? (JSON.parse(readFileSync(f, 'utf8')) as CityOverrides) : {};
};

/** `include`, `order` and `stopCount` belong to the classic tour. Other tours use their own list, or search with their own ranking. */
export const forMode = (ov: CityOverrides, mode: TourMode): CityOverrides => {
  if (mode === 'classic') return ov;
  const own = ov.modes?.[mode];
  return {...ov, include: own?.include, order: own?.order, stopCount: own?.stopCount, exclude: [...(ov.exclude ?? []), ...(own?.exclude ?? [])]};
};

const VISIT_MIN: Record<string, number> = {
  museum: 60,
  castle: 60,
  church: 15,
  townhall: 10,
  square: 15,
  gate: 10,
  tower: 10,
  viewpoint: 10,
  park: 20,
  fountain: 5,
  historic: 10,
  attraction: 15,
  christmas: 45,
  market: 20,
  bridge: 5,
  monument: 5,
  artwork: 5,
  other: 10,
};
// No viewpoints: towers with a platform usually sell tickets.
const OUTDOOR_FREE = ['square', 'park', 'gate', 'fountain', 'bridge', 'monument', 'artwork'];
const PHOTO_KINDS = ['viewpoint', 'gate', 'square', 'townhall', 'bridge', 'tower', 'castle'];

/** `wanted` is an explicit choice (--stops or "stopCount" in the city file) and beats the automatic number. */
export const stopCount = (length: TripLength, targetSeconds: number, wanted?: number) => {
  if (wanted) return wanted;
  const byLength = {'half-day': 5, 'one-day': 8, 'two-day': 11}[length];
  const byDuration = Math.floor((targetSeconds - 16) / 6.6);
  return Math.max(3, Math.min(byLength, byDuration));
};

const osmUrl = (o?: {type: string; id: number}) => (o ? `https://www.openstreetmap.org/${o.type}/${o.id}` : undefined);

const prettyName = (c: Candidate, lang: Language) => {
  let n = (lang === 'en' ? c.wd?.labels.en : c.wd?.labels.de) ?? c.name;
  n = n.replace(/\s*\((Weiden|[A-ZÄÖÜ][\wäöüß. -]+)\)\s*$/, ''); // drop disambiguation "(City)"
  n = n.replace(/^Sankt /, 'St. ').replace(/ Weiden$/, '');
  if (n.length < 3) n = c.name;
  return n;
};

const matches = (c: Candidate, key: string) =>
  key === c.wikidata || key === c.key || key === `${c.osm?.type}/${c.osm?.id}` || key.toLowerCase() === c.name.toLowerCase();

export async function researchCity(opts: {
  city: string;
  mode: TourMode;
  length: TripLength;
  language: Language;
  targetSeconds: number;
  /** Fixed number of stops (5 to 8) */
  stops?: number;
  log: (s: string) => void;
}): Promise<Research> {
  const {log} = opts;
  const warnings: string[] = [];
  const sources: SourceRef[] = [];
  const slug = slugify(opts.city);
  const ov = forMode(loadOverrides(slug), opts.mode);

  log(`Geocoding "${opts.city}" (Nominatim)…`);
  const place = await geocodePlace(ov.query ?? opts.city);
  sources.push({label: `OpenStreetMap / Nominatim: ${place.displayName}`, url: osmUrl(place.osm) ?? 'https://www.openstreetmap.org', retrieved: today()});
  const centre = ov.centre ?? (await placeNodeCentre(place));
  const radiusM = ov.radiusM ?? (place.population && place.population > 300000 ? 2600 : place.population && place.population > 60000 ? 2000 : 1500);

  log('Finding the main railway station (Overpass)…');
  let station: Research['station'];
  if (ov.station?.coord) {
    station = {name: ov.station.name ?? 'Station', coord: ov.station.coord, osm: ov.station.osm, usedAsStart: true};
  } else {
    const els = await overpass(
      `[out:json][timeout:90];nwr["railway"="station"]["train"!="no"]${bboxAround(centre, 7000)};out center tags;`,
    );
    const base = place.nameLocal.split(/[\s(]/)[0].toLowerCase();
    const ranked = els
      .filter((e) => !e.tags.disused && !e.tags['disused:railway'] && e.tags.usage !== 'tourism' && e.tags.station !== 'subway' && e.tags.station !== 'light_rail')
      .map((e) => {
        const c = coordOf(e)!;
        const d = turf.distance(turf.point(centre), turf.point(c));
        const cat = Number(e.tags['railway:station_category'] ?? 7);
        const nameHit = (e.tags.name ?? '').toLowerCase().includes(base) ? 1 : 0;
        const hbf = /hbf|hauptbahnhof/i.test(e.tags.name ?? '') ? 1 : 0;
        // a separate entry for the underground platforms: prefer the station itself
        const deep = /\((tief|unten)/i.test(e.tags.name ?? '') ? 1 : 0;
        return {e, c, score: nameHit * 5 + hbf * 6 + (7 - cat) - d * 1.5 - deep};
      })
      .sort((a, b) => b.score - a.score);
    if (!ranked.length) {
      warnings.push('No railway station found nearby – the route starts at the first sight.');
      station = {name: '', coord: centre, usedAsStart: false};
    } else {
      const s = ranked[0];
      station = {name: stationName(s.e.tags.name), coord: s.c, osm: `${s.e.type}/${s.e.id}`, wikidata: s.e.tags.wikidata, usedAsStart: true};
      sources.push({label: `OpenStreetMap: ${s.e.tags.name} station`, url: `https://www.openstreetmap.org/${s.e.type}/${s.e.id}`, retrieved: today()});
    }
  }
  // The geocoded centre can lie far outside the old town, so hand-picked sights define the middle when there are any.
  const picked = (ov.include ?? []).map((k) => ov.stops?.[k]?.coord).filter((c): c is LngLat => Boolean(c));
  const middle: LngLat = picked.length >= 3 ? [picked.reduce((a, c) => a + c[0], 0) / picked.length, picked.reduce((a, c) => a + c[1], 0) / picked.length] : centre;
  const stationKm = turf.distance(turf.point(middle), turf.point(station.coord));
  if (station.usedAsStart && stationKm > 3) {
    warnings.push(`Station is ${stationKm.toFixed(1)} km from the centre – starting at the first sight instead (take a bus/taxi).`);
    station.usedAsStart = false;
  }

  const n = stopCount(opts.length, opts.targetSeconds, opts.stops);
  // A city file that fully describes enough sights (with sources) needs no discovery; this saves many API calls.
  const described = (k: string) => {
    const o = ov.stops?.[k];
    return Boolean(o?.name && o.coord && o.coordSource && o.fact && o.factSource);
  };
  const curated = (ov.include ?? []).length >= n && ov.include!.every(described);
  if (curated) log('Using the sights described in the city file…');
  else log(`Discovering attractions within ${radiusM} m (OSM + Wikidata)…`);
  const cands = curated ? [] : await findCandidates({center: centre, radiusM, mode: opts.mode, cityName: place.nameLocal});
  const excluded = (c: Candidate) => (ov.exclude ?? []).some((k) => matches(c, k));
  const pool = cands.filter((c) => !excluded(c));
  const forced = (ov.include ?? []).map((k) => pool.find((c) => matches(c, k))).filter(Boolean) as Candidate[];
  for (const k of ov.include ?? []) {
    if (forced.length >= n && curated) break;
    if (pool.some((c) => matches(c, k))) continue;
    // A sight that OSM/Wikidata discovery misses can be described fully in cities/<slug>.json (coordinate and fact need a source there).
    const o = ov.stops?.[k];
    if (o?.name && o.coord && o.coordSource && o.fact && o.factSource) {
      forced.push({key: k, name: o.name, coord: o.coord, tags: {}, wikidata: /^Q\d+$/.test(k) ? k : undefined, kind: o.kind ?? 'attraction', score: 99, reasons: [`cities/${slug}.json`]});
      sources.push(o.coordSource);
    } else warnings.push(`Override include "${k}" not found in OSM/Wikidata results.`);
  }
  if (opts.stops) {
    // a fixed number leaves out the end of the list, which is ordered by interest
    const rank = (c: Candidate) => ov.include!.findIndex((k) => k === c.key || matches(c, k));
    forced.sort((a, b) => rank(a) - rank(b)).splice(n);
  }
  const selected: Candidate[] = [...forced];
  for (const c of pool) {
    if (selected.length >= n) break;
    if (selected.includes(c)) continue;
    if (c.score < 6) continue; // weak evidence – not a real highlight
    selected.push(c);
  }
  if (selected.length < 3) throw new Error(`Only ${selected.length} verifiable sights found – try a larger --radius or add cities/${slug}.json overrides.`);

  // Facts, photos (resolved later), entry info
  log(`Researching ${selected.length} stops (Wikipedia / Wikidata / OSM tags)…`);
  const sights: Stop[] = [];
  for (const c of selected) {
    const key = c.wikidata ?? c.key;
    const o = Object.entries(ov.stops ?? {}).find(([k]) => matches(c, k))?.[1] ?? {};
    let fact = o.fact;
    let factSource = o.factSource;
    if (!fact && c.wd) {
      const title = opts.language === 'en' ? c.wd.wikipedia.en : c.wd.wikipedia.de;
      if (title) {
        const ex = await wikipediaIntro(title, opts.language);
        const picked = ex ? pickFact(ex.extract) : undefined;
        if (ex && picked) {
          fact = picked;
          factSource = {label: `Wikipedia (${ex.lang}): ${ex.title}`, url: ex.url, retrieved: today()};
        }
      }
      if (!fact) {
        const d = c.wd.descriptions[opts.language];
        if (d && d.length > 20) {
          fact = d.charAt(0).toUpperCase() + d.slice(1) + '.';
          factSource = {label: `Wikidata: ${c.wd.id}`, url: `https://www.wikidata.org/wiki/${c.wd.id}`, retrieved: today()};
        }
      }
    }
    if (!fact) warnings.push(`No sourced fact for "${c.name}" – card shows no fact. Add one in cities/${slug}.json.`);

    let entry: EntryInfo | undefined = o.entry;
    if (!entry) {
      const src = osmUrl(c.osm);
      if (c.tags.fee === 'no') entry = {status: 'free', source: src ? {label: 'OpenStreetMap fee=no', url: src, retrieved: today()} : undefined};
      else if (c.tags.fee === 'yes') {
        const m = /(\d+(?:[.,]\d+)?)\s*EUR/i.exec(c.tags.charge ?? '');
        entry = {
          status: 'paid',
          price: m ? `€${m[1].replace('.', ',')}` : undefined,
          priceEur: m ? Number(m[1].replace(',', '.')) : undefined,
          source: src ? {label: 'OpenStreetMap fee/charge tags', url: src, retrieved: today()} : undefined,
        };
      } else if (OUTDOOR_FREE.includes(c.kind)) entry = {status: 'free', note: 'Public outdoor space'};
      else entry = {status: 'unknown'};
    }
    const photoSpot = o.photoSpot ?? PHOTO_KINDS.includes(c.kind);
    sights.push({
      id: key,
      number: 0,
      kind: c.kind === 'christmas' ? 'sight' : 'sight',
      name: o.name ?? prettyName(c, opts.language),
      localName: c.name,
      coord: o.coord ?? c.coord,
      // No year on museums: Wikidata's date may be the building, the founding or an unrelated event.
      category: o.category ?? categoryLabel(opts.language, c.kind, c.kind === 'museum' ? undefined : c.wd?.inceptionYear),
      fact,
      factSource,
      spokenFact: o.spokenFact,
      visitMinutes: o.visitMinutes ?? VISIT_MIN[c.kind] ?? 10,
      entry,
      openingHours: o.openingHours ?? c.tags.opening_hours,
      openingHoursSource: o.openingHoursSource ?? (c.tags.opening_hours && c.osm ? {label: 'OpenStreetMap opening_hours', url: osmUrl(c.osm)!, retrieved: today()} : undefined),
      photoSpot,
      photoTip: o.photoTip,
      osm: c.osm,
      wikidata: c.wikidata,
      // stash photo hints for the media step
      ...({_photo: {override: o.photo, focusY: o.photoFocus, p18: c.wd?.image, category: c.wd?.commonsCategory, hints: [c.name, c.nameEn ?? '', c.tags['x-museum'] ?? '']}} as object),
    });
  }

  // Start stop
  const startStop: Stop | null = station.usedAsStart
    ? {
        id: station.wikidata ?? station.osm ?? 'station',
        number: 0,
        kind: 'start',
        name: station.name,
        coord: station.coord,
        category: categoryLabel(opts.language, 'start'),
        visitMinutes: 0,
        osm: station.osm ? {type: station.osm.split('/')[0], id: Number(station.osm.split('/')[1])} : undefined,
      }
    : null;

  // Order: optimise on the real walking-distance matrix
  log('Optimising the visiting order on real walking distances…');
  const pts: LngLat[] = [...(startStop ? [startStop.coord] : []), ...sights.map((s) => s.coord)];
  let order: number[];
  let provider = '';
  if (ov.order?.length) {
    const idx = ov.order.map((k) => sights.findIndex((s) => s.id === k || s.localName === k || s.name === k)).filter((i) => i >= 0);
    const rest = sights.map((_, i) => i).filter((i) => !idx.includes(i));
    order = [...(startStop ? [0] : []), ...[...idx, ...rest].map((i) => i + (startStop ? 1 : 0))];
  } else {
    const m = await walkMatrix(pts);
    provider = m.provider;
    order = bestOpenPath(m.distances, 0);
  }
  const orderedSights = order.filter((i) => !(startStop && i === 0)).map((i) => sights[i - (startStop ? 1 : 0)]);
  let stops: Stop[] = [...(startStop ? [startStop] : []), ...orderedSights];
  if (!startStop) {
    stops = [{...orderedSights[0], kind: 'start'}, ...orderedSights.slice(1)];
  }
  let num = 1;
  for (const s of stops) if (s.kind !== 'start') s.number = num++;

  // Two-day: split by cumulative visit time
  if (opts.length === 'two-day') {
    const total = stops.reduce((a, s) => a + s.visitMinutes, 0);
    let acc = 0;
    for (const s of stops) {
      acc += s.visitMinutes;
      s.day = acc <= total / 2 || s.kind === 'start' ? 1 : 2;
    }
  }

  log('Routing each leg on real streets (pedestrian)…');
  const legs: Leg[] = [];
  for (let i = 0; i < stops.length - 1; i++) {
    const r = await walkRoute(stops[i].coord, stops[i + 1].coord);
    provider = r.provider;
    // snap the line ends exactly onto the markers
    const coords: LngLat[] = [stops[i].coord, ...r.coords, stops[i + 1].coord];
    legs.push({from: i, to: i + 1, coords, distanceM: r.distanceM, durationS: r.durationS, provider: r.provider});
  }

  // Food: near the middle of the route
  log('Looking for optional food stops near the route (OSM)…');
  const mid = stops[Math.floor(stops.length / 2)];
  const foodRaw = await findFoodStops(mid.coord, 450);
  const food: FoodOption[] = foodRaw.map((f) => ({
    name: f.name,
    coord: f.coord,
    amenity: f.amenity,
    cuisine: f.cuisine,
    openingHours: f.openingHours,
    website: f.website,
    osmUrl: osmUrl(f.osm)!,
    nearStop: mid.name,
  }));

  // Schedule (start 10:00)
  const schedule: ScheduleItem[] = [];
  let t = 10 * 60;
  const hhmm = (m: number) => `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(Math.round(m % 60)).padStart(2, '0')}`;
  let lunchDone = opts.length === 'half-day';
  stops.forEach((s, i) => {
    if (i > 0) {
      const leg = legs[i - 1];
      const walk = Math.max(1, Math.round(leg.durationS / 60));
      schedule.push({time: hhmm(t), kind: 'walk', text: `Walk to ${s.name} (${Math.round(leg.distanceM)} m)`, minutes: walk});
      t += walk;
    }
    if (s.kind !== 'start') {
      schedule.push({time: hhmm(t), kind: s.photoSpot ? 'photo' : 'visit', text: `${s.number}. ${s.name}${s.photoSpot ? ' – photo stop' : ''}`, minutes: s.visitMinutes});
      t += s.visitMinutes;
    }
    if (!lunchDone && t >= 12 * 60 + 15 && food[0]) {
      schedule.push({time: hhmm(t), kind: 'food', text: `Optional lunch: ${food[0].name}${food[0].cuisine ? ` (${food[0].cuisine})` : ''}`, minutes: 60});
      t += 60;
      lunchDone = true;
    }
  });
  if (!lunchDone && food[0]) schedule.push({time: hhmm(t), kind: 'food', text: `Optional food stop: ${food[0].name}`, minutes: 45});

  return {
    place,
    centre,
    displayName: ov.displayName ?? place.nameLocal,
    region: ov.region ?? place.state,
    station: {...station, walkToCentreM: Math.round(stationKm * 1000)},
    candidates: cands.map((c) => ({key: c.key, name: c.name, kind: c.kind, score: c.score, reasons: c.reasons, selected: selected.includes(c)})),
    stops,
    legs,
    food,
    schedule,
    sources,
    warnings,
    routingProvider: provider,
  };
}
