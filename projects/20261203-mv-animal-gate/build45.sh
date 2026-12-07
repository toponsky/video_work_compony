#!/bin/bash
# 45 s = 24 小节：开场 2 + 5 只 solo 各 4 小节 + 收尾 2
set -euo pipefail
cd "$(dirname "$0")"
OUT=out; mkdir -p $OUT
W=1080; H=1920; FPS=24
GRP=clips/group3d-b-dance.mp4
seg () { ffmpeg -v error -y -ss "$2" -t "$3" -i "$1" \
  -vf "scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},fps=${FPS},setsar=1" -an \
  -c:v libx264 -crf 18 -preset fast "$4"; }
seg "$GRP" 0 3.75 $OUT/g1.mp4
seg clips/solo-panda.mp4  0 7.5 $OUT/p1.mp4
seg clips/solo-tiger.mp4  0 7.5 $OUT/p2.mp4
seg clips/solo-orange.mp4 0 7.5 $OUT/p3.mp4
seg clips/solo-tabby.mp4  0 7.5 $OUT/p4.mp4
seg clips/solo-teddy.mp4  0 7.5 $OUT/p5.mp4
seg "$GRP" 1.9 3.75 $OUT/g2.mp4
printf "file '%s'\n" "$PWD/$OUT/g1.mp4" "$PWD/$OUT/p1.mp4" "$PWD/$OUT/p2.mp4" "$PWD/$OUT/p3.mp4" \
  "$PWD/$OUT/p4.mp4" "$PWD/$OUT/p5.mp4" "$PWD/$OUT/g2.mp4" > $OUT/list45.txt
ffmpeg -v error -y -f concat -safe 0 -i $OUT/list45.txt -c copy $OUT/video45.mp4
# 音频：热歌变速到 128 BPM，取 45 s，压到 −1.5 dB
ffmpeg -v error -y -i audio/src-papapa-云南打跳.wav -af "atempo=0.9816" -t 45 -ar 48000 -ac 2 $OUT/a45.wav
PEAK=$(ffmpeg -hide_banner -i $OUT/a45.wav -af volumedetect -f null - 2>&1 | awk -F: '/max_volume/{print $2}' | tr -d ' dB')
GAIN=$(python3 -c "print(round(-1.5-(${PEAK}),2))")
ffmpeg -v error -y -i $OUT/a45.wav -af "volume=${GAIN}dB" -ar 48000 -ac 2 $OUT/a45n.wav
ffmpeg -v error -y -i $OUT/video45.mp4 -i $OUT/a45n.wav \
  -vf "ass=subs45.ass" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 192k -shortest -movflags +faststart $OUT/final45.mp4
ffprobe -v error -show_entries format=duration,size -show_entries stream=width,height -of default=nw=1 $OUT/final45.mp4
echo "peak: $(ffmpeg -hide_banner -i $OUT/final45.mp4 -af volumedetect -f null - 2>&1 | awk -F: '/max_volume/{print $2}')"
