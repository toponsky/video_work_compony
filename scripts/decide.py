#!/usr/bin/env python3
"""决策 ID 单一登记器（D-20261214-17）：加锁取号 + 立即占位，杜绝并发撞号。

背景：2026-12-13 夜与 12-14 各出现两次重号（D-13/14、D-11/12/14），根因是
「多个会话各自 grep 最大号 → 同时得到同一个号 → 各自 append」。

用法：
  python3 scripts/decide.py "标题"                # 取号并写入占位头（正文后续编辑补）
  python3 scripts/decide.py "标题" --body "正文"   # 取号并一次写入头+正文
  python3 scripts/decide.py --peek                # 只看下一个号（不占位）

机制：
  1. flock 独占 state/locks/decisions.lock
  2. 扫 decisions.md 里所有 `## D-YYYYMMDD-N`（含 -Nb 变体，取数字部分）
  3. next = max + 1，**立即 append 头行**（占位），再释放锁
  → 并发会话拿到的号必然不同
"""
import argparse
import datetime
import fcntl
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEC = os.path.join(ROOT, "state", "decisions.md")
LOCK = os.path.join(ROOT, "state", "locks", "decisions.lock")


def next_id(today=None):
    today = today or datetime.date.today().strftime("%Y%m%d")
    pat = re.compile(r"^## D-(\d{8})-(\d+)", re.M)
    mx = 0
    try:
        for m in pat.finditer(open(DEC, encoding="utf-8").read()):
            if m.group(1) == today:
                mx = max(mx, int(m.group(2)))
    except FileNotFoundError:
        pass
    return f"D-{today}-{mx + 1:02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("title", nargs="?")
    ap.add_argument("--body", default="")
    ap.add_argument("--peek", action="store_true")
    a = ap.parse_args()

    if a.peek:
        print(next_id())
        return 0
    if not a.title:
        print("用法：decide.py \"标题\" [--body 正文] ｜ --peek")
        return 2

    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    with open(LOCK, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        did = next_id()
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        with open(DEC, "a", encoding="utf-8") as f:
            f.write(f"\n## {did} · {a.title}（{now}）\n")
            if a.body:
                f.write(a.body.rstrip() + "\n")
        fcntl.flock(lk, fcntl.LOCK_UN)
    print(did)
    return 0


if __name__ == "__main__":
    sys.exit(main())
