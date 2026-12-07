#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")"
echo "[group] cinematic 3D"
python3 ../../scripts/h3_audio_drive.py --image stills/group3d-c_2.png --audio vo/trend6.wav --exact \
  --prompt prompts/group3d-b-dance.txt --out clips/c-group.mp4 --w 704 --h 1280 --seed 1701 2>&1 | tail -2
SEED=1900
for k in panda tiger orange tabby teddy; do
  echo "[solo] $k"
  python3 ../../scripts/h3_audio_drive.py --image stills/c-${k}_2.png --audio vo/trend78.wav --exact \
    --prompt prompts/solo-$k-dance.txt --out clips/c-$k.mp4 --w 704 --h 1280 --seed $((SEED+=77)) 2>&1 | tail -2
done
ls -la clips/c-*.mp4
