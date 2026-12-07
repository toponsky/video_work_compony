#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
SEED=700
for k in panda tiger orange tabby teddy; do
  case $k in panda) img=stills/panda3d_3.png;; tiger) img=stills/solo-tiger_2.png;; orange) img=stills/solo-orange_2.png;; tabby) img=stills/solo-tabby_2.png;; teddy) img=stills/teddy3d_2.png;; esac
  echo "=== $k ($img)"
  python3 ../../scripts/h3_audio_drive.py --image $img --audio vo/trend78.wav --exact \
    --prompt prompts/solo-$k-dance.txt --out clips/solo-$k.mp4 --w 704 --h 1280 --seed $((SEED+=111)) 2>&1 | tail -2
done
