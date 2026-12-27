# Quality control

`python engine/qc.py <film> <timing.json> <edit.json>` checks: size, 30 fps, H.264, AAC 48 kHz, length, black or frozen pictures, loudness, true peak, unintended silence, subtitles against the spoken words, reading speed, title and subtitle overlap, shares of footage, photos and map.

Then look yourself, at full size:
1. The first frame, alone. Would you stop scrolling?
2. Three pictures of every shot: start, middle, end. Bent walls, soft pictures, faces, cut-off spires, scaffolding.
3. Every join, frame before and frame after.
4. A phone-sized sheet: is every word readable, is anything under the app buttons?
5. Names, years and numbers on screen against `ASSETS.md`.
6. Does the picture show what the voice says at that moment?

Fix, render again, check again. Report what was measured, what was seen, and what nobody has heard yet.

Also run `engine/picture/quality.py` (weak shots) and `engine/audio/soundcheck.py` on all tracks except the voice. Compare steps, ambience and music with the voice in the numbers `mix.py` prints.
