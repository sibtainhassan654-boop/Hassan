cd /home/user/Hassan/experiments/premium-v2.3/.work/hamburg/raw
c(){ read w h < <(identify -format "%w %h" ph_$2.jpg); W=$(python3 -c "print(int($w*$4))"); X=$(python3 -c "print(int(($w-$W)*$5))"); H=$((W*530/952)); y=$(python3 -c "print(max(0,min($h-$H,int($h*$3))))"); convert ph_$2.jpg -crop ${W}x${H}+$X+$y +repage -resize 1150x -modulate 102,106 -quality 92 /home/user/Hassan/experiments/premium-v2.3/.work/hamburg/public/cards/$1.jpg; }
# number, photo, top, width, left
c 1 tip 0.08 .8 .45; c 3 deich3 0.12 1 0; c 4 fleet 0.08 1 0; c 5 elphi 0.14 1 0; c 6 kgate 0.02 1 0; c 7 michel3 0.06 1 0; c 8 piers 0.15 1 0
ffmpeg -v error -y -ss 5.2 -i ../hi/rathaus.webm -frames:v 1 -vf "crop=1920:1069:0:0,scale=1150:-1,eq=brightness=0.04:saturation=1.1" /home/user/Hassan/experiments/premium-v2.3/.work/hamburg/public/cards/2.jpg
