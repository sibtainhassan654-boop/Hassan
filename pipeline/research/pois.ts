// Attraction discovery + ranking from OpenStreetMap and Wikidata.
import * as turf from '@turf/turf';
import type {TourMode} from '../../src/types';
import {bboxAround, coordOf, overpass, type OsmElement} from './osm';
import {getItems, itemsAround, type WdItem} from './wikidata';

export interface Candidate {
  key: string;
  name: string;
  nameEn?: string;
  coord: [number, number];
  tags: Record<string, string>;
  osm?: {type: string; id: number};
  wikidata?: string;
  wd?: WdItem;
  kind: string; // church, townhall, museum, square, park, viewpoint, gate, castle, monument, attraction, fountain, bridge, market, other
  score: number;
  reasons: string[];
}

// Seasonal markets (late Nov – 24 Dec): only shown in --christmas mode, never in year-round itineraries.
const SEASONAL = /weihnachtsmarkt|christkindl|christmas market|adventsmarkt|winterzauber/i;

const kindOf = (t: Record<string, string>, wd?: WdItem): string => {
  if (SEASONAL.test(t.name ?? '')) return 'christmas';
  if (t.tourism === 'viewpoint') return 'viewpoint';
  if (t.tourism === 'museum' || t.tourism === 'gallery') return 'museum';
  if (t.amenity === 'fountain') return 'fountain';
  if (t.amenity === 'townhall' || /^(altes |neues )?rathaus$/i.test(t.name ?? '')) return 'townhall';
  if (t.amenity === 'place_of_worship' || ['church', 'chapel', 'monastery'].includes(t.historic) || t.building === 'church') return 'church';
  if (['castle', 'palace', 'manor', 'fort'].includes(t.historic) || t.castle_type) return 'castle';
  if (t.historic === 'city_gate' || /tor$/i.test(t.name ?? '')) return 'gate';
  if (t.historic === 'tower' || t.man_made === 'tower') return 'tower';
  if (t.place === 'square' || /platz$|markt$/i.test(t.name ?? '')) return 'square';
  if (t.amenity === 'marketplace') return /weihnacht|christkind|advent/i.test(t.name ?? '') ? 'christmas' : 'market';
  if (t.leisure === 'park' || t.leisure === 'garden') return 'park';
  if (t.amenity === 'fountain') return 'fountain';
  if (t.man_made === 'bridge' || t.bridge) return 'bridge';
  if (['monument', 'memorial'].includes(t.historic)) return 'monument';
  if (t.tourism === 'artwork') return 'artwork';
  if (t.historic === 'building' || t.historic) return 'historic';
  if (t.tourism === 'attraction') return 'attraction';
  void wd;
  return 'other';
};

const BASE_KIND: Record<string, number> = {
  townhall: 9,
  church: 7,
  castle: 10,
  museum: 7,
  square: 7,
  gate: 7,
  tower: 6,
  viewpoint: 5,
  park: 4,
  historic: 4,
  attraction: 5,
  fountain: 3,
  bridge: 3,
  christmas: 4,
  market: 3,
  monument: 1,
  artwork: 1,
  other: 0,
};

const MODE_BONUS: Record<TourMode, Partial<Record<string, number>>> = {
  classic: {},
  'hidden-gems': {park: 5, viewpoint: 6, fountain: 4, artwork: 4, historic: 3, bridge: 4},
  photography: {viewpoint: 10, square: 4, bridge: 6, gate: 4, park: 3, tower: 4},
  christmas: {christmas: 30, square: 6, market: 8, church: 3},
  budget: {park: 4, square: 4, church: 3, viewpoint: 4, museum: -6},
};

export async function findCandidates(opts: {
  center: [number, number];
  radiusM: number;
  mode: TourMode;
  cityName: string;
}): Promise<Candidate[]> {
  const [lon, lat] = opts.center;
  const r = Math.round(opts.radiusM);
  const a = bboxAround(opts.center, r);
  void lat;
  void lon;
  const q = `[out:json][timeout:180];
(
  nwr["tourism"~"^(attraction|museum|viewpoint|gallery)$"]${a};
  nwr["historic"~"^(castle|city_gate|church|monastery|tower|palace|manor|fort|building|monument|ruins|city_wall)$"]["name"]${a};
  nwr["amenity"="place_of_worship"]["name"]["building"]${a};
  nwr["amenity"="townhall"]["name"]${a};
  nwr["place"="square"]["name"]${a};
  nwr["amenity"="marketplace"]["name"]${a};
  nwr["leisure"~"^(park|garden)$"]["name"]${a};
  nwr["amenity"="fountain"]["name"]${a};
  nwr["tourism"="artwork"]["wikidata"]${a};
  nwr["man_made"~"^(bridge|tower)$"]["name"]["wikidata"]${a};
);
out center tags;`;
  const els = await overpass(q);
  const sparqlItems = await itemsAround(opts.center, r / 1000);

  // Merge OSM elements
  const byKey = new Map<string, Candidate>();
  const add = (e: OsmElement) => {
    const coord = coordOf(e);
    const name = e.tags['name'];
    if (!coord || !name) return;
    if (e.tags['disused'] || e.tags['abandoned'] || e.tags['access'] === 'private') return;
    const key = e.tags.wikidata ?? `${e.type}/${e.id}`;
    const prev = byKey.get(key);
    // prefer ways/relations (buildings) over nodes, keep richest tags
    if (prev && Object.keys(prev.tags).length >= Object.keys(e.tags).length) return;
    byKey.set(key, {
      key,
      name,
      coord,
      tags: e.tags,
      osm: {type: e.type, id: e.id},
      wikidata: e.tags.wikidata,
      kind: kindOf(e.tags),
      score: 0,
      reasons: [],
    });
  };
  els.forEach(add);
  // Add Wikidata-only items that are not already present (by QID)
  for (const it of sparqlItems) {
    if (byKey.has(it.id)) continue;
    byKey.set(it.id, {key: it.id, name: it.label, coord: it.coord, tags: {}, wikidata: it.id, kind: 'other', score: 0, reasons: ['wikidata-only']});
  }

  const items = await getItems([...byKey.values()].map((c) => c.wikidata!).filter(Boolean));
  const out: Candidate[] = [];
  for (const c of byKey.values()) {
    const wd = c.wikidata ? items.get(c.wikidata) : undefined;
    c.wd = wd;
    if (wd) {
      c.nameEn = wd.labels.en;
      if (c.reasons.includes('wikidata-only')) {
        // Only keep Wikidata-only items that look like sights
        const sightTypes = ['Q16970', 'Q41176', 'Q33506', 'Q543654', 'Q23413', 'Q82117', 'Q174782', 'Q22698', 'Q2087181', 'Q1802963', 'Q4989906', 'Q12280', 'Q57821', 'Q1081138', 'Q2977', 'Q120560', 'Q44613', 'Q16560', 'Q811979'];
        if (!wd.instanceOf.some((i) => sightTypes.includes(i)) && !wd.heritage) continue;
        c.name = wd.labels.de ?? wd.labels.en ?? c.name;
        c.kind = wd.instanceOf.some((i) => ['Q16970', 'Q120560', 'Q2977', 'Q44613'].includes(i))
          ? 'church'
          : wd.instanceOf.includes('Q33506')
            ? 'museum'
            : wd.instanceOf.includes('Q543654')
              ? 'townhall'
              : wd.instanceOf.includes('Q22698')
                ? 'park'
                : wd.instanceOf.includes('Q174782')
                  ? 'square'
                  : 'historic';
      }
    }
    // Skip the city itself, streets, districts and companies
    if (/^(Ensemble|Baudenkmal|Bodendenkmal|Stolperstein|ND )/i.test(c.name) || /stolperstein/i.test(c.nameEn ?? '')) continue;
    if (c.name === opts.cityName || /straße$|strasse$|gasse$|weg$/i.test(c.name) && c.kind !== 'square') continue;
    if (wd?.instanceOf.some((i) => ['Q515', 'Q486972', 'Q262166', 'Q4830453', 'Q79007', 'Q55488', 'Q3914', 'Q9842', 'Q1371849'].includes(i))) continue;
    out.push(c);
  }

  // Score
  const centre = turf.point(opts.center);
  for (const c of out) {
    const wd = c.wd;
    if (SEASONAL.test(c.name)) c.kind = 'christmas';
    let s = BASE_KIND[c.kind] ?? 0;
    c.reasons.push(`kind:${c.kind}`);
    if (c.kind === 'christmas' && opts.mode !== 'christmas') {
      c.score = -999; // seasonal: would mislead viewers outside Advent
      c.reasons.push('seasonal-excluded');
      continue;
    }
    if (wd) {
      s += Math.min(18, wd.sitelinks * 1.5);
      if (wd.wikipedia.en) s += 4;
      if (wd.wikipedia.de) s += 2;
      if (wd.image) s += 5;
      if (wd.heritage) s += 2;
      c.reasons.push(`sitelinks:${wd.sitelinks}`);
    } else if (!['viewpoint', 'park', 'square'].includes(c.kind)) {
      s -= 6; // little documented → weak evidence it's a sight
    }
    if (c.tags.tourism === 'attraction') s += 4;
    if (c.tags.heritage) s += 2;
    s += MODE_BONUS[opts.mode][c.kind] ?? 0;
    if (opts.mode === 'hidden-gems' && wd && wd.sitelinks > 8) s -= 8;
    if (opts.mode === 'budget' && (c.tags.fee === 'yes' || c.tags.charge)) s -= 10;
    const dKm = turf.distance(centre, turf.point(c.coord));
    s -= Math.max(0, dKm - 0.8) * 6; // keep the walk compact
    c.score = Math.round(s * 10) / 10;
  }
  out.sort((x, y) => y.score - x.score);
  return dedupe(out);
}

/** Remove near-duplicates (same building mapped twice, park vs. its fountain, …). */
function dedupe(cands: Candidate[]): Candidate[] {
  const kept: Candidate[] = [];
  for (const c of cands) {
    const dup = kept.find((k) => {
      const d = turf.distance(turf.point(k.coord), turf.point(c.coord)) * 1000;
      const sameName = k.name.toLowerCase() === c.name.toLowerCase();
      // a museum housed in a historic building (same place): keep only the higher-ranked one,
      // remember the other's name for photo search – never merge tags (fees would leak across).
      const housed = d < 45 && ((k.kind === 'museum' && c.kind === 'historic') || (k.kind === 'historic' && c.kind === 'museum'));
      if (housed) k.tags = {...k.tags, 'x-museum': c.name};
      return (sameName && d < 400) || (d < 35 && k.kind === c.kind) || (k.wikidata && k.wikidata === c.wikidata) || housed;
    });
    if (!dup) kept.push(c);
  }
  return kept;
}

export async function findFoodStops(center: [number, number], radiusM = 500) {
  const [lon, lat] = center;
  const els = await overpass(
    `[out:json][timeout:90];nwr["amenity"~"^(restaurant|cafe|biergarten)$"]["name"]${bboxAround(center, radiusM)};out center tags;`,
  ).catch(() => [] as OsmElement[]);
  const regional = /regional|german|bavarian|bayer|franconian|oberpf|local/i;
  return els
    .map((e) => ({e, coord: coordOf(e)!}))
    .filter((x) => x.coord)
    .map(({e, coord}) => ({
      name: e.tags.name,
      coord,
      amenity: e.tags.amenity,
      cuisine: e.tags.cuisine,
      openingHours: e.tags.opening_hours,
      website: e.tags.website ?? e.tags['contact:website'],
      osm: {type: e.type, id: e.id},
      score:
        (e.tags.amenity === 'biergarten' ? 3 : 0) +
        (regional.test(e.tags.cuisine ?? '') ? 4 : 0) +
        (e.tags.opening_hours ? 1 : 0) +
        (e.tags.website || e.tags['contact:website'] ? 1 : 0) -
        turf.distance(turf.point(center), turf.point(coord)) * 3,
    }))
    .sort((a, b) => b.score - a.score)
    .slice(0, 5);
}
