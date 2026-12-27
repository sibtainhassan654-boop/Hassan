// The V1 "Night Gold" map, reused and relit: more light on the buildings, a lighter ground, readable water.
import type {StyleSpecification} from 'maplibre-gl';
import {buildMapStyle} from '../../../src/lib/mapStyle';
import {c} from './theme';

export const v2Style = (o: {tilesUrl: string; glyphsUrl: string; maxzoom: number}): StyleSpecification => {
  const s = buildMapStyle(o) as StyleSpecification;
  const paint: Record<string, Record<string, unknown>> = {
    bg: {'background-color': '#101B2E'},
    water: {'fill-color': '#1D4F7C'},
    park: {'fill-color': '#173A36'},
    'landcover-green': {'fill-color': '#173A36', 'fill-opacity': 0.55},
    'landuse-residential': {'fill-color': '#14213A'},
    'roads-minor-casing': {'line-color': '#0C1526'},
    'roads-minor': {'line-color': '#33435F'},
    'roads-major': {'line-color': '#4A5C80'},
    'building-3d': {
      'fill-extrusion-color': ['interpolate', ['linear'], ['coalesce', ['get', 'render_height'], 8], 0, '#4A5670', 14, '#66718A', 30, '#8F917F', 60, '#D7B36A'],
      'fill-extrusion-opacity': 1,
    },
  };
  const layers = s.layers.map((l) => (paint[l.id] ? {...l, paint: {...(l.paint as object), ...paint[l.id]}} : l)) as StyleSpecification['layers'];
  // no street names during fast moves: they cannot be read and only flicker
  const keep = layers.filter((l) => l.id !== 'street-names');
  const at = keep.findIndex((l) => l.id === 'waterway');
  const wide = [
    {id: 'country-glow', type: 'line', source: 'omt', 'source-layer': 'boundary', maxzoom: 9, filter: ['all', ['==', ['get', 'admin_level'], 2], ['!=', ['get', 'maritime'], 1]], paint: {'line-color': c.gold, 'line-width': 9, 'line-blur': 9, 'line-opacity': ['interpolate', ['linear'], ['zoom'], 4, 0.45, 8, 0]}},
    {id: 'country', type: 'line', source: 'omt', 'source-layer': 'boundary', maxzoom: 9, filter: ['all', ['==', ['get', 'admin_level'], 2], ['!=', ['get', 'maritime'], 1]], paint: {'line-color': c.gold, 'line-width': 2, 'line-opacity': ['interpolate', ['linear'], ['zoom'], 4, 0.85, 8, 0]}},
    {id: 'states', type: 'line', source: 'omt', 'source-layer': 'boundary', maxzoom: 9, filter: ['==', ['get', 'admin_level'], 4], paint: {'line-color': '#6C7FA3', 'line-width': 1.2, 'line-opacity': 0.4}},
  ] as unknown as StyleSpecification['layers'];
  return {...s, light: {anchor: 'map', position: [1.5, 240, 48], color: '#FFE3AE', intensity: 0.62}, layers: [...keep.slice(0, at), ...wide, ...keep.slice(at)]};
};
