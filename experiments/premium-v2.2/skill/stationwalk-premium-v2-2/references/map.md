# The walking map

The map is the signature: it answers "where am I" and "how far is it". It is never a pause.

- about 15 % of the film: one dive from the region to the station marker that runs on into the first leg (about 4 s), 3 short legs (2 to 2.5 s), the whole walk behind the summary (7 to 10 s).
- Not every leg needs the map. Show the ones where direction or distance changes.
- The camera follows the walker, looks ahead, and lands on the marker. The marker lights up, its ring opens into the first real picture of the place.
- Keys in `maps.json`: `at` (`stop3`, `walker`, `route` or a coordinate), `zoom`, `pitch`, `bearing`. Land at zoom 17 to 17.3, pitch 60 to 66. Turn at most 40 degrees in one leg.
- `walk` counts legs: `[2, 4]` draws legs 3 and 4.
- High buildings glow gold: check that the cathedral stands where the camera looks.
- The route comes from the V1 episode data and is never bent to look nicer.
- Every frame is a function of the frame number, so renders repeat exactly. Clips are cached, the edit can change without drawing the map again.
- Name OpenStreetMap contributors and OpenMapTiles on every map picture.
- Every leg shows minutes and metres while it is drawn (`legs` in `meta.json`).
- Stops that were visited are full gold, the next one glows, later ones are dark and a little transparent.
- The last map uses `fit: {box, pitch, bearings}`: the camera tries bearings and zooms until the station, all stops with their markers and the whole route lie inside the box. It writes `<id>.pins.json`, and `qc.py` checks it.
