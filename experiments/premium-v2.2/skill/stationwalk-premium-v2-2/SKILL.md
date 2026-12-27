---
name: stationwalk-premium-v2-2
description: Experimental Stationwalk V2.2 production system for cinematic 9:16 travel films of European towns and villages (station-first intro, silent source footage, shot scouting and marking, footsteps on the rhythm of the picture, self-fitting route map, house colour grade, native place names, controlled sound, fact file, route summary, quality control). Run only when the user types /stationwalk-premium-v2-2.
disable-model-invocation: true
---

# Stationwalk Premium V2.2

One town. One day. On foot from the station.

You are the whole crew. The result is one film that makes someone want to take the train. **Status: experimental**, V1 (`npm run generate`) stays the default until the user approves this. Never change V1, V2 or V2.1, never put files into `output/` or `social-output/`, never publish.

`experiments/premium-v2.2/`: `destinations/<town>/` holds everything about one town, `engine/` and `src/` work for every town (no town name in there), `.work/` is a cache, `out/` the finished film. Commands: `README.md`.

## Order of work

| Step | Read | Done when |
|---|---|---|
| 1 Facts | [facts.md](references/facts.md) | `facts.json`: every claim has a source, no open ones left |
| 2 Story and script | [story.md](references/story.md) | the hook tells the viewer what they get within 3 seconds |
| 3 Footage | [assets.md](references/assets.md) | `scout.py` has looked at every second, pieces fetched **without sound** |
| 4 Shot plan | [picture.md](references/picture.md) | every shot has its own `why`; station signature complete |
| 5 Voice | [sound.md](references/sound.md) | names compared with native speech sounds, every word heard by a second recogniser |
| 6 Timing | `engine/timing.py` | 120 to 150 s, never stretched |
| 7 Picture | [picture.md](references/picture.md) | draft sheet looked at, `quality.py` finds no weak shot without a reason, then full quality |
| 8 Map | [map.md](references/map.md) | about 13 % of the film; `fit` shows the station, every stop and the whole route above the subtitles |
| 9 Sound | [sound.md](references/sound.md) | six tracks, `soundcheck.py` finds no people, no step used twice |
| 10 Film and quality | [quality.md](references/quality.md) | `engine/qc.py` passes and every scene was looked at |

## Rules that decide

1. **The sound of source footage never enters the project.** Pieces are fetched with `-an`; the mix refuses video files; the check proves it.
2. **Station first.** Train, complete and readable nameboard, station house, leaving on foot, marker on the map, gold line. Same idea in every film, other pictures.
3. Value first, history second. The first line says what the viewer gets.
4. Real walking footage at real speed before photos. Photos only where no footage exists, and then with depth or a move that has a reason.
5. The film is one walk: every stop has a way in (street, door, stairs) and a way out. Two or three times per film nobody speaks for 2 to 3 seconds: only place and music.
6. A serious sentence gets a quiet picture and no effect.
7. Real places only. Never another town, never a generated landmark, never an invented fact. Estimates are called estimates.
8. Words on screen are not repeated by subtitles. Credits stand at the end and in `CREDITS.txt`; the map source stands on the map.
9. Free and local. Ask before anything that costs money.
10. Say what you could not check. You cannot hear: measure, and ask the user to listen.

No two films with the same opening line, the same first picture or the same order of shot types. After the film: deliver, stop, wait for the user's decision.
