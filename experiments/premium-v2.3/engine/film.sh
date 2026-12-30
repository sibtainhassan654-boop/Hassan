# One V2.3 preview, step by step. bash engine/film.sh timing|picture|maps|sound|film
# Tools of V2.2 are only called, never changed. Everything temporary stays in .work/.
set -e; cd "$(dirname "$0")/.."; V=../premium-v2.2/engine; W=.work; P=$W/env/bin/python; Q=../../tools/qwen3-tts/.venv/bin/python; EP=../../public/episodes/frankfurt-am-main/episode.json
case $1 in
  timing) python3 frankfurt/plan.py; $Q $V/timing.py frankfurt/script.json frankfurt/plan.json $W/voice $W; python3 engine/build.py $W/timing.json frankfurt/maps.json frankfurt/meta.json $EP $W ;;
  picture) $P $V/picture/shots.py $W/shots.json $W/raw $W/public/shots; $P $V/picture/quality.py $W/shots.json $W/raw $W/public/shots $W/quality.json ;;
  maps) npx tsx $V/maps.ts $EP $W/maps.json $W/public ;;
  sound) $Q $V/audio/mix.py $W/timing.json frankfurt/sound.json $W $W/public/mix.wav ;;
  film) npx tsx engine/render.ts $W/edit.json $W/public out/frankfurt-v2.3-preview.mp4 --rate 17M --jobs 3 ;;
esac
