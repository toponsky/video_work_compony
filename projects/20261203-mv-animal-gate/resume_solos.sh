#!/bin/bash
# ComfyUI 重启后自动续跑：等它起来 → 只渲染还缺的 solo 段（已有且 >500KB 的跳过）
set -uo pipefail
cd "$(dirname "$0")"
HOST=http://192.168.178.104:8188

echo "[wait] ComfyUI..."
for i in $(seq 1 180); do
  if curl -s -m 3 -o /dev/null "$HOST/queue"; then echo "[up] after ${i}0s"; break; fi
  sleep 10
done
if ! curl -s -m 3 -o /dev/null "$HOST/queue"; then echo "[fail] ComfyUI 30 分钟内没起来"; exit 9; fi
sleep 20   # 给模型加载留时间

SEED=700
for k in panda tiger orange tabby teddy; do
  case $k in panda) img=stills/panda3d_3.png;; tiger) img=stills/solo-tiger_2.png;; orange) img=stills/solo-orange_2.png;; tabby) img=stills/solo-tabby_2.png;; teddy) img=stills/teddy3d_2.png;; esac
  out=clips/solo-$k.mp4
  if [ -s "$out" ] && [ $(stat -f%z "$out") -gt 500000 ]; then echo "[skip] $k"; SEED=$((SEED+111)); continue; fi
  for try in 1 2 3; do
    echo "[render] $k try$try"
    if python3 ../../scripts/h3_audio_drive.py --image $img --audio vo/trend78.wav --exact \
        --prompt prompts/solo-$k-dance.txt --out $out --w 704 --h 1280 --seed $((SEED+=111)) 2>&1 | tail -2; then
      [ -s "$out" ] && [ $(stat -f%z "$out") -gt 500000 ] && { echo "[ok] $k"; break; }
    fi
    sleep 20
  done
done
ls -la clips/solo-*.mp4
