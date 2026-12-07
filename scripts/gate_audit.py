#!/usr/bin/env python3
"""闸门审计：把系统里所有"硬闸"列出来，和最新决策对一遍，提请注意。
硬闸来源：state/*.flag、脚本里的封禁词表、生产任务提示词里的禁止项。
"""
import os, re, subprocess, sys

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FLAGS=[]
for f in os.listdir(os.path.join(ROOT,"state")):
    if f.endswith(".flag"):
        FLAGS.append(("flag", f"state/{f}", open(os.path.join(ROOT,"state",f),encoding="utf-8").read().strip()[:120]))

BLOCK_WORDS=[]
cs=os.path.join(ROOT,"scripts","check_spec.py")
if os.path.exists(cs):
    s=open(cs,encoding="utf-8").read()
    for m in re.finditer(r'\("([^"]+)"(?:,\s*"[^"]+")+\)', s):
        BLOCK_WORDS.append(m.group(0)[:80])

def main():
    print("=== 硬闸清单 ===")
    if FLAGS:
        for _,p,note in FLAGS: print(f"  [FLAG] {p}  → {note}")
    else:
        print("  [FLAG] 无（state/*.flag 为空）")
    if BLOCK_WORDS:
        print("  [脚本词表] check_spec.py:")
        for w in sorted(set(BLOCK_WORDS)): print("    ", w)
    # 和最近决策对照
    dec=os.path.join(ROOT,"state","decisions.md")
    if os.path.exists(dec):
        txt=open(dec,encoding="utf-8").read()
        recent=[l for l in txt.splitlines() if l.startswith("## D-")][-12:]
        print("\n=== 最近 12 条决策 ===")
        for l in recent: print("  ", l[3:])
    print("\n请人工确认：每条决策如果和上面的闸冲突，必须同步拆闸（删 flag / 改词表 / 改任务提示词）。")

if __name__=="__main__": main()
