// The three lines that make an episode sound like its own video: hook, route overview, ending.
// They come from social/copy/<episode>.json and are used for the voice, the screen and the subtitles.
import type {EpisodeData} from '../../src/types';
import type {EpisodeCopy} from './types';

export type SpokenCopy = Pick<EpisodeCopy, 'spokenHook' | 'spokenOverview' | 'spokenCta'> & {draft?: boolean};

/** What an English episode says when its copy file has no own line. */
export const STANDARD = {overview: 'Here is the complete route.', cta: 'Save this itinerary for your next Germany trip.'};

/** Why a final render must not start, or null. Previews and --no-render never ask. */
export function finalRenderProblem(episodeId: string, language: string, copy: SpokenCopy | null): string | null {
  if (language !== 'en') return null;
  const file = `social/copy/${episodeId}.json`;
  if (!copy) return `${file} is missing. Run with --no-render first (this writes a draft), then rewrite it.`;
  if (copy.draft) return `${file} is still an automatic draft. Rewrite it, delete the "draft" line and render again.`;
  if (!copy.spokenHook?.trim()) return `${file} has no "spokenHook". Add the first line of this episode and render again.`;
  return null;
}

/** Put the episode's own lines into the render data. German episodes keep the standard lines. */
export function applySpoken(data: EpisodeData, copy: SpokenCopy | null): EpisodeData {
  if (data.language !== 'en' || !copy) return data;
  const s = data.strings;
  if (copy.spokenHook) s.hook = copy.spokenHook;
  s.cta = copy.spokenCta || STANDARD.cta;
  if (copy.spokenOverview) s.overview = copy.spokenOverview;
  else delete s.overview;
  return data;
}

export type SpokenKey = 'hook' | 'overview' | 'cta';
export const SPOKEN_LABEL: Record<SpokenKey, string> = {hook: 'Spoken hook', overview: 'Overview line', cta: 'Ending'};

/** The lines an episode is going to say; undefined = no own hook yet. */
export const spokenOf = (c: SpokenCopy): Record<SpokenKey, string | undefined> => ({
  hook: c.spokenHook,
  overview: c.spokenOverview || STANDARD.overview,
  cta: c.spokenCta || STANDARD.cta,
});
