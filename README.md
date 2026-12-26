# Germany Travel Video Generator

Automated **9:16 (1080×1920, 30 fps, 60–90 s) travel-route videos** for cities, towns and villages in Germany.
One command researches a town, builds a walking itinerary from the main railway station, routes it on real streets,
fetches licence-checked photos and renders a cinematic 3D map video with Remotion + MapLibre.

```bash
npm install
npm run generate -- --city "Nürnberg"
```

## Commands

```bash
npm run generate -- --city "Weiden in der Oberpfalz"            # one-day route, English, ~75 s
npm run generate -- --city "Bamberg" --half-day                   # half-day (5 stops)
npm run generate -- --city "Regensburg" --two-day --duration 90   # two-day (11 stops)
npm run generate -- --city "Nürnberg" --christmas                 # Christmas markets
npm run generate -- --city "Görlitz" --hidden-gems
npm run generate -- --city "Rothenburg ob der Tauber" --photography
npm run generate -- --city "Leipzig" --budget
npm run generate -- --city "Passau" --lang de                     # German version
npm run generate -- --city "Weiden in der Oberpfalz" --preview    # half-res preview + QA frames
npm run generate -- --city "Weiden in der Oberpfalz" --no-render  # research + assets only
npm run generate -- --city "Weiden in der Oberpfalz" --voiceover  # + local, free narration
npm run studio                                                    # open Remotion Studio
```

| Option | Values |
|---|---|
| `--length` / `--half-day` `--one-day` `--two-day` | itinerary length (default one-day) |
| `--mode` / `--christmas` `--hidden-gems` `--photography` `--budget` | tour focus (default classic) |
| `--lang` | `en` (default) or `de` |
| `--stops <n>` | 5 to 8 stops (half-day and one-day). Default: `stopCount` in `cities/<slug>.json`, else 8 or 5. The first ones of `include` are kept, so weak stops go to the end of that list |
| `--duration` | target seconds, 63–90 (default 75, shorter with fewer stops). A final video is always longer than 62 s |
| `--preview` | 540×960 preview MP4 + QA still frames |
| `--preview-seconds <n>` | with `--preview`: render only the first n seconds |
| `--frames` | QA still frames only |
| `--no-render` | stop after research/assets |
| `--voiceover` | narration track in the current narrator voice (German: Piper). Scenes and subtitles are timed to the voice. See "Voice-over" below |
| `--voice <name>` | voice for this run only: `qwen-ryan`, `chatterbox`, a cloned voice, or a Kokoro voice (`bm_daniel`, `bm_george`, …). Default: `voices/active.json` |
| `--concurrency` | browser tabs used for rendering (default 2) |

Automatic daily publishing to Instagram, TikTok and YouTube: [social/AUTOMATION.md](social/AUTOMATION.md) (`npm run auto -- help`).

## What gets generated

`output/<episode>/`

| File | Content |
|---|---|
| `<episode>.mp4` | final H.264 video, 1080×1920, 30 fps |
| `thumbnail.jpg` | cover image |
| `research.json` | full research: candidates + scores, stops, facts with sources, fees, hours, food options, warnings |
| `route.geojson` | walking legs (LineStrings) + stops (Points) |
| `itinerary.md` | timed schedule incl. walking, visits, photo stops, optional lunch |
| `script.md` | narration script with timestamps |
| `subtitles.srt` / `subtitles.vtt` | subtitles timed to the animation |
| `caption.txt` / `hashtags.txt` | Instagram caption and hashtags |
| `ATTRIBUTION.md` | photo authors/licences/source URLs, map + routing attribution, fact sources |

`public/episodes/<episode>/` holds the render inputs (`episode.json`, photos, cached vector tiles).

After the final render, `social-output/<episode>/` holds ready-made packages for Instagram, TikTok and YouTube
(video with a photo opening, covers, texts, posting time, AI label, checklist). See [`social/README.md`](social/README.md).
`--no-social` skips this step.

### Own lines, own clips

An English final render needs a finished `social/copy/<episode>.json` with a `spokenHook`; otherwise it stops
before any work is done. `--preview` and `--no-render` still run. `spokenOverview` and `spokenCta` replace the
standard overview and ending (see [`social/README.md`](social/README.md)).

Put own footage into `public/episodes/<episode>/own/`, named by stop number (`03.mp4`, also `.mov`, `.webm`).
The card of that stop then shows the clip, muted, without a Wikimedia credit. Sound and metadata (such as the
place of recording) are removed from the copy used in the video. Numbers follow the final route, so check them
again when the number of stops changes.

`include`, `order` and `stopCount` in a city file belong to the classic tour. A budget, photo or hidden-gems episode
of the same town searches with its own ranking, or uses its own list: `"modes": {"budget": {"include": […]}}`.

## How it works

```
pipeline/
  cli.ts                  command-line entry point
  research/osm.ts         Nominatim geocoding + Overpass (with mirrors)
  research/pois.ts        attraction discovery & ranking (OSM tags + Wikidata notability)
  research/wikidata.ts    Wikidata items, Wikipedia intros, fact sentence picking
  research/itinerary.ts   station, stop selection, overrides, facts, fees, order, routing, schedule
  route/routing.ts        openrouteservice foot-walking (fallback: FOSSGIS OSRM foot)
  route/optimize.ts       open-path TSP (nearest neighbour + 2-opt) on the walking matrix
  media/commons.ts        Wikimedia Commons photo search + licence verification + FFmpeg resize
  map/tiles.ts            caches OpenFreeMap vector tiles & glyphs for offline rendering
  content/                i18n strings, narration/subtitles/caption/hashtags/attribution, TTS
  render/render.ts        Remotion bundling + renderMedia/renderStill
src/                      Remotion video (React + TypeScript)
  lib/timeline.ts         one timing model shared by video and subtitles
  lib/camera.ts           deterministic cinematic camera (orbit, follow route, arrive, overview)
  lib/mapStyle.ts         original "Night Gold" dark 3D map style
  components/MapScene     MapLibre GL map, route glow line, direction arrows
  components/Markers      numbered golden pins, walker light
  components/Overlays     intro hook, HUD counters, photo cards, outro stats, CTA, attribution
pipeline/social/           Instagram / TikTok / YouTube packages and their checks
cities/<slug>.json        optional per-city curation (facts with sources, fees, include/exclude)
```

### Data accuracy rules built into the pipeline
* Coordinates come only from OpenStreetMap/Wikidata; routes only from a pedestrian router.
* Facts are quoted/condensed from Wikipedia (or curated with a source URL in `cities/<slug>.json`);
  if no source exists, the card shows **no** fact and a warning is logged.
* Years are only shown when Wikidata has year precision.
* Entry is shown as free/paid only when verified (OSM `fee`/`charge` tags, curated source) or for
  public outdoor spaces (squares, parks, gates). Otherwise no entry chip is shown.
* The food budget is labelled as an estimate; entry fees are summed only from verified prices.
* Photos must be PD/CC0/CC BY/CC BY-SA (NC/ND rejected), ≥1000 px, not in AI-generated/map/logo categories.

### Curating a city
Automatic research is a starting point. For a polished episode, add `cities/<slug>.json`
(see `cities/weiden-in-der-oberpfalz.json`) to include/exclude sights, set the order,
and add facts, entry fees and opening hours **with their source URLs**.

## Services & limits (all free)
| Service | Use | Notes |
|---|---|---|
| Nominatim | geocoding | ≤1 req/s (throttled) |
| Overpass API | POIs, station, food | mirrors tried in order (`OVERPASS_URLS`) |
| Wikidata / Wikipedia / Commons | notability, facts, photos | throttled + cached; set `TRAVEL_VIDEO_CONTACT` (email/URL) for better rate limits |
| openrouteservice (HeiGIT) | walking routes + matrix | free key; API moved to `api.heigit.org/openrouteservice`. Set `ORS_API_KEY` locally |
| FOSSGIS OSRM foot | routing fallback | keyless |
| OpenFreeMap | vector tiles + glyphs | cached once per episode |

All HTTP responses are cached in `.cache/http`, so re-running a city costs no API calls.

## Rendering notes
* WebGL runs through SwiftShader (`--gl=swangle`) so it works on servers without a GPU.
  On a machine with a GPU, `REMOTION_GL=angle` is much faster.
* `REMOTION_BROWSER=/path/to/chrome-headless-shell` to use a specific browser.
* Remotion is free for individuals and companies with ≤3 employees; larger companies need a
  [Remotion company licence](https://www.remotion.dev/license).

## Voice-over

All engines run offline and free; all licences allow commercial use. The narration is AI-generated
and `ATTRIBUTION.md` says so.

| Engine | Used for | Licence | Install |
|---|---|---|---|
| [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) 1.7B | English, current narrator (`qwen-ryan`); also `qwen-aiden`, `qwen-serena`, … Emotion is a written instruction (`qwen.style` in `voices/active.json`) | Apache-2.0 | `python3 tools/qwen3-tts/make_samples.py --install-only` |
| [Chatterbox](https://github.com/resemble-ai/chatterbox) (Resemble AI) | English, `chatterbox` (built-in voice) and cloned voices | MIT | `npm run voice -- setup` |
| [Kokoro-82M](https://github.com/hexgrad/kokoro) via `kokoro-js` | English, faster alternative (`bm_daniel`, …) | Apache-2.0 | `npm install`; model (~311 MB) downloads once |
| [Piper](https://github.com/rhasspy/piper) | German (`--lang de`) | MIT, voice CC0 | `pip install piper-tts` |

How the voice, scenes and subtitles stay in sync: every line is recorded and measured first, then
`src/lib/timeline.ts` gives each scene the length its line needs. "Stop N" is spoken while the camera walks
there, the fact while its card is on screen, and subtitles use the same measured times. If the video would pass
90 s, the walking time is dropped from the spoken lines, then the voice speeds up slightly, then the longest
facts stay on the card without being spoken. A sentence is never cut.

### Choosing the narrator

```bash
npm run voice -- setup            # install Chatterbox into .cache/venv-cb (once)
npm run voice -- hardware         # what was detected and how it will be used
npm run voice -- list             # current narrator and cloned voices
npm run voice -- use qwen-ryan    # narrator for all future videos (saved in voices/active.json)
```

The hardware (CUDA GPU, Apple GPU, or CPU cores and free memory) decides the device and the number of
parallel workers, not the model, so a voice sounds the same on every machine. Finished lines are cached in
`.cache/voices/lines`; only changed sentences are generated again. Chatterbox embeds Resemble's inaudible
Perth watermark, and the pipeline keeps it.

### Cloning a voice (optional)

Only clone your own voice, or one whose owner has agreed. Audio and video files both work; FFmpeg extracts the
sound and the part with the most speech (15 s) is used.

```bash
npm run voice -- clone my-recording.mp4 --name my-voice --authorized "My own voice"
npm run voice -- sample my-voice  # writes out/sample-my-voice.wav
npm run voice -- use my-voice
```

Recordings stay in `voices/<name>/`, which is gitignored; back that folder up yourself.
