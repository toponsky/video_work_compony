#!/usr/bin/env python3
"""把三条成片打成盲评包：A/B/C，映射写到 mapping.txt（先看片，后开文件）。

用法：python3 lab/2026-11-30-model-compare/package.py lab-claude lab-deepseek lab-gemini
"""
import json, os, random, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAB = os.path.join(ROOT, "lab/2026-11-30-model-compare")
OUT = os.path.join(LAB, "blind")
os.makedirs(OUT, exist_ok=True)

models = sys.argv[1:]
if len(models) != 3:
    sys.exit("需要正好 3 个 slug")
random.seed(int(time.time()))
labels = ["A", "B", "C"]
random.shuffle(models)
mp = {}
for label, slug in zip(labels, models):
    src = os.path.join(ROOT, "content/output", slug, "final.mp4")
    if not os.path.exists(src):
        sys.exit(f"缺文件：{src}")
    dst = os.path.join(OUT, f"{label}.mp4")
    shutil.copy(src, dst)
    mp[label] = slug
    # 12 格总览图，方便快速看画面
    subprocess.run(["python3", "scripts/timeline_sheet.py"] if False else
                   ["bash", "-c", f'ffmpeg -v error -y -i "{dst}" -vf "fps=1,scale=240:-1,tile=4x4" -frames:v 1 "{OUT}/{label}-sheet.png"'],
                   cwd=ROOT)
    print(f"{label} <- {slug}")
open(os.path.join(OUT, "mapping.txt"), "w").write("\n".join(f"{k} = {v}" for k, v in mp.items()) + "\n")
json.dump(mp, open(os.path.join(OUT, "mapping.json"), "w"), indent=1)
print("写好了", OUT)
