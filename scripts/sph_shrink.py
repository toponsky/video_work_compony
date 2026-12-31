#!/usr/bin/env python3
"""视频号 API 单分片上传上限 5MB：>5MB 的成片压到 <4.6MB（多档降级，保证 API 可发）。

2026-12-31 事故（猫 72s 补发失败）：
- API 路径 `publish_sph_api.py` 走单分片（BlockSum=1），文件 >5MB → `PART_FAIL 404 -5202037`；
- 旧压缩（720p crf26）把 72s 猫压到 11.35MB，仍 >5MB → API 必失败；
- 回退浏览器（sph_publish.js）对 72s 长片转码/封面耗时超等待 → 发表未生效 `NOT_SUBMITTED`（被 detect_reason 误标 TITLE）。
修法：按阶梯逐档压缩，取第一个 ≤4.6MB 的产物；都不达标取最小者（并在日志留档）。
"""

import os
import subprocess

MAX_MB = 4.6
LADDER = [
    ("scale=720:1280", "26", "128k"),
    ("scale=540:960", "28", "96k"),
    ("scale=480:854", "30", "96k"),
    ("scale=480:854", "34", "64k"),
]


def shrink(src, dst, logf=None):
    """把 src 压成 ≤MAX_MB 的 mp4 写到 dst；返回 (path, size_bytes)；失败返回 (None, 0)。"""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    limit = int(MAX_MB * 1024 * 1024)
    best = (None, 0)
    for vf, crf, ab in LADDER:
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", src, "-vf", vf, "-c:v", "libx264", "-crf", crf,
                 "-preset", "veryfast", "-c:a", "aac", "-b:a", ab, dst, "-loglevel", "error"],
                capture_output=True, text=True, timeout=900, check=True)
        except Exception as e:
            if logf:
                logf(f"SPH_SHRINK_FAIL {vf} crf={crf}: {str(e)[:100]}")
            continue
        if os.path.exists(dst) and os.path.getsize(dst) > 1024:
            sz = os.path.getsize(dst)
            if logf:
                logf(f"SPH_SHRINK {vf} crf={crf} -> {sz / 1024 / 1024:.2f}MB")
            if sz <= limit:
                return dst, sz
            if best[0] is None or sz < best[1]:
                best = (dst, sz)
    return best
