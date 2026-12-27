# Stationwalk Premium V2 (experiment)

A separate production system for cinematic travel films. **V1 is not touched and stays the default.** Nothing here publishes anything, and the daily publishing never looks into this folder.

| | V1 | V2 |
|---|---|---|
| Start | `npm run generate -- --city "Bremen" --voiceover` | type `/stationwalk-premium-v2` in Claude Code, or run the steps below |
| Result | `output/<town>/` | `experiments/premium-v2/out/` |
| Remove | | delete `experiments/premium-v2` and `.claude/skills/stationwalk-premium-v2` |

## Steps for one town

`E=experiments/premium-v2`, `D=$E/destinations/<town>`, `W=$E/.work`. `QP` is the Python of `tools/qwen3-tts/.venv`, `P` the Python of `$W/env`.

| Step | Command |
|---|---|
| Voice | `$QP $E/engine/audio/narrate.py $D/script.json $W/voice --takes 3 --pron $E/engine/audio/pronunciation.json` |
| Names | `$QP $E/engine/audio/phonemes.py $W/models/phon $W/voice/<line>.wav` |
| Timing | `$QP $E/engine/timing.py $D/script.json $D/plan.json $W/voice $W` |
| Edit list | `python3 $E/engine/build.py $W/timing.json $D/maps.json $D/meta.json $W` |
| Pictures | `$P $E/engine/picture/shots.py $W/shots.json $W/raw $W/public/shots` (add `--proxy` for a quick look) |
| Map | `npx tsx $E/engine/maps.ts public/episodes/<town>/episode.json $W/maps.json $W/public` |
| Music | `$P $E/engine/audio/music.py $W/models/ace $W/music 84 76 a:11,b:27,c:42 "<description>" "D major"` |
| Beats | `$P $E/engine/audio/beats.py $W/models/beat/model.safetensors $W/models/beat/config.json $W/music/*.wav` |
| Mix | `$QP $E/engine/audio/mix.py $W/timing.json $D/sound.json $W $W/public/mix.wav` |
| Film | `npx tsx $E/engine/render.ts $W/edit.json $W/public $E/out/<town>-premium-v2.mp4` |
| Check | `$QP $E/engine/qc.py $E/out/<town>-premium-v2.mp4 $W/timing.json $W/edit.json` |
| Papers | `engine/assets.py` (sources, credits) and `engine/shotlist.py` (timeline) |

Run the voice alone, and one heavy step at a time: 16 GB of memory is enough for each, not for two.

## What it needs besides V1

Python packages in `$W/env` only: diffusers 0.43, transformers 5, opencv, onnxruntime, beat-this. No new Node packages.
Models in `$W/models`, all free: Depth Anything V2 Small (Apache-2.0), ACE-Step 1.5 XL turbo (MIT, 11 GB), Beat This (MIT), wav2vec2 phoneme recogniser (Apache-2.0).
Everything in `.work` can be made again and is not in Git.
