#!/bin/bash
# 《动物界蹦迪》v0 测试片：15 s = 8 小节（128 BPM，1 小节 1.875 s），4 段整小节卡点
set -euo pipefail
cd "$(dirname "$0")"

OUT=out; mkdir -p $OUT
G=clips/group3d-dance.mp4
P=clips/panda3d-dance.mp4
MUS=audio/edm-test.wav
W=1080; H=1920; FPS=24
BAR=3.75            # 2 小节 = 8 拍 @128 BPM

seg () { # in start dur out
  ffmpeg -v error -y -ss "$2" -t "$3" -i "$1" \
    -vf "scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},fps=${FPS},setsar=1" -an \
    -c:v libx264 -crf 18 -preset fast "$4"
}

seg "$G" 0    "$BAR" $OUT/s1.mp4
seg "$P" 0    "$BAR" $OUT/s2.mp4
seg "$G" 1.90 "$BAR" $OUT/s3.mp4
seg "$P" 1.90 "$BAR" $OUT/s4.mp4

printf "file '%s'\n" "$PWD/$OUT/s1.mp4" "$PWD/$OUT/s2.mp4" "$PWD/$OUT/s3.mp4" "$PWD/$OUT/s4.mp4" > $OUT/list.txt
ffmpeg -v error -y -f concat -safe 0 -i $OUT/list.txt -c copy $OUT/video.mp4

# 音频 15 s = 原曲 0–11.25 s + 原曲 3.75–7.5 s（接缝都在小节线上）
ffmpeg -v error -y -i "$MUS" -t 11.25 -ar 48000 -ac 2 $OUT/a1.wav
ffmpeg -v error -y -ss 3.75 -t 3.75 -i "$MUS" -ar 48000 -ac 2 $OUT/a2.wav
printf "file '%s'\n" "$PWD/$OUT/a1.wav" "$PWD/$OUT/a2.wav" > $OUT/audiolist.txt
ffmpeg -v error -y -f concat -safe 0 -i $OUT/audiolist.txt -c copy $OUT/mixraw.wav

PEAK=$(ffmpeg -hide_banner -i $OUT/mixraw.wav -af volumedetect -f null - 2>&1 | awk -F: '/max_volume/{print $2}' | tr -d ' dB')
GAIN=$(python3 -c "print(round(-1.5-(${PEAK}),2))")
ffmpeg -v error -y -i $OUT/mixraw.wav -af "volume=${GAIN}dB" -ar 48000 -ac 2 $OUT/mix.wav

ffmpeg -v error -y -i $OUT/video.mp4 -i $OUT/mix.wav \
  -vf "ass=subs.ass" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 192k -shortest -movflags +faststart \
  $OUT/final.mp4
ffprobe -v error -show_entries format=duration,size -show_entries stream=width,height -of default=nw=1 $OUT/final.mp4
echo "peak: $(ffmpeg -hide_banner -i $OUT/final.mp4 -af volumedetect -f null - 2>&1 | awk -F: '/max_volume/{print $2}')"
