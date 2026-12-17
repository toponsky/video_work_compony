#!/usr/bin/env bash
# 用法：bash finalize_pilot.sh <slug> [shorts_start shorts_end]
# 前提：DH clips + clips_hd 齐、卡 clip 齐、spec 的 shots/VO 已改；本脚本：回填 spec → subs v2 → audio_clean → 装配 → vo_qc → gap → E4 → ASR(whisperq) → 拼图 → Shorts
set -euo pipefail
cd /Users/yimingliu/视频翻拍公司
S="$1"; V="content/output/$S"; R="research/rd/youtube-pilot-2026-12-17"; S0="${2:-}"; S1="${3:-}"
echo "== 1) refit spec（按实际 clip 时长）"; python3 $R/refit_spec.py $S
echo "== 2) subs v2 + audio_clean + 装配"
if grep -q 'subs_wrap' "$V/build/make_subs.py" 2>/dev/null; then
  echo "  [subs] subs_wrap canonical（make_subs.py）+ hook 补行"
  python3 $V/build/make_subs.py
  python3 $R/add_hook_subs.py $S
else
  HOOK=""
  [ -f "$V/vo/hook1.wav" ] && [ -f "$V/vo/hook2.wav" ] && HOOK="--hook1 $V/vo/hook1.wav --hook2 $V/vo/hook2.wav"
  python3 $R/make_subs_v2.py content/$S.json $V/build/pilot.ass $HOOK
fi
python3 $R/build_audio_clean.py $S
python3 - "$S" <<'PY'
import json, os, sys
S=sys.argv[1]; O=f'content/output/{S}'
s=json.load(open(f'content/{S}.json',encoding='utf-8'))
with open(f'{O}/build/concat.txt','w') as f:
    for sh in s['shots']:
        n=sh['n']; p=os.path.abspath(f"{O}/clips_hd/{n}.mp4") if sh['kind']=='dh' else os.path.abspath(f"{O}/clips/{n}.mp4")
        f.write(f"file '{p}'\n")
PY
ffmpeg -y -hide_banner -loglevel error -f concat -safe 0 -i $V/build/concat.txt -an -c:v copy $V/build/raw_video.mp4
ffmpeg -y -hide_banner -loglevel error -i $V/build/audio_clean.wav -stream_loop -1 -i $V/build/bed.wav -filter_complex "[0:a][1:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16.0:TP=-1.8:LRA=11[a]" -map "[a]" -c:a aac -b:a 192k -ar 48000 -ac 2 $V/build/audio_mix_v2.m4a
ffmpeg -y -hide_banner -loglevel error -i $V/build/raw_video.mp4 -i $V/build/audio_mix_v2.m4a -filter_complex "[0:v]ass=$V/build/pilot.ass,drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='AI 生成':fontcolor=white@0.85:fontsize=30:box=1:boxcolor=black@0.38:boxborderw=8:x=40:y=h-th-40[v]" -map "[v]" -map 1:a -c:v libx264 -preset veryfast -crf 20 -threads 4 -pix_fmt yuv420p -c:a copy -movflags +faststart $V/final.mp4
echo "== 3) QC"; python3 scripts/vo_qc.py --video $V/final.mp4 2>&1 | head -3
python3 scripts/audio_gap_check.py $V/final.mp4 2>&1 | tail -1
echo -n "E4 hit: "; ffmpeg -v info -i $V/final.mp4 -vf "select=gt(scene\,0.35)" -f null - 2>&1 | grep -c showinfo || true
echo "== 4) ASR (whisperq→5090)"; mkdir -p $V/asr; python3 scripts/whisperq.py $V/final.mp4 --model medium --language zh --output_format txt --output_dir $V/asr 2>&1 | tail -1
echo "== 5) 拼图"; ffmpeg -v error -y -i $V/final.mp4 -vf "fps=1/7,scale=270:-1,tile=4x7:padding=4:margin=4:color=white" -frames:v 1 $V/final-frames-v2.png
echo "== 6) Shorts"; if [ -n "$S0" ]; then bash $R/shorts_cut.sh $S "$S0" "$S1" 1; fi
ls -lh $V/final.mp4; shasum -a 256 $V/final.mp4 | cut -c1-12
echo FINALIZE_DONE
