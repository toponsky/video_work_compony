#!/bin/bash
cd /Users/yimingliu/视频翻拍公司/research/rd/kling-action
RH=/Users/yimingliu/.agents/skills/runninghub/scripts/runninghub.py
echo "=== $(date '+%F %T') Kling seg1 start ==="
python3 $RH --account cn --endpoint kling-v2.6-std/motion-control --image char.png --video kref1.mp4 \
  --param characterOrientation=image --param keepOriginalSound=no -o kling-seg1.mp4 2>&1 | tail -4
echo "=== $(date '+%F %T') Kling seg2 start ==="
python3 $RH --account cn --endpoint kling-v2.6-std/motion-control --image char.png --video kref2.mp4 \
  --param characterOrientation=image --param keepOriginalSound=no -o kling-seg2.mp4 2>&1 | tail -4
echo "=== $(date '+%F %T') concat + trim 15s ==="
printf "file '%s'\n" "$PWD/kling-seg1.mp4" "$PWD/kling-seg2.mp4" > concat.txt
ffmpeg -v error -y -f concat -safe 0 -i concat.txt -t 15 -c:v libx264 -crf 20 -preset veryfast -an kling-15s.mp4
ffprobe -v error -show_entries stream=width,height,duration -of csv=p=0 kling-15s.mp4
S=/Users/yimingliu/视频翻拍公司/scripts/motion_check.py
python3 "$S" kling-15s.mp4 2>/dev/null | head -1
ffmpeg -v error -y -i kling-15s.mp4 -vf "fps=2,scale=200:-1,tile=5x2" -frames:v 1 kling-preview.png
echo "=== $(date '+%F %T') balance ==="
python3 $RH --check --account cn 2>&1 | head -2
echo KLING_DONE
