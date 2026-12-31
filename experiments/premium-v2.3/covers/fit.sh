# The owner's covers, moved 80 px down so that the profile grid (3:4) does not cut the name. The plain sky at the top is stretched by that much, nothing else changes.
# bash covers/fit.sh <folder with the 1080x1920 originals>
cd "$(dirname "$0")"; for f in "$1"/*.jpg; do convert \( "$f" -crop 1080x90+0+0 +repage -resize 1080x170! \) \( "$f" -crop 1080x1750+0+90 +repage \) -append -quality 94 final/$(basename "$f"); done
