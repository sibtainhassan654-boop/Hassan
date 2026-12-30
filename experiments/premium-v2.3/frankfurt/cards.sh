cd /home/user/Hassan/experiments/premium-v2.3/.work/raw
# number photo top (part of the height where the crop starts)
c(){ read w h < <(identify -format "%w %h" ph_$2.jpg); W=$(python3 -c "print(int($w*$4))"); X=$(python3 -c "print(int(($w-$W)*$5))"); H=$((W*580/954)); y=$(python3 -c "print(max(0,min($h-$H,int($h*$3))))"); convert ph_$2.jpg -crop ${W}x${H}+$X+$y +repage -resize 1150x -modulate 102,106 -quality 92 ../public/cards/$1.jpg; }
c 1 opera 0.1 .62 .45; c 2 tower3 0.02 1 0; c 3 goethe 0.02 1 0; c 4 paul 0.2 1 0; c 5 roemer 0.02 .95 0; c 6 dom 0.0 1 0; c 7 bridge 0.05 1 0
