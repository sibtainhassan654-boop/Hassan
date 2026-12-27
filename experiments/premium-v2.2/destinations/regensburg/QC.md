# Quality report, Regensburg Premium V2.2

## Measured on the exported film

```
OK    picture                    1080x1920 30/1 h264 yuv420p, 17.1 Mbit/s, 315 MB
OK    sound format               aac 48000 2 channels
OK    bit rate                   picture 16.8 Mbit/s, sound 253 kbit/s
OK    source footage silent      111 clips, none has a sound track
OK    length                     147.28 s, planned 147.28 s
OK    no black pictures          none
OK    no frozen pictures         none
OK    no unintended silence      none
OK    loudness                   -14.0 LUFS, range 2.9 LU
OK    no clipping                true peak -1.8 dB
OK    subtitles complete         53 phrases
OK    reading speed              fastest 22 signs a second: "a bet with the builder of the cathedral."
OK    subtitles two lines        longest 40 signs
OK    titles do not overlap      8 titles, shortest 1.5 s
OK    map share                  {'footage %': 47, 'photos %': 38, 'map %': 13}
OK    all stops in the free area station and 7 stops, text ends above 790 px
OK    calm camera                median 0.52 px, highest (4.54, 's17_door')
OK    no picture twice           only first and last picture are alike, on purpose
OK    footsteps behind the voice 10.6 dB under it at their loudest
OK    voice clear in the mix     97 % of the words recognised over music and ambience
RESULT all checks passed
```

## Sound against V2.1

| | V2.1 | V2.2 |
|---|---|---|
| Loudest footstep or ambience | -6.3 dB, as loud as the voice | -14.6 dB, 10.6 dB under the voice |
| Lane at 0:37, steps and air | -27.8 dB | -38.1 dB |
| Last seconds, water | -33.2 dB with splashes up to -8.5 dB | -40.9 dB, no splashes |
| Recordings for the steps | one, looped, with a crackling floor (-17 dB) | 39 steps from a bank of 70 clean ones (-27 to -68 dB), none twice |

Search for people in everything except the narrator (AST, 15 windows of 10 s): highest 0.167 at 0:40, all others under 0.04. The limit is 0.15, so 0:40 was looked at alone: only wind and a bell play there, the wind recording itself gives 0.003, and the same place cut 2 to 6 s later gives 0.001 to 0.005. False alarm. Music in five samples: at most 0.026.

## Picture

Left-over shake in walking shots: lane 10.3 to 2.3 px, couple 3.9 to 1.6 px, all clips median 0.5 px. Reason: uneven frame choice when going from 60 to 30 frames. V2 and V2.1 had it too.
Every shot has numbers in `quality.json`. Accepted on purpose: `s17_door` (climbing stairs moves), `s38_pillar` and `s40_spires` (evening sky, little detail), `s13_stones` (0.47 source pixels), first and last picture alike (loop).

## Seen

Three frames of all 56 shots of the first full render, then the two shots changed after it. Nobody has watched it in motion or listened to it: that is up to you.

## Found and fixed after the first render

| Found | Fixed |
|---|---|
| Summary map stood still for 6 s | slow drift |
| Progress line crossed the stone man's face | line ends with the walk |
| Cathedral was named, but not in the picture | other shot |
| Cathedral door at the edge of the frame | reframed |
| Markers 4 and 5 covered each other | they lean apart |

## Tried and thrown out

Joining five neighbouring video frames for more detail: measured gain zero.

## Limits that remain

- Walking footage is 1080p, cropped upright (0.53 source pixels per pixel). The server refuses the 4K original.
- Real footage 47 %, photos 38 %, station view 2 %, map 13 %. No free video exists there of the station, the palace and St. James.
- The station view joins two real photos of this station.
- The walk is from autumn 2020: masks in the distance. Scaffolding on one tower.
- 15 of 19 photos are share-alike, see `ASSETS.md`.
- "1135, so dry that people crossed on foot" has one source.
