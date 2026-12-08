#!/bin/sh
# Two movie libraries made of one tiny clip: 5 titles everyone may see, 120 in a private one.
set -eu
clip=/tmp/clip.mp4
/usr/lib/jellyfin-ffmpeg/ffmpeg -loglevel error -f lavfi -i color=c=black:s=64x64:d=1 -pix_fmt yuv420p "$clip"

add() {
  mkdir -p "/media/$1/$2 (2020)"
  cp "$clip" "/media/$1/$2 (2020)/$2 (2020).mp4"
}

for title in "Harbor Lights" "Paper Boats" "Garden Clock" "Winter Kite" "Blue Lantern"; do
  add family "$title"
done

add private "Harbor Secrets"
for n in $(seq -w 1 119); do
  add private "Vault Reel $n"
done
