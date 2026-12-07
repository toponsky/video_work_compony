#!/bin/bash
# B 版：当红热歌《Pa Pa Pa 云南打跳》x Like I Love You —— 变速对齐 128 BPM 后卡点
set -euo pipefail
cd "$(dirname "$0")"
OUT=out; mkdir -p $OUT
SRC=audio/src-papapa-云南打跳.wav
BPM_SRC=130.4; BPM_DST=128
TEMPO=$(python3 -c "print(round($BPM_DST/$BPM_SRC,5))")

# 1) 变速到 128 BPM（保音高），取前 15 s
ffmpeg -v error -y -i "$SRC" -af "atempo=${TEMPO}" -t 15 -ar 48000 -ac 2 $OUT/trend.wav
# 2) 峰值压到 -1.5 dB
PEAK=$(ffmpeg -hide_banner -i $OUT/trend.wav -af volumedetect -f null - 2>&1 | awk -F: '/max_volume/{print $2}' | tr -d ' dB')
GAIN=$(python3 -c "print(round(-1.5-(${PEAK}),2))")
ffmpeg -v error -y -i $OUT/trend.wav -af "volume=${GAIN}dB" -ar 48000 -ac 2 $OUT/trend-norm.wav
# 3) 合视频 + 字幕
ffmpeg -v error -y -i $OUT/video.mp4 -i $OUT/trend-norm.wav \
  -vf "ass=subs.ass" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 192k -shortest -movflags +faststart $OUT/final-trend.mp4
ffprobe -v error -show_entries format=duration,size -show_entries stream=width,height -of default=nw=1 $OUT/final-trend.mp4
echo "peak: $(ffmpeg -hide_banner -i $OUT/final-trend.mp4 -af volumedetect -f null - 2>&1 | awk -F: '/max_volume/{print $2}')"
