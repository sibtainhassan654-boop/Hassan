# Quality report, Regensburg Premium V2.1

## Measured

```
OK    picture                    1080x1920 30/1 h264 yuv420p, 14.0 Mbit/s, 219 MB
OK    sound format               aac 48000 2 channels
OK    bit rate                   picture 13.8 Mbit/s, sound 253 kbit/s
OK    source footage silent      97 clips, none has a sound track
OK    length                     124.50 s, planned 124.49 s
OK    no black pictures          none
OK    no frozen pictures         none
OK    no unintended silence      none
OK    loudness                   -14.0 LUFS, range 3.0 LU
OK    no clipping                true peak -1.4 dB
OK    subtitles complete         47 phrases
OK    reading speed              fastest 20 signs a second: "About three hours,"
OK    subtitles two lines        longest 40 signs
OK    titles do not overlap      8 titles, shortest 1.4 s
OK    map share                  {'footage %': 45, 'photos %': 36, 'map %': 16}
OK    voice clear in the mix     95 % of the words recognised over music and ambience
RESULT all checks passed
```

Search for people in everything except the narrator (AST, 527 kinds of sound, 25 windows of 10 s): ambience and effects at most 3 %, music at most 2 %. Limit is 15 %.
Facts: 12 confirmed, 2 with one source (the dry summer of 1135, spires 105 m), 2 estimates (3 hours, food).
Render of the film: 433 s. Pictures about 11 min, map about 16 min, music about 12 min, voice about 40 min, on 4 processor cores without a graphics card.

## Seen

Three frames of all 46 shots, and the joins at the start of each. Nobody has watched it in motion or listened to it: that is up to you.

## Found and fixed

| Found | Fixed |
|---|---|
| V2 used the sound of the walking video as ambience: people could be heard | pieces fetched without sound, new ambience from CC0 recordings |
| Five of 25 new recordings had voices hidden in them | refused by `soundcheck.py` |
| Narrator said another word than "until" in one take | other take used |
| "Steinerne Brücke" and "Neupfarrkirche" sounded English | spoken in German by the same voice and joined |
| Shots came 4 s late from the source | index of the pieces corrected |
| A dark moment before the station panels | panels slide in over the train |
| Note about the synagogue too short to read | now 3.2 s |
| White skies turned grey under the text | dark layer reduced, shadow behind the letters instead |

## Limits that remain

- The 4K original of the walk is refused by the server (HTTP 429). Source is 1080p, cropped to upright and enlarged 1.8 times. It is not true high resolution.
- No free video exists there of the station, St. Emmeram or St. James: photos with moving camera. Real footage is 45 %, not 65 %.
- The walk is from autumn 2020: a few people wear masks in the distance.
- Scaffolding on one cathedral tower is visible in a few shots.
- 13 of 18 photos are share-alike, see `ASSETS.md`.
