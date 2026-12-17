#!/usr/bin/env bash
# 用法：bash assemble_v2.sh <slug>   （重建 audio_clean + 视频-only concat + 字幕v2 + BGM + loudnorm）
set -euo pipefail
cd /Users/yimingliu/视频翻拍公司
S="$1"; V="content/output/$S"; R="research/rd/youtube-pilot-2026-12-17"
# 1) 字幕 v2（有 hook 就用 hook）
HOOK=""
if [ -f "$V/vo/hook1.wav" ] && [ -f "$V/vo/hook2.wav" ]; then
  T1=$(python3 -c "import json;print(json.load(open('content/$S.json'))['shots'][0].get('hook_text1',''))" 2>/dev/null || true)
  HOOK="--hook1 $V/vo/hook1.wav --hook2 $V/vo/hook2.wav"
fi
python3 $R/make_subs_v2.py content/$S.json $V/build/pilot.ass $HOOK
# 2) 音轨重建
python3 $R/build_audio_clean.py $S
# 3) 视频-only concat（copy）
python3 - "$S" <<'PY'
import json, os, sys
S=sys.argv[1]; O=f'content/output/{S}'
s=json.load(open(f'content/{S}.json',encoding='utf-8'))
with open(f'{O}/build/concat.txt','w') as f:
    for sh in s['shots']:
        n=sh['n']; p=os.path.abspath(f"{O}/clips_hd/{n}.mp4") if sh.get('kind')=='dh' else os.path.abspath(f"{O}/clips/{n}.mp4")
        f.write(f"file '{p}'\n")
print('concat list',len(s['shots']))
PY
ffmpeg -y -hide_banner -loglevel error -f concat -safe 0 -i $V/build/concat.txt -an -c:v copy $V/build/raw_video.mp4
# 4a) 音轨单独编码 m4a（分开编码避免单命令混流截断；实测解码 182.47s）
ffmpeg -y -hide_banner -loglevel error -i $V/build/audio_clean.wav -i $V/build/bed.wav -filter_complex "[0:a][1:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16.0:TP=-1.5:LRA=11[a]" -map "[a]" -c:a aac -b:a 192k -ar 48000 -ac 2 $V/build/audio_mix_v2.m4a
# 4b) 视频烧字幕/角标（重编码）+ 音频 copy 混流
ffmpeg -y -hide_banner -loglevel error -i $V/build/raw_video.mp4 -i $V/build/audio_mix_v2.m4a -filter_complex "[0:v]ass=$V/build/pilot.ass,drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='AI 生成':fontcolor=white@0.85:fontsize=30:box=1:boxcolor=black@0.38:boxborderw=8:x=40:y=h-th-40[v]" -map "[v]" -map 1:a -c:v libx264 -preset veryfast -crf 20 -threads 4 -pix_fmt yuv420p -c:a copy -movflags +faststart $V/final.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 $V/final.mp4
echo ASSEMBLE_V2_DONE
