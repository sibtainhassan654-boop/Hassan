// The map of V2.2 (src/MapShot.tsx) as a wide picture for the channel trailer. V2.2 itself is not changed.
import * as turf from '@turf/turf';
import maplibregl, {type GeoJSONSource, type Map as MLMap} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import React, {useEffect, useMemo, useRef, useState} from 'react';
import {AbsoluteFill, Easing, interpolate, staticFile, useCurrentFrame, useDelayRender} from 'remotion';
import {buildRouteGeometry} from '../../../src/lib/camera';
import type {EpisodeData, LngLat} from '../../../src/types';
import {v2Style} from '../../premium-v2.2/src/mapStyle';
import {c, font} from './theme';
const W = 1920, H = 1080;

export interface Cam {at: string | LngLat; zoom: number; plus?: number; pitch: number; bearing: number}
export interface MapShotSpec {
  id: string; dur: number;
  /** camera keys, t from 0 to 1 */
  cams: (Cam & {t: number})[];
  /** walked distance in legs: 0 = at the station, 2.5 = half way on the third leg */
  walk: [number, number]; walkT?: [number, number];
  /** stops whose markers are visible; the last one lights up */
  pins: number[]; focus?: number; place?: string;
  allNames?: boolean;
  /** keep the station, every stop and the whole route inside this box (left, top, right, bottom in px); camera keys may then say at: 'fit' */
  fit?: {box: [number, number, number, number]; pitch: number; bearings: [number, number]};
}
export type MapShotProps = {data: EpisodeData; shot: MapShotSpec};

const abs = (p: string) => new URL(p, window.location.href).href;
const soft = Easing.bezier(0.5, 0, 0.18, 1);
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const turn = (a: number, b: number, t: number) => a + (((b - a + 540) % 360) - 180) * t;
let worker = false;

/** Smooth path through the camera keys (no stop at the keys in the middle). */
const camAt = (keys: (Cam & {t: number})[], pos: (a: Cam['at']) => LngLat, t: number) => {
  const i = Math.max(0, keys.findIndex((k, n) => n < keys.length - 1 && t <= keys[n + 1].t));
  const a = keys[i], b = keys[i + 1] ?? a;
  const p = b === a ? 0 : (keys.length === 2 ? soft : Easing.inOut(Easing.sin))(Math.min(1, Math.max(0, (t - a.t) / (b.t - a.t))));
  const A = pos(a.at), B = pos(b.at), zoom = lerp(a.zoom, b.zoom, p);
  // while zooming in, the centre must move as fast as the picture grows, or the target drifts out of the frame
  const q = Math.abs(a.zoom - b.zoom) > 1 ? (1 - 2 ** (a.zoom - zoom)) / (1 - 2 ** (a.zoom - b.zoom)) : p;
  return {center: [lerp(A[0], B[0], q), lerp(A[1], B[1], q)] as LngLat, zoom, pitch: lerp(a.pitch, b.pitch, p), bearing: turn(a.bearing, b.bearing, p)};
};

const pinSize = (zoom: number) => interpolate(zoom, [13.5, 17], [0.62, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

/** Finds the closest camera that shows every point inside the box, markers included. */
const fitCamera = (m: MLMap, pts: LngLat[], stops: LngLat[], fit: NonNullable<MapShotSpec['fit']>): Cam => {
  const [l, t, r, b] = fit.box; let best: Cam | null = null;
  const extent = () => {
    const k = pinSize(m.getZoom()), e = [1e9, 1e9, -1e9, -1e9];
    const add = (x: number, y: number) => { e[0] = Math.min(e[0], x); e[1] = Math.min(e[1], y); e[2] = Math.max(e[2], x); e[3] = Math.max(e[3], y); };
    for (const p of pts) { const q = m.project(p); add(q.x - 12, q.y - 12); add(q.x + 12, q.y + 12); }
    for (const p of stops) { const q = m.project(p); add(q.x - 40 * k, q.y - 134 * k); add(q.x + 40 * k, q.y + 8); }
    return e;
  };
  for (let bearing = fit.bearings[0]; bearing <= fit.bearings[1]; bearing += 5) {
    m.jumpTo({center: stops[3], zoom: 14, pitch: fit.pitch, bearing});
    for (let i = 0; i < 40; i++) {
      const e = extent(), s = Math.min((r - l) / (e[2] - e[0]), (b - t) / (e[3] - e[1]));
      m.jumpTo({zoom: m.getZoom() + Math.log2(s) * 0.7});
      const f = extent(), dx = (f[0] + f[2] - l - r) / 2, dy = (f[1] + f[3] - t - b) / 2;
      m.jumpTo({center: m.unproject([W / 2 + dx, H / 2 + dy])});
    }
    const e = extent(), inside = e[0] >= l - 3 && e[1] >= t - 3 && e[2] <= r + 3 && e[3] <= b + 3, c0 = m.getCenter();
    if (inside && (!best || m.getZoom() > best.zoom)) best = {at: [c0.lng, c0.lat], zoom: m.getZoom(), pitch: fit.pitch, bearing};
  }
  if (!best) throw new Error('no camera shows the whole walk inside the box');
  return best;
};

export const MapShot: React.FC<MapShotProps> = ({data, shot}) => {
  const ref = useRef<HTMLDivElement>(null);
  const frame = useCurrentFrame();
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const [h0] = useState(() => delayRender('map', {timeoutInMilliseconds: 120000}));
  const [map, setMap] = useState<MLMap | null>(null);
  const [whole, setWhole] = useState<Cam | null>(null);
  const geo = useMemo(() => buildRouteGeometry(data), [data]);
  const n = Math.round(shot.dur * 30), t = frame / Math.max(1, n - 1);
  const mid = useMemo(() => turf.center(geo.full).geometry.coordinates as LngLat, [geo]);
  const kmAt = (legs: number) => { const i = Math.min(data.legs.length - 1, Math.floor(legs)); return geo.legStartKm[i] + geo.legLengthsKm[i] * Math.min(1, legs - i); };
  const [w0, w1] = shot.walkT ?? [0.05, 0.9];
  const legs = lerp(shot.walk[0], shot.walk[1], Easing.inOut(Easing.quad)(Math.min(1, Math.max(0, (t - w0) / (w1 - w0)))));
  const km = kmAt(legs);
  const pos = (a: Cam['at']): LngLat => {
    if (Array.isArray(a)) return a;
    if (a === 'route') return mid;
    if (a === 'walker') return turf.along(geo.full, Math.min(geo.fullKm, km + 0.03)).geometry.coordinates as LngLat;
    return data.stops[Number(a.replace('stop', ''))].coord;
  };

  useEffect(() => {
    if (!ref.current) return;
    if (!worker) { maplibregl.setWorkerUrl(abs(staticFile('map-assets/maplibre-gl-csp-worker.js'))); worker = true; }
    const m = new maplibregl.Map({
      container: ref.current, interactive: false, attributionControl: false, fadeDuration: 0, maxPitch: 78, pixelRatio: 1, center: data.center, zoom: 12,
      style: v2Style({tilesUrl: abs(staticFile('map/tiles')) + '/{z}/{x}/{y}.pbf', glyphsUrl: abs(staticFile('map-assets/fonts')) + '/{fontstack}/{range}.pbf', maxzoom: 14}),
      canvasContextAttributes: {preserveDrawingBuffer: true, antialias: true},
    });
    m.on('error', () => undefined); // tiles outside the cached area do not exist
    m.on('load', () => {
      try {
        m.addSource('plan', {type: 'geojson', data: geo.full});
        m.addSource('done', {type: 'geojson', data: geo.full, lineMetrics: true});
        const line = (id: string, source: string, paint: object, opacity = 1) => m.addLayer({id, type: 'line', source, layout: {'line-cap': 'round', 'line-join': 'round'}, paint: {'line-opacity': opacity, ...paint}} as never);
        const wz = (a: number, b: number) => ['interpolate', ['linear'], ['zoom'], 13, a, 17, b];
        line('plan', 'plan', {'line-color': c.gold, 'line-width': wz(2, 6), 'line-dasharray': [0.1, 2]}, 0.55);
        line('halo', 'done', {'line-color': '#F4B43C', 'line-width': wz(22, 58), 'line-blur': wz(18, 46)}, 0.42);
        line('edge', 'done', {'line-color': '#5B3C05', 'line-width': wz(7, 20)}, 0.75);
        line('core', 'done', {'line-color': c.gold, 'line-width': wz(5, 14)});
        line('light', 'done', {'line-color': '#FFF3D2', 'line-width': wz(1.6, 4.5)}, 0.95);
        if (shot.fit) { const f = fitCamera(m, geo.full.geometry.coordinates as LngLat[], data.stops.map((s) => s.coord), shot.fit); setWhole(f); }
        setMap(m); continueRender(h0);
      } catch (e) { cancelRender(e as Error); }
    });
  }, []);

  const keys = shot.cams.map((k) => (k.at !== 'fit' ? k : whole ? {...whole, zoom: whole.zoom + (k.plus ?? 0), t: k.t} : {...k, at: 'route', zoom: 14}));
  const cam = camAt(keys, pos, t);
  if (map) {
    map.jumpTo(cam);
    const show = km > 0.002;
    (map.getSource('done') as GeoJSONSource).setData(show ? turf.lineSliceAlong(geo.full, 0, Math.min(geo.fullKm, km)) : turf.lineString([data.stops[0].coord, data.stops[0].coord]));
  }
  useEffect(() => {
    if (!map) return;
    const h = delayRender('frame ' + frame, {timeoutInMilliseconds: 60000}); let done = false;
    const fin = () => { if (!done) { done = true; continueRender(h); } };
    map.once('idle', fin); map.triggerRepaint();
    return fin;
  }, [map, frame]);

  useEffect(() => {  // the last frame tells the quality control where every marker stands
    if (map && whole && frame === n - 1) { map.jumpTo(cam); console.log('PINS ' + JSON.stringify({id: shot.id, box: shot.fit!.box, bearing: cam.bearing, zoom: cam.zoom, pins: data.stops.map((s) => { const p = map.project(s.coord), k = pinSize(cam.zoom); return [s.number, Math.round(p.x - 40 * k), Math.round(p.y - 134 * k), Math.round(p.x + 40 * k), Math.round(p.y + 8)]; })})); }
  }, [map, frame]);

  const px = (l: LngLat) => { const p = map!.project(l); return {x: p.x, y: p.y}; };
  const wide = cam.zoom < 10;
  // markers of places that stand close together lean apart, so every number can be read
  const lean: Record<number, number> = {};
  if (map && shot.fit) {
    const k = pinSize(cam.zoom), need = 84 * k, q = data.stops.map((s, i) => ({i, ...px(s.coord), d: 0}));
    for (let n0 = 0; n0 < 30; n0++) for (const a of q) for (const b of q) if (a.i < b.i) {
      const dx = b.x + b.d - a.x - a.d, dy = b.y - a.y, gap = need - Math.hypot(dx, dy);
      if (gap > 0) { const m = (dx === 0 ? 1 : Math.sign(dx)) * gap * 0.3; a.d -= m; b.d += m; }
    }
    for (const a of q) lean[a.i] = Math.max(-60, Math.min(60, a.d));
  }
  return (
    <AbsoluteFill style={{backgroundColor: '#101B2E'}}>
      <div ref={ref} style={{position: 'absolute', width: W, height: H}} />
      {/* light falls from the upper left, the lower edge stays calm for the subtitles */}
      <AbsoluteFill style={{background: 'radial-gradient(120% 70% at 30% 30%, rgba(255,214,140,.10), rgba(11,19,34,0) 60%), linear-gradient(180deg, rgba(11,19,34,.55) 0%, rgba(11,19,34,0) 24%, rgba(11,19,34,0) 58%, rgba(11,19,34,.72) 100%)'}} />
      {map && wide && shot.place ? <Town at={px(data.stops[0].coord)} name={shot.place} show={interpolate(t, [0.06, 0.16, 0.5, 0.62], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})} frame={frame} /> : null}
      {map && !wide ? shot.pins.map((i) => <Pin key={i} at={px(data.stops[i].coord)} seen={i === 0 || i < shot.walk[0] + 0.01 || legs >= i - 0.02} lean={lean[i] ?? 0} n={data.stops[i].number} focus={shot.focus === i} frame={frame} arrive={Math.round((w1 - 0.06) * n)} zoom={cam.zoom} name={shot.allNames ? data.stops[i].name : undefined} />) : null}
      {map && !wide && shot.walk[1] > shot.walk[0] && t < w1 ? <Head at={px(turf.along(geo.full, Math.min(geo.fullKm, km)).geometry.coordinates as LngLat)} /> : null}
    </AbsoluteFill>
  );
};

const Town: React.FC<{at: {x: number; y: number}; name: string; show: number; frame: number}> = ({at, name, show, frame}) => (
  <div style={{position: 'absolute', left: at.x, top: at.y, opacity: show}}>
    <div style={{position: 'absolute', left: -11, top: -11, width: 22, height: 22, borderRadius: 11, background: c.gold, boxShadow: `0 0 0 5px rgba(244,193,93,.35), 0 0 40px 14px rgba(244,193,93,.6)`}} />
    <div style={{position: 'absolute', left: -90, top: -90, width: 180, height: 180, borderRadius: 90, border: `2px solid ${c.gold}`, opacity: 1 - (frame % 30) / 30, transform: `scale(${0.2 + (frame % 30) / 30})`}} />
    <div style={{position: 'absolute', right: 30, top: -44, whiteSpace: 'nowrap', textAlign: 'right', color: c.white, fontFamily: font.display, fontWeight: 700, fontSize: 64, lineHeight: 1, textShadow: '0 2px 18px rgba(0,0,0,.7)'}}>{name}</div>
  </div>
);

const Head: React.FC<{at: {x: number; y: number}}> = ({at}) => (
  <div style={{position: 'absolute', left: at.x - 13, top: at.y - 13, width: 26, height: 26, borderRadius: 13, background: '#FFF8E6', boxShadow: '0 0 0 7px rgba(244,193,93,.55), 0 0 46px 20px rgba(244,193,93,.75)'}} />
);

/** Marker: a gold ring standing on a thin stem. The ring of the next stop opens into the real place. */
const Pin: React.FC<{at: {x: number; y: number}; lean: number; n: number; seen: boolean; focus: boolean; frame: number; arrive: number; zoom: number; name?: string}> = ({at, lean, n, seen, focus, frame, arrive, zoom, name}) => {
  const k = pinSize(zoom), gold = focus ? undefined : seen && n > 0;
  const on = focus ? interpolate(frame, [arrive - 8, arrive + 4], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)}) : 1;
  const size = 74 * k * (focus ? 1 + 0.35 * on : 1), stem = 54 * k * (focus ? 1 + 0.5 * on : 1), start = n === 0;
  return (
    <div style={{position: 'absolute', left: at.x, top: at.y, opacity: at.x < -100 || at.x > W + 100 ? 0 : 1}}>
      <div style={{position: 'absolute', left: -14 * k, top: -6 * k, width: 28 * k, height: 12 * k, borderRadius: '50%', background: 'rgba(0,0,0,.5)'}} />
      <div style={{position: 'absolute', left: -1.5, bottom: 0, width: 3, height: Math.hypot(stem, lean), background: c.gold, transformOrigin: '50% 100%', transform: `rotate(${Math.atan2(lean, stem)}rad)`}} />
      <div style={{position: 'absolute', left: lean - size / 2, top: -stem - size, width: size, height: size, borderRadius: size, boxSizing: 'border-box', border: `${3.5 * k}px solid ${c.gold}`, background: gold || (focus && on > 0.5) ? c.gold : 'rgba(11,19,34,.9)', color: gold || (focus && on > 0.5) ? c.navy : c.gold, opacity: seen || focus ? 1 : 0.72, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: font.body, fontWeight: 700, fontSize: size * (start ? 0.3 : 0.46), boxShadow: focus ? `0 0 ${50 * on}px ${12 * on}px rgba(244,193,93,.5)` : '0 6px 18px rgba(0,0,0,.45)'}}>
        {start ? <svg width={size * 0.5} height={size * 0.5} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><rect x="5" y="3" width="14" height="13" rx="3" /><path d="M5 10h14M9 20l-2 2M15 20l2 2M9 16v.01M15 16v.01" /></svg> : n}
      </div>
      {name ? <div style={{position: 'absolute', left: size / 2 + 8, top: -stem - size * 0.72, whiteSpace: 'nowrap', color: c.white, fontFamily: font.body, fontWeight: 600, fontSize: 24, textShadow: '0 1px 8px #0B1322, 0 0 3px #0B1322'}}>{name}</div> : null}
    </div>
  );
};
