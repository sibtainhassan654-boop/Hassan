# Reusable parts (phase 5, design with working code)

Not the default production system. Every part below exists and was used for the three tests, unless it is marked "planned".

| Need | Part | Give it | Get back |
|---|---|---|---|
| 3D city | `tools/city.mjs` | episode folder, radius, centre | one small JSON in metres (houses, water, roads, route, stops) |
| | `src/three/city.ts` `buildings()` | that JSON, rule for highlighting | one mesh with heights from the data, roofs, windows |
| Map flight | `src/three/MapFlight.tsx` | city + a `Flight` (see `src/flights.ts`) | finished shot with route, labels, highlight |
| Camera | `path()` in `src/three/path.ts` and `blender/kit.py` | key positions with seconds | smooth curve without overshoot, same maths in both programs |
| Cutaway | `cutaway()` in `blender/kit.py` | any material | the material opens in a growing circle with a gold edge |
| Appear, disappear | `wipe()` | any material | the object is shown up to an animated height |
| Building up stone by stone | `Blocks` | wall shape, arches, holes, rule "survives today" | today's stones and missing stones as two meshes; `pose()` moves them |
| Geometry | `Builder` | boxes, bars, turned shapes in metres | mesh with stone texture in the right size |
| Materials | `ashlar`, `tiles`, `plain`, `vcol_stone` | colours, stone size | procedural materials, no downloads |
| Light | `sun`, `sky`, `lamp`, `animate` | direction, strength over time | day, evening, lantern light |
| Rendering | `render()` | folder, frames | numbered pictures, resumes after an interruption, measures time and RAM |
| Labels in 3D | `track()` | 3D points | screen positions per frame, read by Remotion |
| Remotion | `src/index.tsx` | picture sequences or live Three.js | titles, labels, sources, sound, MP4 |
| Sound | `sound/mix.py` | event times | mix at -14 LUFS |

## How a future film could use it (planned)
1. A `scene.json` per destination: which part, which facts with source and status "sure" or "assumed", camera keys, seconds. A scene without a source for a shown number must not render.
2. A draft at 360x640 with few samples for the owner, then the final render over night.
3. Only one or two Blender scenes per film. Three.js for every map.

## Still missing
- Height of the ground (hills), trees, people that move, better roofs for complicated houses.
- An automatic check that the camera does not fly through a building (done by hand with the footprints so far).
- A building made from a reliable plan instead of estimates from photographs.
