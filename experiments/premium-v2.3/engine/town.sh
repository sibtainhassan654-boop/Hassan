# One V2.3 film of a town. bash engine/town.sh <town> timing|cards|dive|picture|maps|sound|film|check|post
# <town>/ holds the texts and plans, .work/<town>/ everything temporary. Tools of V2.2 are only called, never changed.
set -e; cd "$(dirname "$0")/.."; T=$1; V=../premium-v2.2/engine; W=.work/$T; P=.work/env/bin/python; Q=../../tools/qwen3-tts/.venv/bin/python; EP=../../public/episodes/$(python3 -c "import json;print(json.load(open('$T/meta.json')).get('episode','$T'))")/episode.json; [ -f $T/episode.json ] && EP=$T/episode.json; OUT=out/$T-v2.3.mp4
case $2 in
  timing) python3 $T/plan.py; $Q $V/timing.py $T/script.json $T/plan.json $W/voice $W; python3 engine/build.py $W/timing.json $T/maps.json $T/meta.json $EP $W ;;
  cards) bash $T/cards.sh ;;
  dive) $P engine/dive.py $T/opening.json $W/raw $W/public/dive ;;
  picture) $P $V/picture/shots.py $W/shots.json $W/raw $W/public/shots; $P $V/picture/quality.py $W/shots.json $W/raw $W/public/shots $W/quality.json ;;
  maps) npx tsx $V/maps.ts $EP $W/maps.json $W/public ;;
  sound) $Q $V/audio/mix.py $W/timing.json $T/sound.json $W $W/public/mix.wav ;;
  film) npx tsx engine/render.ts $W/edit.json $W/public $OUT --rate 17M --jobs 3 ;;
  check) HF_HUB_OFFLINE=1 $Q engine/qc.py $OUT $W/timing.json $W/edit.json ;;
  phone) ffmpeg -v error -y -i $OUT -c:v libx264 -preset faster -profile:v high -level 4.1 -pix_fmt yuv420p -tag:v avc1 -b:v 4900k -maxrate 7500k -bufsize 10000k -c:a aac -b:a 192k -ar 48000 -movflags +faststart out/$T-v2.3-iphone.mp4 ;;
esac
