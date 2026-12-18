#!/usr/bin/env bash
set -euo pipefail
cd /Users/yimingliu/视频翻拍公司
V=content/output/yt-pilot-03-snow
IMG=assets/characters/anchor-news-f.png
P=$V/prompts/lock.txt
for n in dh09 dh17; do
  python3 scripts/h3_audio_drive.py --image $IMG --audio $V/drv/$n.wav --prompt $P --out $V/clips/$n.mp4 --w 704 --h 1280 --seed 20261216 --exact
  echo "P3FIX_$n done $(date +%H:%M:%S)"
done
for n in dh04 dh07 dh08 dh11 dh13 dh14 dh18; do
  python3 scripts/upscale_video.py --in $V/clips/$n.mp4 --out $V/clips_hd/$n.mp4 --w 1080 --h 1920
  echo "UP_$n done $(date +%H:%M:%S)"
done
echo P3_FINAL_GPU_DONE
