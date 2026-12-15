#!/usr/bin/env python3
"""音频空洞检查（2026-12-15 ep1 事故）：解码音频时长 vs 容器时长。

背景：`ffmpeg -f concat -c copy` 拼**异构 AAC**（DH clips 与卡片 clips 音频参数不同）会在段边界丢音频。
ep1 实测：容器 513.05s、解码音频 415.55s、16 处空洞共 100.68s → 全部 18 段 DH 口播无声。
`ffprobe` 的 stream duration 是容器元数据（会报 513.05），**只有解码才知道** → 必须解码测。

用法：python3 scripts/audio_gap_check.py <video> [--tol 0.5] [--json out.json]
退出码：0 = 无空洞；2 = 有空洞。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import wave


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--tol", type=float, default=0.5, help="允许差（秒）")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "csv=p=0", a.video], capture_output=True, text=True)
    cont = float(probe.stdout.strip() or 0)
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "1",
                    "-ar", "16000", tmp], capture_output=True, text=True)
    try:
        w = wave.open(tmp)
        dec = w.getnframes() / float(w.getframerate() or 1)
        w.close()
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    gap = cont - dec
    res = {"video": a.video, "container_s": round(cont, 2), "decoded_audio_s": round(dec, 2),
           "gap_s": round(gap, 2), "tol_s": a.tol, "ok": gap <= a.tol}
    if a.json:
        json.dump(res, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"AUDIO_GAP {'OK' if res['ok'] else 'FAIL'} container={res['container_s']}s "
          f"decoded={res['decoded_audio_s']}s gap={res['gap_s']}s")
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
