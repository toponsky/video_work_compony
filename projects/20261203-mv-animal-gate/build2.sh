#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT=out; mkdir -p $OUT
G=clips/group3d-b-dance.mp4
S=clips/teddy3d-dance.mp4
W=1080; H=1920; FPS=24; BAR=3.75
seg () { ffmpeg -v error -y -ss "$2" -t "$3" -i "$1" \
  -vf "scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},fps=${FPS},setsar=1" -an \
  -c:v libx264 -crf 18 -preset fast "$4"; }
seg "$G" 0    "$BAR" $OUT/n1.mp4
seg "$S" 0    "$BAR" $OUT/n2.mp4
seg "$G" 1.90 "$BAR" $OUT/n3.mp4
seg "$S" 1.90 "$BAR" $OUT/n4.mp4
printf "file '%s'\n" "$PWD/$OUT/n1.mp4" "$PWD/$OUT/n2.mp4" "$PWD/$OUT/n3.mp4" "$PWD/$OUT/n4.mp4" > $OUT/list2.txt
ffmpeg -v error -y -f concat -safe 0 -i $OUT/list2.txt -c copy $OUT/video2.mp4
ffmpeg -v error -y -i $OUT/video2.mp4 -i $OUT/trend-norm.wav \
  -vf "ass=subs2.ass" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 192k -shortest -movflags +faststart $OUT/final-trend-2.mp4
ffprobe -v error -show_entries format=duration,size -of default=nw=1 $OUT/final-trend-2.mp4
