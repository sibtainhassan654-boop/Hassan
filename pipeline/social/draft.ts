// First draft of a copy file for a new episode. It is marked as a draft on purpose:
// posts written from one template are what YouTube calls "mass-produced".
import type {EpisodeData} from '../../src/types';
import type {EpisodeCopy} from './types';

/** Facts that make a stranger stop scrolling: superlatives, oddities, ruin and rebirth. */
const STRONG = /\b(only|oldest|largest|tallest|first|last|never|destroyed|ruin|prison|island|river|secret|pope|emperor|roman|unesco|world|looks like|until)\b/gi;
export const factScore = (f = '') => (f.match(STRONG)?.length ?? 0) * 10 - Math.max(0, f.length - 60) / 10;

export function draftCopy(d: EpisodeData, angle?: string): EpisodeCopy & {draft: true} {
  const s = d.stops.filter((x) => x.kind === 'sight');
  const spoken = (x: (typeof s)[number]) => x.spokenFact ?? x.fact?.split(/(?<=[.!?])\s/)[0] ?? x.name;
  const ranked = [...s].filter((x) => x.photo).sort((a, b) => factScore(spoken(b)) - factScore(spoken(a)));
  if (!ranked.length) throw new Error(`No photos in ${d.slug}, cannot draft its posts`);
  const [a, b, c] = [ranked[0], ranked[1] ?? ranked[0], ranked[2] ?? ranked[0]];
  const kmTxt = (d.totals.distanceM / 1000).toFixed(1);
  const city = d.city;
  const what = {classic: 'walking route', 'hidden-gems': 'hidden gems', photography: 'photo spots', christmas: 'Christmas market', budget: 'free things to do'}[d.mode];
  return {
    draft: true,
    spokenHook: `${a.name}, ${city}. ${spoken(a)}`,
    photos: ranked.filter((x) => x.photo).slice(0, 3).map((x) => x.name),
    keywords: [`${city} ${what}`, `one day in ${city}`, `things to do in ${city}`, `${city} old town`, `${city} day trip`, `${city} Germany`],
    instagram: {
      photo: a.name, hook: spoken(a), cover: a.name, title: `${city}: ${angle ?? spoken(a)}`,
      lead: `${b.name}. ${spoken(b)}`, cta: `Send this to the person you would take to ${city}.`,
      pinned: `Which stop would you skip, and which one gets a full hour?`, tags: [city, `${city}Germany`, d.region.split(/[·,]/)[0], what, 'GermanyTravel'],
    },
    tiktok: {
      photo: b.name, hook: spoken(b), cover: `${city} on foot`, title: `${s.length} stops in ${city}, all on foot.`,
      lead: spoken(c), cta: `Have you been to ${city}? Tell me what is missing.`,
      pinned: `Next town: you choose. Write one name.`, tags: [city, `${city}Germany`, 'GermanyTravel', what],
    },
    youtube: {
      photo: c.name, hook: spoken(c), cover: `${kmTxt} km, ${s.length} stops`, title: `${city} in ${d.length === 'half-day' ? 'Half a Day' : d.length === 'two-day' ? 'Two Days' : 'One Day'}: ${s.length} Stops from the Station`,
      titleB: `${city} ${what}: ${a.name} and ${s.length - 1} more`, lead: `${city} ${what}, starting at the railway station. ${spoken(a)}`,
      cta: `Subscribe for the next town on the line.`, pinned: `Full list with sources is in the description. Which town should be next?`, tags: [city, 'Germany', 'Shorts'],
    },
  };
}
