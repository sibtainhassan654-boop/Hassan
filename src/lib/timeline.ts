// Single source of truth for the episode's timing. Used by the Remotion
// composition (calculateMetadata + rendering) AND by the pipeline (subtitles,
// narration), so text and animation always line up.

import type {EpisodeData} from '../types';

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;

export type SegmentKind =
  | 'intro'
  | 'travel'
  | 'arrive'
  | 'card'
  | 'outro-overview'
  | 'outro-stats'
  | 'outro-cta';

export interface Segment {
  kind: SegmentKind;
  start: number; // frame (inclusive)
  end: number; // frame (exclusive)
  /** stop index (into data.stops) the segment is about */
  stop?: number;
  /** leg index (into data.legs) for travel segments */
  leg?: number;
}

export interface Timeline {
  segments: Segment[];
  durationInFrames: number;
}

const INTRO = 6 * FPS;
const ARRIVE = 18;
const CARD_BASE = 4.4 * FPS;
const OUTRO_OVERVIEW = 3 * FPS;
const OUTRO_STATS = 7 * FPS;
const OUTRO_CTA = 3.5 * FPS;

const travelBase = (distanceM: number) =>
  // 2.3 s minimum, grows with distance, capped at 4 s
  Math.round(2.3 * FPS + Math.min(1.7 * FPS, distanceM / 18));

export const buildTimeline = (data: Pick<EpisodeData, 'legs' | 'targetSeconds'>): Timeline => {
  const fixed = INTRO + OUTRO_OVERVIEW + OUTRO_STATS + OUTRO_CTA;
  const legs = data.legs;
  const flexBase = legs.reduce((s, l) => s + travelBase(l.distanceM) + ARRIVE + CARD_BASE, 0);
  const target = Math.min(90, Math.max(60, data.targetSeconds || 75)) * FPS;
  const scale = flexBase > 0 ? Math.min(1.35, Math.max(0.7, (target - fixed) / flexBase)) : 1;

  const segments: Segment[] = [];
  let t = 0;
  const push = (kind: SegmentKind, len: number, extra: Partial<Segment> = {}) => {
    const l = Math.max(1, Math.round(len));
    segments.push({kind, start: t, end: t + l, ...extra});
    t += l;
  };

  push('intro', INTRO, {stop: 0});
  legs.forEach((leg, i) => {
    push('travel', travelBase(leg.distanceM) * scale, {leg: i, stop: leg.to});
    push('arrive', ARRIVE, {stop: leg.to});
    push('card', CARD_BASE * scale, {stop: leg.to});
  });
  push('outro-overview', OUTRO_OVERVIEW);
  push('outro-stats', OUTRO_STATS);
  push('outro-cta', OUTRO_CTA);

  return {segments, durationInFrames: t};
};

export const segmentAt = (tl: Timeline, frame: number): {seg: Segment; index: number; progress: number} => {
  let index = tl.segments.findIndex((s) => frame >= s.start && frame < s.end);
  if (index === -1) index = frame < 0 ? 0 : tl.segments.length - 1;
  const seg = tl.segments[index];
  const progress = Math.min(1, Math.max(0, (frame - seg.start) / Math.max(1, seg.end - seg.start - 1)));
  return {seg, index, progress};
};
