#!/bin/bash
# Fetches short pieces of a long video, picture only: the sound of the source never enters the project.
# fetch.sh <url> <list: name start length> <out dir>
UA="${TRAVEL_VIDEO_UA:-travel-video-tool/1.0 (offline research script)}"
while read n s l; do
  [ -z "$n" ] && continue; [ -s "$3/$n.webm" ] && continue
  for k in 1 2 3; do timeout 50 ffmpeg -v error -y -user_agent "$UA" -ss $s -i "$1" -t $l -map 0:v:0 -an -c copy "$3/$n.part.webm" </dev/null 2>/dev/null && [ -s "$3/$n.part.webm" ] && mv "$3/$n.part.webm" "$3/$n.webm" && break; sleep $((6*k)); done
  [ -s "$3/$n.webm" ] && echo "$n ok" || echo "$n FAILED"; sleep 1.5
done < "$2"
