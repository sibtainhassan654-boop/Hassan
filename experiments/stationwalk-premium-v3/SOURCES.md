# Sources and what is certain

Read on 28 December 2026. "Assumed" means: drawn so that the picture is complete, not claimed as a fact on screen.

## Test A: map of Nuremberg
- Footprints, heights, roads, water, parks: vector tiles in `public/episodes/nuernberg/tiles` (OpenStreetMap, OpenMapTiles schema). © OpenStreetMap contributors (ODbL), OpenMapTiles.
- Route: walking legs in `episode.json` (openrouteservice).
- Simplified: pitched roofs on small houses (they stay inside the height given by the data), lit windows, colours. The ground is flat: the real castle hill is missing, because there is no height data in the tiles.

## Test B: the Deep Well
| Item | Value | Source |
|---|---|---|
| Depth | shown as "about 50 m" | Bavarian Palace Administration: "fast 50 Meter" (almost 50); City of Nuremberg: "gut 50 Meter" (a good 50), both read as search extracts because the hosts are blocked here. German Wikipedia "Kaiserburg Nürnberg": 53 m, with Baier et al. 2012, Geologische Blätter für Nordost-Bayern 62, in its literature |
| Width | 2.2 m at the top to 1.7 m | German Wikipedia "Kaiserburg Nürnberg" |
| Sinwell Tower | 41 m | German Wikipedia "Kaiserburg Nürnberg" |
| Rock | sandstone (Burg-, Stuben-, Blasensandstein) | same article |
| Assumed | thickness and colour of the layers, winch, lantern, inside of the well house, neighbouring houses, exact house sizes (estimated from photographs) | |

Photographs used only to look at, not shown: "Nürnberg, Burg, Tiefer Brunnen Haus-20160304-003", "Nürnberg, Burg, Brunnenhaus und Sinwellturm-20160304-001" (Tilman2007, CC BY-SA 4.0), "Nürnberg, Burg, Tiefer Brunnen, 001 to 003" (Wikimedia Commons).

## Test C: Porta Praetoria, Regensburg
| Item | Source |
|---|---|
| North gate of the legion fortress, finished in 179 | German Wikipedia "Porta praetoria (Regensburg)" |
| Two passages between two half-round towers, proved in 1971 by the foundation of the second tower | same article |
| Left (east) tower, a good 11 m high, and the right passage survive | same article |
| Assumed | total height (18.6 m in the model; one travel page says once 20 m, the literature could not be read), upper floors, battlements, size of the stones, guards, rooms behind, and which single stones are lost. The house of today is simplified |

Not found: Aumüller's building survey (2002) could not be opened here. Read it before this scene is used in a published film.
Photographs used only to look at: "2023-04-29 Porta Praetoria Regensburg 2" (Burkhard Mücke, CC BY-SA 4.0) and the photo of the existing Regensburg episode.

## Sound
Made by `sound/mix.py`. Only two recordings: FSD50K 180328 (wind) and 426216 (church bell), CC0 according to the earlier V2.2 check. No voices, no sound of any video.
