#!/usr/bin/env python3
"""12-08 搞笑《假装在练瑜伽》：7 镜 H3 出片（--audio none，纯画面）。
跳过已存在且 >10KB 的片段，便于断点续出。用法：python3 scripts/render_yoga.py [镜号 ...]
"""
import os, subprocess, sys

ROOT = "/Users/yimingliu/视频翻拍公司"
SLUG = "20261208-c04-yoga"
D = os.path.join(ROOT, "content/output", SLUG)
STILLS = os.path.join(D, "stills")
CLIPS = os.path.join(D, "clips")

SHOTS = [
    {"i": 1, "anchor": "s01-v2.png", "seconds": 7, "seed": 20261208},
    {"i": 2, "anchor": "s01-v2.png", "seconds": 6, "seed": 20261209},
    {"i": 3, "anchor": "s01-v2.png", "seconds": 6, "seed": 20261210},
    {"i": 4, "anchor": "s02.png", "seconds": 6, "seed": 20261211},
    {"i": 5, "anchor": "s03.png", "seconds": 5, "seed": 20261212},
    {"i": 6, "anchor": "s03.png", "seconds": 7, "seed": 20261213},
    {"i": 7, "anchor": "s01-v2.png", "seconds": 6, "seed": 20261214},
]

want = [int(x) for x in sys.argv[1:]] or [s["i"] for s in SHOTS]

for s in SHOTS:
    if s["i"] not in want:
        continue
    out = os.path.join(CLIPS, "c%02d.mp4" % s["i"])
    if os.path.exists(out) and os.path.getsize(out) > 10_000:
        print("SKIP c%02d exists %d B" % (s["i"], os.path.getsize(out)), flush=True)
        continue
    cmd = [sys.executable, os.path.join(ROOT, "scripts/h3_director.py"),
           "--image", os.path.join(STILLS, s["anchor"]),
           "--prompt", out + ".prompt.txt",
           "--audio", "none", "--seconds", str(s["seconds"]),
           "--out", out, "--w", "704", "--h", "1280", "--seed", str(s["seed"])]
    print("== c%02d start (anchor=%s %ss)" % (s["i"], s["anchor"], s["seconds"]), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    print("== c%02d rc=%d size=%s" % (s["i"], r.returncode,
          os.path.getsize(out) if os.path.exists(out) else None), flush=True)
    print((r.stdout or "")[-400:], (r.stderr or "")[-400:], flush=True)

print("RENDER DONE", flush=True)
