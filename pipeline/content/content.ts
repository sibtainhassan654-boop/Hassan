// Narration script, subtitles (SRT/VTT), Instagram caption, hashtags and the
// source/attribution file. Every claim comes from the researched data.
import type {EpisodeData} from '../../src/types';
import {buildTimeline, FPS, LEAD} from '../../src/lib/timeline';
import type {Research} from '../research/itinerary';

const km = (m: number) => (m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1)} km`);
const dur = (min: number, de: boolean) => {
  const h = Math.floor(min / 60);
  const m = Math.round(min % 60);
  return h ? `${h}${de ? ' Std' : ' h'}${m ? ` ${m} min` : ''}` : `${m} min`;
};

export interface Cue {
  start: number; // seconds
  end: number;
  text: string;
}

/** First clause of a fact – short enough to speak while the card is on screen. */
const firstClause = (f?: string) => {
  if (!f) return '';
  const c = f.split(/\s[–—-]\s|;\s/)[0].trim().replace(/[,:]$/, '');
  return /[.!?]$/.test(c) ? c : c + '.';
};

/** Make text pleasant to hear (TTS) without changing its meaning. */
const ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' ');
const TENS = 'twenty thirty forty fifty sixty seventy eighty ninety'.split(' ');
const twoDigits = (n: number) => (n < 20 ? ONES[n] : TENS[Math.floor(n / 10) - 2] + (n % 10 ? `-${ONES[n % 10]}` : ''));

/** 1944 -> "nineteen forty-four": voices read years more clearly as words than as digits. */
export function yearInWords(y: number): string {
  const [a, b] = [Math.floor(y / 100), y % 100];
  if (y >= 2000 && y < 2010) return b ? `two thousand and ${ONES[b]}` : 'two thousand';
  return `${twoDigits(a)} ${b === 0 ? 'hundred' : b < 10 ? `oh ${ONES[b]}` : twoDigits(b)}`;
}

/** 1500 -> "one thousand five hundred", 23000 -> "twenty-three thousand": the voice misread "1,500" as "5,500". */
export function thousandsInWords(n: number): string {
  const below = (x: number): string => {
    const h = Math.floor(x / 100); const r = x % 100;
    return [h ? `${ONES[h]} hundred` : '', r ? twoDigits(r) : ''].filter(Boolean).join(' and ');
  };
  const t = Math.floor(n / 1000); const r = n % 1000;
  return `${below(t)} thousand${r ? (r < 100 ? ' and ' : ' ') + below(r) : ''}`;
}

/** Names the voice gets wrong, spelled the way they sound. The screen and the subtitles keep the real name. */
const SAY: Record<string, string> = {Weiden: 'Vyden', Gendarmenmarkt: 'Zhandarmenmarkt', Balthasar: 'Balthazar', Hannover: 'Hanover'};

const STOP_NUMBERS = ['', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
export const speakable = (t: string) =>
  t
    // the voice mumbles a digit before some names, but says the word clearly
    .replace(/^Stop (\d+):/, (m, n) => (STOP_NUMBERS[+n] ? `Stop ${STOP_NUMBERS[+n]}:` : m))
    .replace(/(?<![\d,.])(\d{1,3}),(\d{3})(?![\d,]|\.\d)/g, (_, a, b) => thousandsInWords(Number(a + b)))
    .replace(/\b[A-ZÄÖÜ][a-zäöüß]+\b/g, (w) => SAY[w] ?? w)
    // years only: digits after "in", "since", ... that are not a measurement
    .replace(/\b(in|since|until|from|to|by|of|the|around) (1\d{3}|20\d{2})(s?)\b(?! (?:metres|steps|years|people|kilometres))/gi, (_, w, y, s) => {
      const words = yearInWords(Number(y));
      return `${w} ${s ? words.replace(/y$/, 'ie') + 's' : words}`;
    })
    .replace(/\s*\([^)]*\)/g, '')
    .replace(/\bSt\. /g, 'Saint ')
    .replace(/(\d+(?:\.\d)?) km\b/g, '$1 kilometres')
    .replace(/\b(\d+) min\b/g, (_, n) => `${n} minute${n === '1' ? '' : 's'}`)
    .replace(/\b(\d+) h\b/g, (_, n) => `${n} hour${n === '1' ? '' : 's'}`)
    .replace(/€(\d+)/g, '$1 euros')
    .replace(/(\d{4})–(\d{4})/g, '$1 to $2');

const overviewLine = (data: EpisodeData) => data.strings.overview ?? (data.language === 'de' ? 'Hier ist die komplette Route.' : 'Here is the complete route.');

export function narrationCues(data: EpisodeData): Cue[] {
  const de = data.language === 'de';
  const tl = buildTimeline(data);
  const cues: Cue[] = [];
  const sec = (f: number) => f / FPS;
  const station = data.stops[0].name.replace(/\s*\([^)]*\)/, '');
  for (const seg of tl.segments) {
    const s = sec(seg.start);
    const e = sec(seg.end);
    if (seg.kind === 'intro') {
      cues.push({start: s + 0.6, end: s + (e - s) * 0.6, text: data.strings.hook});
      cues.push({
        start: s + (e - s) * 0.62,
        end: e,
        text: de ? `Wir starten am Bahnhof ${station}.` : `We start at ${station} station.`,
      });
    } else if (seg.kind === 'travel') {
      // one line per stop: from the start of the walk to the end of its card
      const leg = data.legs[seg.leg!];
      const to = data.stops[leg.to];
      const card = tl.segments.find((x) => x.kind === 'card' && x.stop === leg.to)!;
      const walk = Math.max(1, Math.round(leg.durationS / 60));
      const head = de ? `Stopp ${to.number}: ${to.name}, ${walk} Minuten zu Fuß.` : `Stop ${to.number}: ${to.name}, ${walk} minute${walk === 1 ? '' : 's'} on foot.`;
      const clause = firstClause(to.fact);
      cues.push({start: s + 0.2, end: sec(card.end) - 0.3, text: clause ? `${head} ${clause}` : head});
    } else if (seg.kind === 'outro-overview') {
      cues.push({start: s + 0.3, end: e, text: overviewLine(data)});
    } else if (seg.kind === 'outro-stats') {
      const t = data.totals;
      cues.push({
        start: s + 0.3,
        end: e,
        text: de
          ? `${t.stops} Stopps, ${km(t.distanceM)} zu Fuß, etwa ${dur(t.walkMinutes, true)} Gehzeit und ${dur(t.tripMinutes, true)} insgesamt.`
          : `${t.stops} stops, ${km(t.distanceM)} on foot, about ${dur(t.walkMinutes, false)} of walking and ${dur(t.tripMinutes, false)} in total.`,
      });
    } else if (seg.kind === 'outro-cta') {
      cues.push({start: s + 0.2, end: e - 0.1, text: data.strings.cta});
    }
  }
  return cues;
}

export interface SpokenLines {
  hook: string;
  start: string;
  /** Per leg: "Stop N: name, M minutes on foot." and the version without the walking time. */
  heads: string[];
  shortHeads: string[];
  /** Per leg: the fact shown on the card ('' = none). */
  facts: string[];
  overview: string;
  stats: string;
  cta: string;
}

/** The narration as separate lines, so each one can be recorded, measured and tied to its scene. */
export function spokenLines(data: EpisodeData): SpokenLines {
  const de = data.language === 'de';
  const t = data.totals;
  const station = data.stops[0].name.replace(/\s*\([^)]*\)/, '');
  const stops = data.legs.map((l) => ({to: data.stops[l.to], walk: Math.max(1, Math.round(l.durationS / 60))}));
  const label = (n: number, name: string) => `${de ? 'Stopp' : 'Stop'} ${n}: ${name}`;
  return {
    hook: data.strings.hook,
    start: de
      ? `Wir starten am Bahnhof ${station}.`
      : /hauptbahnhof/i.test(station)
        ? `We start at ${data.city}'s main railway station.`
        : `We start at ${station} station.`,
    heads: stops.map(({to, walk}) => `${label(to.number, to.name)}, ${walk} ${de ? (walk === 1 ? 'Minute' : 'Minuten') : walk === 1 ? 'minute' : 'minutes'} ${de ? 'zu Fuß' : 'on foot'}.`),
    shortHeads: stops.map(({to}) => `${label(to.number, to.name)}.`),
    facts: stops.map(({to}) => to.spokenFact ?? firstClause(to.fact)),
    overview: overviewLine(data),
    // walking time is on screen, so it is not read out
    stats: de
      ? `${t.stops} Stopps, ${km(t.distanceM)} zu Fuß, ${dur(t.tripMinutes, true)} insgesamt.`
      : `${t.stops} stops, ${km(t.distanceM)} on foot, ${dur(t.tripMinutes, false)} in total.`,
    cta: data.strings.cta,
  };
}

/** Exact start/end of every recorded line on the voiced timeline (needs data.speech). */
export function voicedCues(data: EpisodeData, lines: SpokenLines): Cue[] {
  const sp = data.speech!;
  const tl = buildTimeline(data);
  const cues: Cue[] = [];
  const add = (start: number, len: number, text: string) => {
    if (len > 0 && text) cues.push({start, end: start + len, text});
  };
  let leg = -1;
  for (const seg of tl.segments) {
    const s = seg.start / FPS;
    if (seg.kind === 'intro') {
      add(s + LEAD.hook, sp.hook, lines.hook);
      add(s + LEAD.hook + sp.hook + LEAD.between, sp.start, lines.start);
    } else if (seg.kind === 'travel') {
      leg = seg.leg!;
      add(s + LEAD.head, sp.heads[leg], lines.heads[leg]);
    } else if (seg.kind === 'card') add(s + LEAD.fact, sp.facts[leg], lines.facts[leg]);
    else if (seg.kind === 'outro-overview') add(s + LEAD.outro, sp.overview, lines.overview);
    else if (seg.kind === 'outro-stats') add(s + LEAD.outro, sp.stats, lines.stats);
    else if (seg.kind === 'outro-cta') add(s + LEAD.outro, sp.cta, lines.cta);
  }
  return cues;
}

const ts = (t: number, sep: ',' | '.') => {
  const ms = Math.round(t * 1000);
  const h = Math.floor(ms / 3600000);
  const m = Math.floor((ms % 3600000) / 60000);
  const s = Math.floor((ms % 60000) / 1000);
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}${sep}${String(ms % 1000).padStart(3, '0')}`;
};

/** Split long narration into readable 2-line subtitle chunks. */
const chunk = (c: Cue, maxChars = 84): Cue[] => {
  const words = c.text.split(' ');
  const parts: string[] = [];
  let cur = '';
  for (const w of words) {
    if ((cur + ' ' + w).trim().length > maxChars && cur) {
      parts.push(cur.trim());
      cur = w;
    } else cur += ' ' + w;
  }
  if (cur.trim()) parts.push(cur.trim());
  const total = parts.reduce((a, p) => a + p.length, 0);
  let t = c.start;
  return parts.map((p) => {
    const d = ((c.end - c.start) * p.length) / total;
    const cue = {start: t, end: t + d, text: p};
    t += d;
    return cue;
  });
};

export const toSrt = (cues: Cue[]) =>
  cues
    .flatMap((c) => chunk(c))
    .map((c, i) => `${i + 1}\n${ts(c.start, ',')} --> ${ts(c.end, ',')}\n${c.text}\n`)
    .join('\n');

export const toVtt = (cues: Cue[]) =>
  'WEBVTT\n\n' +
  cues
    .flatMap((c) => chunk(c))
    .map((c) => `${ts(c.start, '.')} --> ${ts(c.end, '.')}\n${c.text}\n`)
    .join('\n');

export function scriptMarkdown(data: EpisodeData, cues: Cue[]): string {
  return [
    `# Narration script – ${data.city} (${data.language.toUpperCase()}, ${data.mode}, ${data.length})`,
    '',
    '| Time | Line |',
    '|---|---|',
    ...cues.map((c) => `| ${ts(c.start, '.').slice(3, 9)} | ${c.text.replace(/\|/g, '/')} |`),
    '',
  ].join('\n');
}

export function hashtags(data: EpisodeData): string[] {
  const city = data.city.replace(/[^\p{L}\p{N}]/gu, '');
  const base = data.language === 'de'
    ? ['Deutschland', 'Reisetipps', 'Städtereise', 'Stadtrundgang', 'Bayern', 'Wochenendtrip', 'Reiseroute']
    : ['Germany', 'GermanyTravel', 'VisitGermany', 'TravelGermany', 'Itinerary', 'WalkingTour', 'EuropeTravel', 'HiddenGemsOfGermany', 'TravelTips', 'DayTrip'];
  const mode: Record<string, string[]> = {
    christmas: ['Weihnachtsmarkt', 'ChristmasMarket', 'GermanChristmasMarket'],
    photography: ['PhotoSpots', 'TravelPhotography', 'Instagrammable'],
    'hidden-gems': ['HiddenGems', 'OffTheBeatenPath'],
    budget: ['BudgetTravel', 'FreeThingsToDo'],
    classic: ['OldTown', 'Altstadt'],
  };
  const region = data.region.split(/[·,]/).map((r) => r.trim().replace(/\s+/g, '')).filter(Boolean);
  return [...new Set([city, `${city}Germany`, ...region, ...mode[data.mode], ...base])].slice(0, 22).map((h) => `#${h}`);
}

export function caption(data: EpisodeData, r: Research): string {
  const de = data.language === 'de';
  const t = data.totals;
  const lines: string[] = [];
  lines.push(`${data.strings.hook} 🚶‍♀️✨`);
  lines.push('');
  lines.push(de ? `📍 Start: ${data.stops[0].name}` : `📍 Start: ${data.stops[0].name}`);
  for (const s of data.stops.filter((x) => x.kind !== 'start')) {
    const fee = s.entry?.status === 'free' ? (de ? 'frei' : 'free') : s.entry?.status === 'paid' ? s.entry.price ?? (de ? 'kostenpflichtig' : 'paid') : '';
    lines.push(`${s.number}️⃣ ${s.name} – ${s.visitMinutes} min${fee ? ` · ${fee}` : ''}${s.photoSpot ? ' 📸' : ''}`);
  }
  if (r.food[0]) lines.push(de ? `🍽️ Optionaler Essensstopp: ${r.food[0].name}` : `🍽️ Optional food stop: ${r.food[0].name}`);
  lines.push('');
  lines.push(`🥾 ${km(t.distanceM)} · ⏱️ ${dur(t.walkMinutes, de)} ${de ? 'Gehzeit' : 'walking'} · 🗓️ ${dur(t.tripMinutes, de)} ${de ? 'gesamt' : 'total'}`);
  lines.push(
    de
      ? `💶 Eintritte: €${t.entryFeesEur}${t.unverifiedFees ? ` (+${t.unverifiedFees} vor Ort prüfen)` : ''}${t.foodEstimateEur ? ` · Essen ca. €${t.foodEstimateEur[0]}–${t.foodEstimateEur[1]}` : ''}`
      : `💶 Entry fees: €${t.entryFeesEur}${t.unverifiedFees ? ` (+${t.unverifiedFees} to check on site)` : ''}${t.foodEstimateEur ? ` · food approx. €${t.foodEstimateEur[0]}–${t.foodEstimateEur[1]}` : ''}`,
  );
  lines.push('');
  lines.push(de ? '🔖 Speichern für deine nächste Deutschlandreise!' : `🔖 ${data.strings.cta}`);
  lines.push(de ? 'Öffnungszeiten & Preise vor dem Besuch prüfen.' : 'Opening hours & prices can change – check before you go.');
  lines.push('');
  lines.push(de ? 'Karte © OpenStreetMap-Mitwirkende · Fotos: Wikimedia Commons (Credits im Video)' : 'Map © OpenStreetMap contributors · Photos: Wikimedia Commons (credits in video)');
  lines.push('');
  lines.push(hashtags(data).join(' '));
  return lines.join('\n');
}

export function attributionMarkdown(data: EpisodeData, r: Research): string {
  const out: string[] = [];
  out.push(`# Sources & attribution – ${data.city}`);
  out.push('');
  out.push(`Generated ${data.generatedAt}. Mode: ${data.mode}, length: ${data.length}, language: ${data.language}.`);
  out.push('');
  out.push('## Map data');
  out.push('- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the [ODbL](https://opendatacommons.org/licenses/odbl/).');
  out.push('- Vector tiles: [OpenFreeMap](https://openfreemap.org) using the [OpenMapTiles](https://openmaptiles.org) schema (© OpenMapTiles).');
  out.push('- Map rendering: [MapLibre GL JS](https://maplibre.org) (BSD-3-Clause). Map style: original "Night Gold" style (this project).');
  out.push(`- Walking routes: ${r.routingProvider.includes('openrouteservice') ? '[openrouteservice](https://openrouteservice.org) © HeiGIT gGmbH, routing data © OpenStreetMap contributors' : '[OSRM](https://project-osrm.org) foot profile hosted by [FOSSGIS e.V.](https://routing.openstreetmap.de), data © OpenStreetMap contributors'}.`);
  out.push('- Geocoding: [Nominatim](https://nominatim.openstreetmap.org) · POI queries: Overpass API.');
  out.push('');
  if (data.narration) {
    out.push('## Narration');
    const eng = data.narration.engine ?? '';
    out.push(
      eng.startsWith('Chatterbox')
        ? `- Synthetic (AI text-to-speech) voice generated offline with [Chatterbox TTS](https://github.com/resemble-ai/chatterbox) by Resemble AI (MIT)${eng.includes('cloned') ? ', cloned from a reference recording used with the speaker\'s authorisation' : ', built-in voice'}. The audio carries Resemble's inaudible Perth watermark identifying it as AI-generated.`
        : eng.startsWith('Qwen3')
          ? `- Synthetic (AI text-to-speech) voice ${eng} generated offline with [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) (Apache-2.0).`
        : eng.startsWith('Kokoro')
          ? `- Synthetic (AI text-to-speech) voice ${eng} generated offline with [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache-2.0) via [kokoro-js](https://github.com/hexgrad/kokoro) (Apache-2.0).`
          : `- Synthetic (AI text-to-speech) voice ${eng} generated offline with [Piper](https://github.com/rhasspy/piper) (MIT).`,
    );
    out.push('');
  }
  out.push('## Photographs (Wikimedia Commons)');
  out.push('');
  out.push('| Stop | File | Author | Licence | Source |');
  out.push('|---|---|---|---|---|');
  for (const s of data.stops) {
    if (!s.photo) continue;
    const p = s.photo;
    out.push(`| ${s.number}. ${s.name} | ${p.title.replace('File:', '')} | ${p.artist} | ${p.licenseUrl ? `[${p.license}](${p.licenseUrl})` : p.license} | [Commons](${p.sourceUrl}) |`);
  }
  out.push('');
  const clips = data.stops.filter((s) => s.clip);
  if (clips.length) {
    out.push(`Own footage (no Wikimedia photo in the video): ${clips.map((s) => `${s.number}. ${s.name}`).join(', ')}. A photo listed above for these stops is only used on covers and in the opener.`);
    out.push('');
  }
  out.push('Photos are used unmodified except for scaling/cropping and an animated zoom ("Ken Burns" effect) in the video.');
  out.push('');
  out.push('## Facts, opening hours and prices');
  out.push('');
  for (const s of data.stops) {
    if (s.kind === 'start') continue;
    out.push(`### ${s.number}. ${s.name}`);
    if (s.fact) out.push(`- Fact: “${s.fact}” — ${s.factSource ? `[${s.factSource.label}](${s.factSource.url}) (retrieved ${s.factSource.retrieved})` : 'source missing'}`);
    if (s.entry) {
      const e = s.entry;
      out.push(`- Entry: ${e.status}${e.price ? ` (${e.price})` : ''}${e.note ? ` – ${e.note}` : ''}${e.source ? ` — [${e.source.label}](${e.source.url}) (checked ${e.source.retrieved})` : ''}`);
    }
    if (s.openingHours) out.push(`- Opening hours: \`${s.openingHours}\`${s.openingHoursSource ? ` — [${s.openingHoursSource.label}](${s.openingHoursSource.url})` : ''}`);
    if (s.osm) out.push(`- OSM: https://www.openstreetmap.org/${s.osm.type}/${s.osm.id}`);
    if (s.wikidata) out.push(`- Wikidata: https://www.wikidata.org/wiki/${s.wikidata}`);
    out.push('');
  }
  out.push('Text facts quoted from Wikipedia are available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).');
  out.push('');
  if (r.food.length) {
    out.push('## Optional food stops (from OpenStreetMap, not endorsements)');
    for (const f of r.food) out.push(`- ${f.name} (${f.amenity}${f.cuisine ? `, ${f.cuisine}` : ''}) – ${f.osmUrl}`);
    out.push('');
  }
  out.push('## Other sources');
  for (const s of r.sources) out.push(`- [${s.label}](${s.url}) (retrieved ${s.retrieved})`);
  if (r.warnings.length) {
    out.push('');
    out.push('## Research warnings');
    for (const w of r.warnings) out.push(`- ${w}`);
  }
  out.push('');
  out.push('Fonts: Playfair Display & Inter (SIL Open Font License). Video made with Remotion.');
  return out.join('\n');
}
