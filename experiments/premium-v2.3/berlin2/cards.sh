cd /home/user/Hassan/experiments/premium-v2.3/.work/berlin2/raw
c(){ read w h < <(identify -format "%w %h" ph_$2.jpg); W=$(python3 -c "print(int($w*$4))"); X=$(python3 -c "print(int(($w-$W)*$5))"); H=$((W*530/952)); y=$(python3 -c "print(max(0,min($h-$H,int($h*$3))))"); convert ph_$2.jpg -crop ${W}x${H}+$X+$y +repage -resize 1150x -modulate 102,106 -quality 92 /home/user/Hassan/experiments/premium-v2.3/.work/berlin2/public/cards/$1.jpg; }
# number, photo, top, width, left
c 1 ober2 0.12 1 0; c 2 mural 0.1 1 0; c 3 tvclouds 0.25 1 0; c 4 niko 0.15 1 0; c 5 cath 0.08 1 0; c 6 museum2 0.05 1 0; c 7 hof 0.1 1 0; c 8 syn 0.1 1 0
