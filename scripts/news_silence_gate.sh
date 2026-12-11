#!/usr/bin/env bash
# 新闻线静音闸门：存在 >1.5s 静音即 exit 1，不许出片（company/26-news-sop.md §4.6）
# 用法：bash scripts/news_silence_gate.sh <video.mp4> [阈值秒，默认1.5]
set -euo pipefail
V="${1:?用法: news_silence_gate.sh <video.mp4> [1.5]}"
D="${2:-1.5}"
OUT=$(ffmpeg -hide_banner -i "$V" -af "silencedetect=noise=-50dB:d=${D}" -f null - 2>&1 | grep -E "silence_(start|duration)" || true)
if [ -n "$OUT" ]; then
  echo "FAIL: 检测到 >${D}s 静音"
  echo "$OUT"
  exit 1
fi
echo "PASS: 无 >${D}s 静音"
