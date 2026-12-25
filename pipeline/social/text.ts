// Builds the text of each platform package from the episode data and its copy file.
import type {EpisodeData, Stop} from '../../src/types';
import type {CalendarEntry, EpisodeCopy, PackageText, Platform} from './types';

const km = (m: number) => `${(m / 1000).toFixed(1)} km`;
const dur = (min: number) => {
  const h = Math.floor(min / 60);
  const m = Math.round(min % 60);
  return h ? `${h} h${m ? ` ${m} min` : ''}` : `${m} min`;
};
export const tag = (s: string) => '#' + s.toLowerCase().replace(/ß/g, 'ss').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]/g, '');
const sights = (d: EpisodeData) => d.stops.filter((s) => s.kind === 'sight');
const cleanArtist = (a: string) => a.replace(/^Photo: /, '').replace(/^No machine-readable author provided\. /, '').replace(/^The original uploader was /, '').replace(/ at German Wikipedia\.?$/, '').replace(/ assumed \(b.*$/, '').replace(/,? *(https?:\/\/|www\.)\S+$/, '');

export const photoCredit = (s: Stop) => (s.photo ? `Photo: ${cleanArtist(s.photo.artist)} · ${s.photo.license} · Wikimedia Commons` : '');

/** Every photo author with licence, in one line per licence family (short enough for a caption). */
export function creditLine(d: EpisodeData): string {
  const by = new Map<string, Set<string>>();
  for (const s of sights(d)) {
    if (!s.photo) continue;
    const l = s.photo.license;
    by.set(l, (by.get(l) ?? new Set()).add(cleanArtist(s.photo.artist)));
  }
  return [...by].map(([l, a]) => `${[...a].join(', ')} (${l})`).join('; ');
}

const stopsLine = (d: EpisodeData) => `Stops: ${sights(d).map((s) => s.name).join(', ')}.`;
/** One short line without links. The photo author and licence are also on screen in the video. */
const creditsLine = (d: EpisodeData) => `Photos: ${creditLine(d)}, Wikimedia Commons. Map © OpenStreetMap contributors.${d.narration ? ' AI voice.' : ''}`;

export function buildText(d: EpisodeData, c: EpisodeCopy, p: Platform, entry: CalendarEntry | null): PackageText {
  const t = d.totals;
  const list = sights(d);
  const slot = entry?.posts[p] ?? null;
  const totals = `${t.stops} stops · ${km(t.distanceM)} on foot · ${dur(t.walkMinutes)} walking`;
  const base = {hook: c[p].hook, cta: c[p].cta, pinned: c[p].pinned, keywords: c.keywords, slot, title: c[p].title};

  if (p === 'instagram') {
    const hashtags = c.instagram.tags.map(tag);
    return {
      ...base,
      hashtags,
      caption: [
        c.instagram.title, '', c.instagram.lead, '',
        stopsLine(d), '', c.instagram.cta, '', creditsLine(d), '',
        hashtags.join(' '),
      ].filter((l, i, a) => !(l === '' && a[i - 1] === '')).join('\n'),
      description: `Reel. Alt text: walking route through ${d.city} on a dark map, starting at the railway station, with real photos of ${list.slice(0, 3).map((s) => s.name).join(', ')} and ${list.length - 3} more stops.`,
    };
  }
  if (p === 'tiktok') {
    const hashtags = c.tiktok.tags.map(tag);
    return {
      ...base,
      hashtags,
      caption: [`${c.tiktok.title} ${c.tiktok.lead}`, c.tiktok.cta, `${km(t.distanceM)}, ${t.stops} stops, from the station.`, creditsLine(d), hashtags.join(' ')].join('\n'),
      description: `Search phrases to say, show or type: ${c.keywords.slice(0, 4).join(' | ')}`,
    };
  }
  const hashtags = c.youtube.tags.map(tag);
  return {
    ...base,
    titleB: c.youtube.titleB,
    hashtags,
    caption: c.youtube.title,
    description: [
      c.youtube.lead, '',
      stopsLine(d), totals, '', c.youtube.cta, '', creditsLine(d), '',
      hashtags.join(' '),
    ].filter((l, i, a) => !(l === '' && a[i - 1] === '')).join('\n'),
  };
}
