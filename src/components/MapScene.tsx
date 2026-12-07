import * as turf from '@turf/turf';
import maplibregl, {type GeoJSONSource, type Map as MLMap} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import React, {useEffect, useMemo, useRef, useState} from 'react';
import {AbsoluteFill, staticFile, useCurrentFrame, useDelayRender, useVideoConfig} from 'remotion';
import {buildRouteGeometry, cameraAt, travelledKm, type Overview} from '../lib/camera';
import {buildMapStyle} from '../lib/mapStyle';
import {buildTimeline, segmentAt} from '../lib/timeline';
import {theme} from '../theme';
import type {EpisodeData, LngLat} from '../types';
import {MarkerLayer} from './Markers';

const abs = (p: string) => new URL(p, window.location.href).href;

let workerConfigured = false;
const configureWorker = () => {
  if (workerConfigured) return;
  // Load the worker from our own static files (no CDN needed at render time).
  maplibregl.setWorkerUrl(abs(staticFile('map-assets/maplibre-gl-csp-worker.js')));
  workerConfigured = true;
};

/** Chevron arrow image for "walking direction" symbols. */
const makeArrowImage = (size = 48) => {
  const c = document.createElement('canvas');
  c.width = size;
  c.height = size;
  const g = c.getContext('2d')!;
  g.strokeStyle = '#2A1A00';
  g.lineWidth = size * 0.16;
  g.lineCap = 'round';
  g.lineJoin = 'round';
  g.beginPath();
  g.moveTo(size * 0.32, size * 0.22);
  g.lineTo(size * 0.62, size * 0.5);
  g.lineTo(size * 0.32, size * 0.78);
  g.stroke();
  return g.getImageData(0, 0, size, size);
};

export const MapScene: React.FC<{data: EpisodeData; dim?: number}> = ({data}) => {
  const ref = useRef<HTMLDivElement>(null);
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const [loadHandle] = useState(() => delayRender('Loading MapLibre', {timeoutInMilliseconds: 120000}));
  const [map, setMap] = useState<MLMap | null>(null);
  const [overview, setOverview] = useState<Overview | null>(null);

  const tl = useMemo(() => buildTimeline(data), [data]);
  const geo = useMemo(() => buildRouteGeometry(data), [data]);

  useEffect(() => {
    if (!ref.current) return;
    configureWorker();
    const style = buildMapStyle({
      tilesUrl: abs(staticFile(data.tilesPath)) + '/{z}/{x}/{y}.pbf',
      glyphsUrl: abs(staticFile(data.glyphsPath)) + '/{fontstack}/{range}.pbf',
      maxzoom: data.tilesMaxZoom,
    });
    const m = new maplibregl.Map({
      container: ref.current,
      style,
      center: data.center,
      zoom: 14,
      interactive: false,
      attributionControl: false,
      fadeDuration: 0,
      maxPitch: 75,
      pixelRatio: 1,
      canvasContextAttributes: {preserveDrawingBuffer: true, antialias: true},
    });
    m.on('error', (e) => {
      // Missing tiles outside the cached area are expected (404) – ignore those.
      const msg = String((e as {error?: Error}).error?.message ?? e);
      if (!/404|Not Found|AJAXError/i.test(msg)) console.warn('[map]', msg);
    });
    m.on('load', () => {
      try {
        m.addImage('arrow', makeArrowImage(), {pixelRatio: 1});
        m.addSource('route-plan', {type: 'geojson', data: geo.full});
        m.addSource('route-done', {type: 'geojson', data: turf.lineString([data.center, data.center])});
        m.addLayer({
          id: 'route-plan',
          type: 'line',
          source: 'route-plan',
          layout: {'line-cap': 'round', 'line-join': 'round'},
          paint: {'line-color': theme.map.route, 'line-opacity': 0.35, 'line-width': 6, 'line-dasharray': [1, 1.6]},
        });
        m.addLayer({
          id: 'route-glow',
          type: 'line',
          source: 'route-done',
          layout: {'line-cap': 'round', 'line-join': 'round'},
          paint: {'line-color': theme.map.routeGlow, 'line-width': 26, 'line-blur': 16, 'line-opacity': 0.55},
        });
        m.addLayer({
          id: 'route-core',
          type: 'line',
          source: 'route-done',
          layout: {'line-cap': 'round', 'line-join': 'round'},
          paint: {'line-color': theme.map.route, 'line-width': ['interpolate', ['linear'], ['zoom'], 13, 4, 17, 11]},
        });
        m.addLayer({
          id: 'route-arrows',
          type: 'symbol',
          source: 'route-done',
          minzoom: 14.5,
          layout: {
            'symbol-placement': 'line',
            'symbol-spacing': 110,
            'icon-image': 'arrow',
            'icon-size': ['interpolate', ['linear'], ['zoom'], 14.5, 0.35, 17.5, 0.62],
            'icon-allow-overlap': true,
            'icon-ignore-placement': true,
            'icon-rotation-alignment': 'map',
            'icon-pitch-alignment': 'map',
          },
        });
        const bounds = turf.bbox(geo.full) as [number, number, number, number];
        const cam = m.cameraForBounds(
          [
            [bounds[0], bounds[1]],
            [bounds[2], bounds[3]],
          ],
          {padding: {top: 520, bottom: 560, left: 110, right: 110}},
        );
        const c = cam?.center ? maplibregl.LngLat.convert(cam.center) : maplibregl.LngLat.convert(data.center);
        setOverview({center: [c.lng, c.lat], zoom: Math.min(16, (cam?.zoom ?? 14) + 0.25)});
        setMap(m);
        continueRender(loadHandle);
      } catch (err) {
        cancelRender(err as Error);
      }
    });
    // Remotion guidance: do not call m.remove() in a cleanup.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Apply camera + route state synchronously for this frame, then project overlays.
  const cam = map && overview ? cameraAt(data, tl, geo, overview, frame) : null;
  const doneKm = travelledKm(tl, geo, frame);
  let head: LngLat | null = null;
  if (map && cam) {
    map.jumpTo({center: cam.center, zoom: cam.zoom, pitch: cam.pitch, bearing: cam.bearing});
    const done =
      doneKm <= 0.0005
        ? turf.lineString([data.stops[0].coord, data.stops[0].coord])
        : turf.lineSliceAlong(geo.full, 0, Math.min(geo.fullKm, doneKm));
    (map.getSource('route-done') as GeoJSONSource | undefined)?.setData(done);
    const {seg} = segmentAt(tl, frame);
    if (seg.kind === 'travel') head = done.geometry.coordinates[done.geometry.coordinates.length - 1] as LngLat;
  }

  useEffect(() => {
    if (!map) return;
    const h = delayRender(`map frame ${frame}`, {timeoutInMilliseconds: 60000});
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      continueRender(h);
    };
    map.once('idle', finish);
    map.triggerRepaint();
    return () => finish();
  }, [map, frame, delayRender, continueRender]);

  const project = (ll: LngLat) => {
    if (!map) return {x: -999, y: -999};
    const p = map.project(ll as [number, number]);
    return {x: p.x, y: p.y};
  };

  return (
    <AbsoluteFill style={{backgroundColor: theme.map.background}}>
      <div ref={ref} style={{position: 'absolute', width, height}} />
      {map && cam ? (
        <MarkerLayer data={data} tl={tl} frame={frame} project={project} zoom={cam.zoom} head={head ? project(head) : null} />
      ) : null}
    </AbsoluteFill>
  );
};
