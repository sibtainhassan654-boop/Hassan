// Single source of truth for the episode's timing. Used by the Remotion
// composition (calculateMetadata + rendering) AND by the pipeline (subtitles,
// narration), so text and animation always line up.

import type {EpisodeData, SpeechTiming} from '../types';

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
/** No episode is planned shorter than this, so every finished video stays above 62 seconds. */
export const MIN_SECONDS = 63;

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

/** Silence (s) before each spoken line, and the breath after it before the scene may change. */
export const LEAD = {hook: 0.5, between: 0.35, head: 0.15, fact: 0.2, outro: 0.25};
const TAIL = 0.4;

/** Scene lengths in frames when the narration has been recorded: a scene never ends before its line does. */
const voicedLengths = (legCount: number, sp: SpeechTiming, targetSeconds: number) => {
  const f = (minSeconds: number, speech: number) => Math.ceil(Math.max(minSeconds, speech) * FPS);
  const len = {
    intro: f(4.5, LEAD.hook + sp.hook + LEAD.between + sp.start + TAIL),
    // the "Stop N" line may run on while the camera arrives
    travel: sp.heads.map((h) => f(2, LEAD.head + h + 0.1 - ARRIVE / FPS)),
    card: sp.facts.map((x) => f(3.4, x ? LEAD.fact + x + TAIL : 0)),
    overview: f(2.2, LEAD.outro + sp.overview + TAIL),
    stats: f(5, LEAD.outro + sp.stats + TAIL),
    cta: f(3, LEAD.outro + sp.cta + 0.7),
  };
  const sum = (a: number[]) => a.reduce((x, y) => x + y, 0);
  const total = len.intro + sum(len.travel) + legCount * ARRIVE + sum(len.card) + len.overview + len.stats + len.cta;
  // Shorter than requested: give the spare time to the photo cards.
  const spare = Math.min(90, Math.max(MIN_SECONDS, targetSeconds || 75)) * FPS - total;
  if (spare > 0 && legCount) len.card = len.card.map((c) => c + Math.ceil(spare / legCount));
  return len;
};

export const buildTimeline = (data: Pick<EpisodeData, 'legs' | 'targetSeconds' | 'speech'>): Timeline => {
  const fixed = INTRO + OUTRO_OVERVIEW + OUTRO_STATS + OUTRO_CTA;
  const legs = data.legs;
  const flexBase = legs.reduce((s, l) => s + travelBase(l.distanceM) + ARRIVE + CARD_BASE, 0);
  const target = Math.min(90, Math.max(MIN_SECONDS, data.targetSeconds || 75)) * FPS;
  const scale = flexBase > 0 ? Math.min(1.35, Math.max(0.7, (target - fixed) / flexBase)) : 1;

  const segments: Segment[] = [];
  let t = 0;
  const push = (kind: SegmentKind, len: number, extra: Partial<Segment> = {}) => {
    const l = Math.max(1, Math.round(len));
    segments.push({kind, start: t, end: t + l, ...extra});
    t += l;
  };

  const v = data.speech ? voicedLengths(legs.length, data.speech, data.targetSeconds) : null;
  push('intro', v?.intro ?? INTRO, {stop: 0});
  legs.forEach((leg, i) => {
    push('travel', v?.travel[i] ?? travelBase(leg.distanceM) * scale, {leg: i, stop: leg.to});
    push('arrive', ARRIVE, {stop: leg.to});
    push('card', v?.card[i] ?? CARD_BASE * scale, {stop: leg.to});
  });
  push('outro-overview', v?.overview ?? OUTRO_OVERVIEW);
  push('outro-stats', v?.stats ?? OUTRO_STATS);
  push('outro-cta', v?.cta ?? OUTRO_CTA);

  return {segments, durationInFrames: t};
};

export const segmentAt = (tl: Timeline, frame: number): {seg: Segment; index: number; progress: number} => {
  let index = tl.segments.findIndex((s) => frame >= s.start && frame < s.end);
  if (index === -1) index = frame < 0 ? 0 : tl.segments.length - 1;
  const seg = tl.segments[index];
  const progress = Math.min(1, Math.max(0, (frame - seg.start) / Math.max(1, seg.end - seg.start - 1)));
  return {seg, index, progress};
};
