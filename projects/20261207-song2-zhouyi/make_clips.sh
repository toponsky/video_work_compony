#!/bin/bash
cd /Users/yimingliu/视频翻拍公司
P=projects/20261207-song2-zhouyi
for i in 1 2 3 4 5 6; do
  nohup python3 scripts/h3_audio_drive.py --image $P/stills/s$i.png --audio $P/vo/s$i.wav --exact \
    --prompt $P/v$i.txt --out $P/clips/s$i.mp4 --w 704 --h 1280 --seed 8630000$i --timeout 10800 \
    > logs/1207-mv-s$i.log 2>&1 &
  echo "submitted s$i pid $!"
done
wait
echo "all mv clips done"
