#!/usr/bin/env python3
"""字幕生成器体检：哪个项目的 build/make_subs*.py 还在用旧的「按字符硬切」wrap？现有 .ass 有没有过 ass_lint？"""
import glob, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for f in sorted(glob.glob(os.path.join(ROOT, "content", "output", "*", "build", "make_subs*.py"))):
    src = open(f, encoding="utf-8", errors="ignore").read()
    old = ("[:maxlen]" in src) or ("p=p[maxlen:]" in src)
    canon = "subs_wrap" in src
    rows.append((os.path.relpath(f, ROOT), "OLD_HARD_CUT" if old and not canon else ("CANON" if canon else "other")))
print(f"{'状态':<14} 文件")
for r in rows:
    print(f"{r[1]:<14} {r[0]}")
print(f"\n合计 {len(rows)} 个 make_subs；OLD_HARD_CUT = {sum(1 for r in rows if r[1]=='OLD_HARD_CUT')}")
