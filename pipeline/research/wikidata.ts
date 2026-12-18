// Wikidata + Wikipedia enrichment: notability (sitelinks), images (P18),
// inception dates, descriptions and article intros for short facts.
import {fetchJson, qs} from '../lib/http';

export interface WdItem {
  id: string;
  labels: Record<string, string>;
  descriptions: Record<string, string>;
  sitelinks: number;
  wikipedia: {en?: string; de?: string};
  image?: string; // Commons file name without "File:"
  commonsCategory?: string;
  inceptionYear?: number;
  instanceOf: string[];
  coord?: [number, number];
  heritage?: boolean;
}

const claimValue = (claims: any, p: string) => claims?.[p]?.[0]?.mainsnak?.datavalue?.value;

export async function getItems(ids: string[]): Promise<Map<string, WdItem>> {
  const out = new Map<string, WdItem>();
  const uniq = [...new Set(ids.filter((i) => /^Q\d+$/.test(i)))];
  for (let i = 0; i < uniq.length; i += 50) {
    const chunk = uniq.slice(i, i + 50);
    const url =
      'https://www.wikidata.org/w/api.php?' +
      qs({
        action: 'wbgetentities',
        ids: chunk.join('|'),
        props: 'labels|descriptions|claims|sitelinks',
        languages: 'en|de',
        format: 'json',
      });
    const res = await fetchJson<any>(url);
    for (const [id, e] of Object.entries<any>(res.entities ?? {})) {
      if (e.missing !== undefined) continue;
      const c = e.claims ?? {};
      const incV = claimValue(c, 'P571') as {time?: string; precision?: number} | undefined;
      // precision 9 = year; lower = decade/century → don't present as an exact year
      const inc = incV?.precision !== undefined && incV.precision >= 9 ? incV.time : undefined;
      const coord = claimValue(c, 'P625');
      out.set(id, {
        id,
        labels: Object.fromEntries(Object.entries<any>(e.labels ?? {}).map(([k, v]) => [k, v.value])),
        descriptions: Object.fromEntries(Object.entries<any>(e.descriptions ?? {}).map(([k, v]) => [k, v.value])),
        sitelinks: Object.keys(e.sitelinks ?? {}).length,
        wikipedia: {en: e.sitelinks?.enwiki?.title, de: e.sitelinks?.dewiki?.title},
        image: claimValue(c, 'P18'),
        commonsCategory: claimValue(c, 'P373'),
        inceptionYear: inc ? Number(inc.slice(1, 5)) : undefined,
        instanceOf: (c.P31 ?? []).map((s: any) => s.mainsnak?.datavalue?.value?.id).filter(Boolean),
        coord: coord ? [coord.longitude, coord.latitude] : undefined,
        heritage: Boolean(c.P1435?.length),
      });
    }
  }
  return out;
}

/** Notable Wikidata items with coordinates around a point (catches sights missing a wikidata tag in OSM). */
export async function itemsAround(center: [number, number], radiusKm: number): Promise<{id: string; coord: [number, number]; label: string}[]> {
  const sparql = `SELECT ?item ?itemLabel ?coord ?links WHERE {
    SERVICE wikibase:around { ?item wdt:P625 ?coord . bd:serviceParam wikibase:center "Point(${center[0]} ${center[1]})"^^geo:wktLiteral . bd:serviceParam wikibase:radius "${radiusKm}" . }
    ?item wikibase:sitelinks ?links . FILTER(?links >= 2)
    SERVICE wikibase:label { bd:serviceParam wikibase:language "de,en". }
  } ORDER BY DESC(?links) LIMIT 150`;
  try {
    const res = await fetchJson<any>('https://query.wikidata.org/sparql?' + qs({query: sparql, format: 'json'}), {
      headers: {Accept: 'application/sparql-results+json'},
      retries: 1,
    });
    return res.results.bindings.map((b: any) => {
      const m = /Point\(([-\d.]+) ([-\d.]+)\)/.exec(b.coord.value)!;
      return {id: b.item.value.split('/').pop(), coord: [Number(m[1]), Number(m[2])], label: b.itemLabel.value};
    });
  } catch (e) {
    console.warn('  Wikidata SPARQL unavailable, continuing with OSM only:', String(e).slice(0, 100));
    return [];
  }
}

export interface WikiExtract {
  lang: 'en' | 'de';
  title: string;
  url: string;
  extract: string;
}

export async function wikipediaIntro(title: string, lang: 'en' | 'de'): Promise<WikiExtract | null> {
  const url =
    `https://${lang}.wikipedia.org/w/api.php?` +
    qs({action: 'query', prop: 'extracts', exintro: 1, explaintext: 1, redirects: 1, titles: title, format: 'json'});
  const res = await fetchJson<any>(url);
  const page = Object.values<any>(res.query?.pages ?? {})[0];
  if (!page?.extract) return null;
  return {
    lang,
    title: page.title,
    url: `https://${lang}.wikipedia.org/wiki/${encodeURIComponent(page.title.replace(/ /g, '_'))}`,
    extract: page.extract,
  };
}

/**
 * Pick a short, factual sentence from an article intro (no rewriting = no
 * invented facts). Prefers sentences with a year, superlative or "built".
 */
export function pickFact(extract: string, maxLen = 170): string | undefined {
  const clean = extract
    .replace(/\s*\([^()]*\)/g, '') // drop parentheticals (pronunciations etc.)
    .replace(/\s+/g, ' ')
    .trim();
  // Split into sentences, but not after abbreviations such as "St." or "Dr." ("Along with St. Lorenz, …")
  const sentences = clean
    .split(/(?<!\b(?:St|Sts|Dr|Hl|Mt|Ft|ca|bzw|Nr|Jh|Mr|Mrs|Ms|vs|No|Prof|Bf|Hbf)\.)(?<=[.!?])\s+(?=[A-ZÄÖÜ])/)
    .map((s) => s.trim());
  const ok = sentences.filter((s) => s.length >= 40 && s.length <= maxLen);
  const score = (s: string) =>
    (/\b(1[0-9]{3}|20[0-2][0-9])\b/.test(s) ? 3 : 0) +
    (/oldest|largest|tallest|first|only|ältest|größt|erste|einzig|famous|bekannt/i.test(s) ? 3 : 0) +
    (/built|founded|erbaut|errichtet|gegründet|constructed/i.test(s) ? 2 : 0) -
    (/ is a | ist ein| ist eine/.test(s) ? 1 : 0);
  const best = [...ok].sort((a, b) => score(b) - score(a))[0];
  return best ?? (sentences[0] && sentences[0].length <= maxLen + 40 ? sentences[0] : undefined);
}
