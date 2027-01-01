cd /home/user/Hassan/experiments/premium-v2.3/.work/berlin1/raw
c(){ read w h < <(identify -format "%w %h" ph_$2.jpg); W=$(python3 -c "print(int($w*$4))"); X=$(python3 -c "print(int(($w-$W)*$5))"); H=$((W*530/952)); y=$(python3 -c "print(max(0,min($h-$H,int($h*$3))))"); convert ph_$2.jpg -crop ${W}x${H}+$X+$y +repage -resize 1150x -modulate 102,106 -quality 92 /home/user/Hassan/experiments/premium-v2.3/.work/berlin1/public/cards/$1.jpg; }
# number, photo, top, width, left
c 1 rei 0 .67 .5; c 2 gatebig 0.03 1 0; c 3 mem 0.12 1 0; c 4 pots 0.25 1 0; c 5 topo 0.05 1 0; c 6 charb 0.2 1 0; c 7 gendeve 0.1 1 0; c 8 lib 0.52 1 0
