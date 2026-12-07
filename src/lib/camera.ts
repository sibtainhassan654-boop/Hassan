// Deterministic cinematic camera: a pure function of the frame number.
import * as turf from '@turf/turf';
import {Easing, interpolate} from 'remotion';
import type {EpisodeData, LngLat} from '../types';
import {segmentAt, type Timeline} from './timeline';

export interface CameraState {
  center: LngLat;
  zoom: number;
  pitch: number;
  bearing: number;
}

export interface Overview {
  center: LngLat;
  zoom: number;
}

const ease = Easing.bezier(0.45, 0, 0.25, 1);
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Interpolate bearings along the shortest arc. */
const lerpBearing = (a: number, b: number, t: number) => {
  let d = ((b - a + 540) % 360) - 180;
  return a + d * t;
};

const lerpCam = (a: CameraState, b: CameraState, t: number): CameraState => ({
  center: [lerp(a.center[0], b.center[0], t), lerp(a.center[1], b.center[1], t)],
  // interpolate zoom in log space is already linear in zoom units
  zoom: lerp(a.zoom, b.zoom, t),
  pitch: lerp(a.pitch, b.pitch, t),
  bearing: lerpBearing(a.bearing, b.bearing, t),
});

export interface RouteGeometry {
  legLines: ReturnType<typeof turf.lineString>[];
  legLengthsKm: number[];
  legBearings: number[];
  full: ReturnType<typeof turf.lineString>;
  fullKm: number;
  legStartKm: number[];
}

export const buildRouteGeometry = (data: EpisodeData): RouteGeometry => {
  const legLines = data.legs.map((l) => turf.lineString(l.coords.length >= 2 ? l.coords : [l.coords[0], l.coords[0]]));
  const legLengthsKm = legLines.map((l) => turf.length(l));
  const legBearings = data.legs.map((l) => {
    const a = data.stops[l.from].coord;
    const b = data.stops[l.to].coord;
    return turf.bearing(a, b);
  });
  const allCoords: LngLat[] = [];
  data.legs.forEach((l, i) => {
    allCoords.push(...(i === 0 ? l.coords : l.coords.slice(1)));
  });
  const full = turf.lineString(allCoords.length >= 2 ? allCoords : [data.center, data.center]);
  const legStartKm: number[] = [];
  let acc = 0;
  for (const len of legLengthsKm) {
    legStartKm.push(acc);
    acc += len;
  }
  return {legLines, legLengthsKm, legBearings, full, fullKm: acc, legStartKm};
};

const PITCH_TRAVEL = 58;
const PITCH_HOLD = 62;
const ZOOM_HOLD = 17.25;

const holdCam = (data: EpisodeData, geo: RouteGeometry, stopIndex: number): CameraState => {
  const incoming = data.legs.findIndex((l) => l.to === stopIndex);
  const outgoing = data.legs.findIndex((l) => l.from === stopIndex);
  const bearing = incoming >= 0 ? geo.legBearings[incoming] : outgoing >= 0 ? geo.legBearings[outgoing] : 0;
  return {center: data.stops[stopIndex].coord, zoom: ZOOM_HOLD, pitch: PITCH_HOLD, bearing};
};

const overviewCam = (ov: Overview, bearing: number, pitch = 45): CameraState => ({
  center: ov.center,
  zoom: ov.zoom,
  pitch,
  bearing,
});

/** Distance (km) of the route that is drawn at this frame. */
export const travelledKm = (tl: Timeline, geo: RouteGeometry, frame: number): number => {
  const {seg, progress} = segmentAt(tl, frame);
  if (seg.kind === 'intro') return 0;
  if (seg.kind.startsWith('outro')) return geo.fullKm;
  if (seg.kind === 'travel' && seg.leg !== undefined) {
    return geo.legStartKm[seg.leg] + geo.legLengthsKm[seg.leg] * ease(progress);
  }
  // arrive / card: all legs up to the current stop are complete
  const legIdx = tl.segments.slice(0, tl.segments.indexOf(seg)).filter((s) => s.kind === 'travel').length - 1;
  return legIdx >= 0 ? geo.legStartKm[legIdx] + geo.legLengthsKm[legIdx] : 0;
};

export const cameraAt = (
  data: EpisodeData,
  tl: Timeline,
  geo: RouteGeometry,
  ov: Overview,
  frame: number,
): CameraState => {
  const {seg, index, progress} = segmentAt(tl, frame);
  const firstBearing = geo.legBearings[0] ?? 0;

  switch (seg.kind) {
    case 'intro': {
      // 0–60%: slow orbit over the whole route; 60–100%: descend to the station.
      const orbitEnd = 0.58;
      if (progress < orbitEnd) {
        const p = progress / orbitEnd;
        return overviewCam(ov, lerp(-28, -8, p), lerp(38, 48, p));
      }
      const p = ease((progress - orbitEnd) / (1 - orbitEnd));
      const from = overviewCam(ov, -8, 48);
      const to = {...holdCam(data, geo, 0), bearing: firstBearing, zoom: 16.9};
      return lerpCam(from, to, p);
    }
    case 'travel': {
      const legIdx = seg.leg!;
      const leg = data.legs[legIdx];
      const line = geo.legLines[legIdx];
      const len = geo.legLengthsKm[legIdx];
      const p = ease(progress);
      const head = turf.along(line, Math.max(0, len * p)).geometry.coordinates as LngLat;
      const prevHold =
        legIdx === 0
          ? {...holdCam(data, geo, 0), bearing: firstBearing, zoom: 16.9}
          : holdCam(data, geo, leg.from);
      // zoom out a little in the middle of longer legs
      const travelZoom = len > 0.9 ? 15.7 : len > 0.5 ? 16.1 : 16.5;
      const zoom =
        progress < 0.3
          ? lerp(prevHold.zoom, travelZoom, ease(progress / 0.3))
          : progress > 0.75
            ? lerp(travelZoom, 16.8, ease((progress - 0.75) / 0.25))
            : travelZoom;
      const bearing = lerpBearing(prevHold.bearing, geo.legBearings[legIdx], ease(Math.min(1, progress / 0.45)));
      const pitch = lerp(prevHold.pitch, PITCH_TRAVEL, ease(Math.min(1, progress / 0.3)));
      // Look slightly ahead of the walker so the route leads the eye.
      const ahead = turf.along(line, Math.min(len, len * p + 0.04)).geometry.coordinates as LngLat;
      const center: LngLat = [lerp(head[0], ahead[0], 0.5), lerp(head[1], ahead[1], 0.5)];
      if (progress > 0.75) {
        const q = ease((progress - 0.75) / 0.25);
        const stop = data.stops[leg.to].coord;
        return {center: [lerp(center[0], stop[0], q), lerp(center[1], stop[1], q)], zoom, pitch, bearing};
      }
      return {center, zoom, pitch, bearing};
    }
    case 'arrive': {
      const prev = cameraAt(data, tl, geo, ov, seg.start - 1);
      return lerpCam(prev, holdCam(data, geo, seg.stop!), ease(progress));
    }
    case 'card': {
      const h = holdCam(data, geo, seg.stop!);
      return {...h, bearing: h.bearing + 6 * progress, zoom: h.zoom + 0.2 * progress};
    }
    case 'outro-overview': {
      const prev = cameraAt(data, tl, geo, ov, seg.start - 1);
      return lerpCam(prev, overviewCam(ov, -10, 42), ease(progress));
    }
    case 'outro-stats':
    case 'outro-cta': {
      const total = tl.segments[tl.segments.length - 1].end - tl.segments[index].start;
      void total;
      const outroStart = tl.segments.find((s) => s.kind === 'outro-stats')!.start;
      const p = (frame - outroStart) / (tl.durationInFrames - outroStart);
      return overviewCam(ov, lerp(-10, 8, p), 42);
    }
  }
};

export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
export const fadeIn = (frame: number, start: number, len = 12) =>
  interpolate(frame, [start, start + len], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
