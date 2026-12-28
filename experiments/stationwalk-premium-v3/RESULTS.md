# Results of the test phase, 28 December 2026

Machine: 4 processor cores, 15 GB RAM, no graphics card, no swap. Blender (bpy) 5.3.1 with Cycles on the processor; Three.js 0.188 through Remotion 4.0.549 on SwiftShader. EEVEE does not start here (libEGL is missing).

## Measured
| | A map, Three.js | B well, Blender | C gate, Blender |
|---|---|---|---|
| Frames | 195 | 180 | 180 |
| Render time at 720x1280 | 40 s | 50.8 min | 41.3 min |
| Seconds a frame | 0.2 | 16.4 | 12.9 |
| Samples | - | 10 | 14 |
| Peak RAM | about 2.1 GB (whole machine, above start) | 1.4 GB (process) | 1.4 GB (process) |
| Numbered pictures | none needed | 225 MB | 234 MB |
| Finished MP4 at 720x1280 | 9 MB | 6 MB | 7 MB |
| 1080x1920 | whole film: 72 s, 0.37 s a frame, 2.5 GB | 4 frames with 32 samples: 56 to 156 s, 2.1 GB | 3 frames with 32 samples: 55 to 69 s, 2.1 GB |

Seconds a frame for B and C leave out 5 and 2 frames that were stretched because the render was paused for short tests; the total minutes include them. During the first cut of test B's MP4 (about half a minute) both programs ran at once by mistake.
B and C also need 15 s each for titles, sound and MP4. Demo film: 20 s, 1080x1920, 144 s to put together; its Blender parts are enlarged from 720x1280.
Installed: bpy environment 1 GB, node_modules 0.3 GB.

## Same scene in both programs
The finished gate: same stones, camera and sun direction. Three.js 0.2 s a frame, Blender about 13 s: roughly 65 times faster. Not identical: ground, sky, guards and window light are simpler in Three.js, and it has no light bouncing from stone to stone. `previews/compare-threejs-blender.jpg`.

## Estimated, not measured
| Full 1080x1920 sequence of 6 s | B | C |
|---|---|---|
| same low samples (time x 2.25 for the pixels) | about 1.8 h | about 1.5 h |
| 32 samples (mean of the test frames x 180) | about 5.7 h | about 3.2 h |

## Limits seen
- A: flat ground, no trees, plain roofs, castle only as good as the map data.
- B: motion blur softens the rock during the fast descent; layers are an illustration.
- C: upper floors assumed; the building survey by Aumüller (2002) could not be read here.
- Sound was measured (-13.9 LUFS, peak -1.9 dBFS), not heard.
