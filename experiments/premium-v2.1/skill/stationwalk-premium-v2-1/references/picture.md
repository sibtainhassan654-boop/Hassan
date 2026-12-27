# Picture

**Station signature** (`kind: strip`): three pictures above each other, train, nameboard, station house, 604 + 716 + 600 high. The nameboard is always shown whole. Then the avenue away from the station, then the map dives to the station marker.

**Shots.** For each stop two to four views that differ in distance: wide, medium, detail, walking. Real speed (`speed` 1). Slower only for a still tower. 2 to 4 s each, up to 6 s when the voice needs calm. `sec` is the second in the long source video, `pieces.json` finds the file.

**Stationwalk Cinematic Grade** (`grade.py`): first the match (exposure, white balance per source), then `lift` for a dark building under a bright sky, then the look: warm highlights, soft shadows with a little navy, calm greens and blues. Never crush blacks, never orange stone. Compare neighbours on one sheet.

**Moves.** One per shot, with a reason. Depth (`parallax`) up to .03, walls must stay straight. Joins: cut inside a place, dissolve for a change of mood, gold ring from the map marker into the real building.

**Type.** Titles Playfair Display, text Inter, navy, gold, warm white. Two subtitle lines at most, 22 signs a second at most. Everything inside `safe` in `theme.ts`.
**Summary** 7 s or more: stops, distance, walking, with visits, food (estimate), free entry. Route visible below.
