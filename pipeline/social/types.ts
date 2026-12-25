import type {EpisodeData} from '../../src/types';

export type Platform = 'instagram' | 'tiktok' | 'youtube';
export const PLATFORMS: Platform[] = ['instagram', 'tiktok', 'youtube'];

/** Hand-written (or agent-written) lines for one episode: social/copy/<episode>.json */
export interface EpisodeCopy {
  /** Spoken + on-screen first line for the next render of this episode. Must be covered by a sourced fact. */
  spokenHook?: string;
  /** Said and shown while the whole route appears, instead of "Here is the complete route." Sourced facts only. */
  spokenOverview?: string;
  /** Last line: a question about this place or a hint at the next one in calendar.json. Sourced facts only. */
  spokenCta?: string;
  /** Stop names shown after the hook photo in the opener. */
  photos: string[];
  /** Horizontal crop position of wide photos, e.g. {"Stone Bridge": "0%"}. Default 50%. */
  focus?: Record<string, string>;
  keywords: string[];
  instagram: {/** the stop the hook talks about: cover and first photo */ photo: string; hook: string; cover: string; title: string; lead: string; cta: string; pinned: string; tags: string[]};
  tiktok: {/** the stop the hook talks about: cover and first photo */ photo: string; hook: string; cover: string; title: string; lead: string; cta: string; pinned: string; tags: string[]};
  youtube: {/** the stop the hook talks about: cover and first photo */ photo: string; hook: string; cover: string; title: string; titleB: string; lead: string; cta: string; pinned: string; tags: string[]};
}

export interface Slot {
  date: string;
  time: string;
}

export interface CalendarEntry {
  no: number;
  week: number;
  episode: string;
  place: string;
  series: string;
  angle: string;
  flags: string;
  /** Already online: never render it or rebuild its package again. */
  published?: boolean;
  posts: Record<Platform, Slot>;
}

export interface Brand {
  name: string;
  handle: string;
  contact?: string;
}

export interface CoverProps {
  photo: string;
  focus: string;
  credit: string;
  headline: string;
  eyebrow: string;
  brand: string;
  variant: 'A' | 'B';
  /** instagram keeps everything inside the 3:4 profile-grid crop; tiktok keeps the lower left free for the view count */
  platform: Platform | 'landscape';
}

export interface OpenerProps {
  photos: {file: string; credit: string; focus: string; name: string}[];
  hook: string;
  eyebrow: string;
  brand: string;
  frames: number;
}

export interface PackageText {
  title: string;
  titleB?: string;
  caption: string;
  description: string;
  hashtags: string[];
  keywords: string[];
  hook: string;
  cta: string;
  pinned: string;
  slot: Slot | null;
}

export type Episode = EpisodeData;
