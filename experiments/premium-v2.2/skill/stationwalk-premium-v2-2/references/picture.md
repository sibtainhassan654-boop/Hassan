# Picture

**Station signature.** One look through one lens (`kind: rack`): the real nameboard complete and sharp in front of a blurred platform, then the focus moves to the train. Two photos of the same station, said openly in the asset list. Then the station house, then the avenue that leads away, then the map dives to the marker.

**Numbers for every shot** (`quality.py`): source pixels per output pixel, fine detail, shake, light, blocks, twins. Under 0.48 pixels or 5 detail means: find another picture before you zoom. Look for a 20 to 40 megapixel photo when a detail matters (the smiling angel).
**Even frames.** 60 fps footage is decoded at 60 and every second frame is taken by number. FFmpeg's `fps=30` picked frames 1, 3, 2, 1, 3, 2 apart: every walking shot in V2 and V2.1 jerked, and no eye had named it. `quality.py` measures the shake left in each shot; more than 2.4 px needs a reason.
Look what stands under the progress line: it is taken away when the walk is over, and never crosses a face.

Tried and thrown out: joining five neighbouring video frames for more detail. Measured gain zero.

**Shots.** For each stop two to four views that differ in distance: wide, medium, detail, walking. Real speed (`speed` 1). Slower only for a still tower. 2 to 4 s each, up to 6 s when the voice needs calm. `sec` is the second in the long source video, `pieces.json` finds the file.

**Stationwalk Cinematic Grade** (`grade.py`): first the match (exposure, white balance per source), then `lift` for a dark building under a bright sky, then the look: warm highlights, soft shadows with a little navy, calm greens and blues. Never crush blacks, never orange stone. Compare neighbours on one sheet.

**Moves.** One per shot, with a reason. Depth (`parallax`) up to .03, walls must stay straight. Joins: cut inside a place, dissolve for a change of mood, gold ring from the map marker into the real building.

**Type.** Titles Playfair Display, text Inter, navy, gold, warm white. Two subtitle lines at most, 22 signs a second at most. Everything inside `safe` in `theme.ts`.
**Summary** 7 s or more, in the upper 40 %: stops, distance, walking; with visits, food (estimate); what is free, what a tour costs with the year. The map below is placed by `fit`, nothing may cover a marker.

## Stabiliser: measure first

Walks filmed with a gimbal are already calm. The stabiliser then adds shake: in Heidelberg every one of 26 clips was two to six times calmer without it (median 0.6 instead of 1.3 px per frame). Draw a 1.5 s draft with `"stab": 0` and one without, compare `shake` from `quality.py`, keep the calmer one.
