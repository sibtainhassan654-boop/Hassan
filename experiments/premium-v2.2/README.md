# Stationwalk Premium V2.2 (experiment)

V1 stays the default, V2 and V2.1 stay as they were. Nothing here publishes anything; the daily publishing never looks into this folder.

| | V1 | V2.1 | V2.2 |
|---|---|---|---|
| Start | `npm run generate -- --city "Bremen" --voiceover` | `/stationwalk-premium-v2-1` | `/stationwalk-premium-v2-2` |
| Result | `output/<town>/` | `experiments/premium-v2.1/out/` | `experiments/premium-v2.2/out/` |

**Switch on or off.** The skill runs only when somebody types its name (`disable-model-invocation: true`).
Off for good: `rm .claude/skills/stationwalk-premium-v2-2`. On again: `ln -s ../../experiments/premium-v2.2/skill/stationwalk-premium-v2-2 .claude/skills/`.
(Skill names may only hold letters, digits and hyphens, so 2.2 is written 2-2.)

## Steps for one town

`E=experiments/premium-v2.2`, `D=$E/destinations/<town>`, `W=$E/.work`, `QP` = Python of `tools/qwen3-tts/.venv`, `P` = Python of `$W/env` (the packages are listed in `experiments/premium-v2/README.md`).

| Step | Command |
|---|---|
| Look at every second of a walk | `$P $E/engine/picture/scout.py measure <small pieces> $W/scout`, then `scout.py pick $W/scout --ask "a narrow old alley" --sheet x.jpg` |
| Fetch pieces, picture only | `$E/engine/picture/fetch.sh <url> $D/pieces.txt $W/hi` (then `pieces.json`: first and last second of each) |
| Voice | `$QP $E/engine/audio/narrate.py $D/script.json $W/voice --takes 2 --pron $E/engine/audio/pronunciation.json` |
| Difficult names | `$QP $E/engine/audio/names.py $W/names German "bruecke=Das ist die Steinerne Brücke."`, `phonemes.py`, `splice.py` |
| Timing | `$QP $E/engine/timing.py $D/script.json $D/plan.json $W/voice $W` |
| Edit list | `python3 $E/engine/build.py $W/timing.json $D/maps.json $D/meta.json $W` |
| Facts | `python3 $E/engine/facts.py $D/facts.json $W/timing.json $W/edit.json` |
| Pictures | `$P $E/engine/picture/shots.py $W/shots.json $W/raw $W/public/shots` (`--proxy` for a draft) |
| Mark the shots | `$P $E/engine/picture/quality.py $W/shots.json $W/raw $W/public/shots $W/quality.json` |
| Map | `npx tsx $E/engine/maps.ts public/episodes/<town>/episode.json $W/maps.json $W/public` |
| Music | `$P $E/engine/audio/music.py $W/models/ace $W/music 132 80 a:21,b:34 "<description>" "D major"` |
| Sounds without people | `$P $E/engine/audio/soundcheck.py <files>` |
| Footsteps | `$P $E/engine/audio/steps.py bank $W/bank <recordings>`, then `steps.py walk $W/bank $W/timing.json $D/sound.json $W/shots.json $W/raw $W/steps.wav` |
| Mix | `$QP $E/engine/audio/mix.py $W/timing.json $D/sound.json $W $W/public/mix.wav` |
| Film | `npx tsx $E/engine/render.ts $W/edit.json $W/public $E/out/<town>-premium-v2.2.mp4` |
| Quality | `$QP $E/engine/qc.py <film> $W/timing.json $W/edit.json` |
| Papers | `engine/assets.py`, `engine/shotlist.py` |
