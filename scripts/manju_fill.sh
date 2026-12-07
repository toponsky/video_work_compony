#!/bin/bash
# 漫剧静帧补齐：反复跑 manju_batch（不 --force），直到 A/B/C 各有 18 张或 6 轮用完
cd "$(dirname "$0")/.." || exit 1
SPEC=content/day18/m-ep01-final.json
for round in $(seq 1 6); do
  for st in A B C; do
    n=$(ls content/output/manju-ep01/$st/s*.png 2>/dev/null | wc -l | tr -d ' ')
    if [ "$n" -lt 18 ]; then
      echo "[$(date +%H:%M:%S)] round$round $st $n/18 → 补"
      python3 scripts/manju_batch.py "$SPEC" --style "$st" 2>&1 | tail -3
    fi
  done
  sleep 30
done
echo "[$(date +%H:%M:%S)] fill done"
