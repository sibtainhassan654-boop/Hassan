# After the film: phone copy, first 15 seconds, before/after. bash engine/deliver.sh
set -e; cd "$(dirname "$0")/.."; F=out/frankfurt-v2.3-preview.mp4; O=../premium-v2.2/out/frankfurt-am-main-premium-v2.2.mp4; [ -f $O ] || O=../premium-v2.2/out/frankfurt-am-main-premium-v2.2-small.mp4
PH="-c:v libx264 -preset medium -profile:v high -level 4.1 -pix_fmt yuv420p -tag:v avc1 -c:a aac -b:a 192k -ar 48000 -movflags +faststart"; B=src/fonts/barlow.ttf
ffmpeg -v error -y -i $F $PH -b:v 5000k -maxrate 7500k -bufsize 10000k out/frankfurt-v2.3-iphone.mp4
ffmpeg -v error -y -i $F -t 15 -af "afade=t=out:st=14.4:d=0.6" $PH -crf 19 out/frankfurt-v2.3-opening-15s.mp4
for x in "$O|BEFORE  V2.2|a" "$F|AFTER  V2.3|b"; do IFS='|' read f t n <<< "$x"; convert -size 540x90 xc:'#0b1322' -fill "$([ $n = a ] && echo '#f5f1e8' || echo '#f4c15d')" -font DejaVu-Sans-Bold -pointsize 38 -gravity center -annotate 0 "$t" .work/lab_$n.png; done
ffmpeg -v error -y -t 15 -i $O -t 15 -i $F -loop 1 -t 15 -i .work/lab_a.png -loop 1 -t 15 -i .work/lab_b.png -filter_complex "[0:v]scale=540:960,setsar=1[a];[1:v]scale=540:960,setsar=1[b];[2:v][a]vstack[l];[3:v][b]vstack[r];[l][r]hstack,fps=30[v]" -map "[v]" -map 1:a -t 15 $PH -crf 20 out/frankfurt-before-after-15s.mp4
