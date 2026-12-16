#!/usr/bin/env bash
# 用法：bash shorts_cut.sh <slug> <start> <end> <outname>
set -euo pipefail
cd /Users/yimingliu/视频翻拍公司
S="$1"; V="content/output/$S"; ST="$2"; EN="$3"; OUT="$V/shorts-${4:-1}.mp4"
mkdir -p $V/shorts
ffmpeg -v error -y -ss "$ST" -to "$EN" -i $V/final.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" -c:v libx264 -preset medium -crf 20 -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "SHORT $OUT $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT")s"
