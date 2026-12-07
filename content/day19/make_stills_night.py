#!/usr/bin/env python3
"""夜间批次：补出剩余静帧（跳过已存在）。denoise 取 spec，母亲镜空镜时换 seed 重试。"""
import json, os, subprocess, sys, time

ROOT = "/Users/yimingliu/视频翻拍公司"
JOBS = [
    ("content/day19/n-b19-drama.json", 2, 79191202, 0.87),
    ("content/day19/n-b19-drama.json", 3, 79190303, 0.85),
    ("content/day19/n-w19-work.json", 2, 79290202, 0.85),
    ("content/day19/n-w19-work.json", 3, 79290303, 0.85),
]

for spec_path, idx, seed, denoise in JOBS:
    spec = json.load(open(os.path.join(ROOT, spec_path), encoding="utf-8"))
    slug = spec["slug"]
    c = spec["shots"][idx - 1]["compose"]
    out = os.path.join(ROOT, "content/output", slug, "stills", f"s{idx:02d}.png")
    if os.path.exists(out):
        print("SKIP exists", out, flush=True)
        continue
    cmd = [sys.executable, os.path.join(ROOT, "scripts/qwen_compose.py"),
           "--scene", os.path.join(ROOT, c["scene"]),
           "--char", os.path.join(ROOT, c["char"]),
           "--prompt", c["prompt"], "--neg", c["neg"],
           "--seed", str(seed), "--denoise", str(denoise),
           "--out", out]
    print(f"== {slug} s{idx:02d} denoise={denoise} start", flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(f"== {slug} s{idx:02d} rc={r.returncode} exists={os.path.exists(out)}", flush=True)
    print((r.stdout or "")[-200:], (r.stderr or "")[-200:], flush=True)
