#!/usr/bin/env bash
# 用法：bash research/rd/youtube-pilot-2026-12-17/post_pilot.sh <slug>
# 出片后：超分 → 装配 → vo_qc(①②) → ct2 ASR → 漂移 → Shorts
set -euo pipefail
cd /Users/yimingliu/视频翻拍公司
S="$1"; V="content/output/$S"
echo "== 1) upscale DH"; bash $V/build/upscale.sh | tail -2
echo "== 2) assemble"; bash $V/build/assemble.sh | tail -2
echo "== 3) vo_qc (①②)"; python3 scripts/vo_qc.py --video $V/final.mp4 --json | tee $V/voq.json | python3 -c "import sys,json;d=json.load(sys.stdin);print({k:d[k] for k in ('duration','lufs','true_peak','silence_max','silence_pct','fails')})"
echo "== 4) ASR (ct2 medium, serial)"; mkdir -p $V/asr
nice -n 10 ~/.local/bin/whisper-ctranslate2 $V/final.mp4 --model medium --language zh --threads 4 --initial_prompt "以下是普通话简体中文字幕。" --output_format txt --output_dir $V/asr 2>&1 | tail -1
echo "== 5) files"; ls -lh $V/final.mp4 $V/voq.json
