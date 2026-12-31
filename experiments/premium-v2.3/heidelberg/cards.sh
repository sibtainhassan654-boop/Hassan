cd "$(dirname "$0")/../.work/heidelberg/raw"
# number, photo, top (part of the height), width (part), left
c(){ read w h < <(identify -format "%w %h" ph_$2.jpg); W=$(python3 -c "print(int($w*$4))"); X=$(python3 -c "print(int(($w-$W)*$5))"); H=$((W*530/952)); y=$(python3 -c "print(max(0,min($h-$H,int($h*$3))))"); convert ph_$2.jpg -crop ${W}x${H}+$X+$y +repage -resize 1150x -modulate 102,106 -quality 92 /home/user/Hassan/experiments/premium-v2.3/.work/heidelberg/public/cards/$1.jpg; }
c 1 peter 0.1 1 0; c 2 heads 0.05 1 0; c 3 ritter 0.1 1 0; c 5 bridge 0.12 1 0; c 6 pano 0.2 .5 .7
convert /home/user/Hassan/public/episodes/heidelberg/photos/04.jpg -crop 1280x713+0+200 +repage -resize 1150x -modulate 102,106 -quality 92 /home/user/Hassan/experiments/premium-v2.3/.work/heidelberg/public/cards/4.jpg
