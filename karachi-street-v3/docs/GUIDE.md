# Karachi Street V3: production guide

## Art direction
- Stylised animated-film people: real anatomy, head about 1.5x, eyes about 1.7-2x MakeHuman scale. Never primitive shapes for characters.
- Set: narrow mohalla street, 7 m road, shops below, balconies above. Fix the camera side: -Y looks into the sunset.
- Show warmth, community and humour first. Trash and open drains are background detail, never the subject.
- Dusk sky is constant. A power cut changes electric light only; the sky, phone screens, stove flame, headlights and one generator shop stay.

## Permanent cast (`lib/characters.py`; seed + targets = same face every time)
| Name | Function | Look | Voice |
|---|---|---|---|
| Bilal | `hero()` | quiff, teal kameez, white shalwar, brown chappal; polite, over-optimistic | ur-PK-AsadNeural +4% +6Hz |
| Shani | `thief()` | black tee, jeans, dark cap, red rumaal (`mode(True)` up, `mode(False)` round the neck); tough outside, soft inside | ur-IN-SalmanNeural +6% -10Hz |
| Chacha | `uncle()` | topi, waistcoat, white moustache; one dry line per episode | hi-IN-MadhurNeural -14% -16Hz |
| Ammi | `ammi()` | maroon kameez, dupatta; heard on the phone | ur-PK-UzmaNeural -6% -4Hz |
| Chotu | `chaiwala()` | orange tee, messy hair; background mischief | none yet |
| Dukandar, bachay, rahgeer, rickshaw wala | `shopkeeper() kid(i) walker(i) rickshawala()` | background | crowd layer |

## Voice rules
Whole sentences only. One fixed voice and base pitch per person; change only small rate/pitch per line (max about 20 Hz). No vibrato, no spliced words. Pauses inside a line are cut to 0.24 s. Write Urdu script for Urdu voices, Devanagari for the Hindi voice.

## Animation rules
- Pose keys overshoot slightly (`back`) and carry anticipation; breathing, sway, blinks (about every 2.7 s) and gaze are always on.
- Feet are IK-planted; `gait()` keeps the stance foot fixed. Keep the root still inside a shot unless walking.
- Props attach to real palms (`hold`, `ear`); hand-overs happen at one shared point.
- Emotions live in `EMO`; blend 0.12 s for shock, 0.4-0.7 s for sadness. Speech damps the emotional mouth.

## Shot library (see `update()` in `episode.py`)
tracking walk, wide street, seated medium, close-up push-in, over-the-shoulder, low bike arrival, two-shot with sky, phone insert, slow emotional push, celebration low wide. Lenses 27-52 mm, f/1.8-8. All dialogue cameras stay on one side of the actors.

## Lighting presets
`power(t,y)` rolls the outage along the street; `genset` relights one shop; `key` (cool sky fill), `rim` (sunset), `warm` (street) are per shot. Exposure 0.22 lit, 0.72 dark.

## Sound rules
Everything original and synthesised in `sound.py`. Ambience -> foley -> music -> dialogue, bed ducked under speech, final -14 LUFS, true peak at or below -1.5 dB. Near-silence of about 0.5 s before the driest punchline. No cartoon bubbles, no random whooshes.

## Comedy rules
1. The picture contradicts the line. 2. Everyone is polite in absurd situations. 3. One honest emotional turn. 4. Plant the last joke in the background before anyone notices it. 5. Last line loops to the first. Never mock poverty, faith, ethnicity or accents.

## Render settings that fit a 4-core CPU without a GPU
Cycles, 540x960, 5 samples + OpenImageDenoise, 3 bounces, persistent data, two processes: about 7 s per frame. Software Eevee took 5+ s on an empty scene, so it is not worth it here. With a GPU use 1080x1920 and 64 samples.

## QC on the exported file
Look at frames from every shot and across every cut; feet, hands, phone contact, faces, screen direction; caption length (2 lines, under 940 px) and spelling; transcribe the final mix; loudness and peak; duration, fps, codec; V2 checksums unchanged.
