// Episode folder name: town, tour focus, length, language (classic, one-day and English are not written out).
import {slugify} from '../research/itinerary';
import type {Language, TourMode, TripLength} from '../../src/types';

export const episodeId = (city: string, mode: TourMode, length: TripLength, language: Language = 'en') =>
  [slugify(city), mode !== 'classic' && mode, length !== 'one-day' && length, language !== 'en' && language].filter(Boolean).join('-');

const MODES: TourMode[] = ['christmas', 'hidden-gems', 'photography', 'budget'];
const LENGTHS: TripLength[] = ['half-day', 'one-day', 'two-day'];
/** The same name from the flags in social/calendar.json, e.g. ["--hidden-gems"] */
export function episodeIdOf(city: string, flags: string[]): string {
  const f = flags.map((x) => x.replace(/^--/, ''));
  const unknown = f.filter((x) => ![...MODES, ...LENGTHS].includes(x as never));
  if (unknown.length) throw new Error(`Unknown flag in calendar.json for ${city}: ${unknown.join(', ')}`);
  return episodeId(city, MODES.find((m) => f.includes(m)) ?? 'classic', LENGTHS.find((l) => f.includes(l)) ?? 'one-day');
}
