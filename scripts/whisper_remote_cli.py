#!/usr/bin/env python3
"""whisper CLI 形状的远程代理：把 whisper 调用转发到 5090 主机（CPU ASR）。
兼容参数：<audio> --model --language --initial_prompt --output_format txt --output_dir DIR
（small/base 一律映射到 medium —— 5090 只常驻 medium；medium 比 small 更准）
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asr_remote import transcribe

ap = argparse.ArgumentParser(add_help=False)
ap.add_argument("audio")
ap.add_argument("--model", default="medium")
ap.add_argument("--language", default="zh")
ap.add_argument("--initial_prompt", default="")
ap.add_argument("--output_format", default="txt")
ap.add_argument("--output_dir", default=".")
a, _unknown = ap.parse_known_args()

model = "medium" if a.model in ("small", "base", "tiny") else a.model
r = transcribe(a.audio, model=model)
os.makedirs(a.output_dir, exist_ok=True)
stem = os.path.splitext(os.path.basename(a.audio))[0]
with open(os.path.join(a.output_dir, stem + ".txt"), "w", encoding="utf-8") as f:
    f.write(r.get("text", "").strip())
print(f"[remoteASR] {os.path.basename(a.audio)} model={model} audio={r.get('audio_s')}s asr={r.get('asr_s')}s segs={len(r.get('segments', []))}", file=sys.stderr)
