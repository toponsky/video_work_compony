#!/usr/bin/env bash
set -euo pipefail
cd /Users/yimingliu/视频翻拍公司
V=content/output/yt-pilot-01-top5
for n in dh01 dh02 dh03 dh04 dh05 dh06 dh07 dh08 dh09 dh10; do
  python3 scripts/upscale_video.py --in $V/clips/$n.mp4 --out $V/clips_hd/$n.mp4 --w 1080 --h 1920
  echo "UP1_$n done $(date +%H:%M:%S)"
done
echo P1_UP_DONE
