#!/usr/bin/env python3
"""GPU 交接打点（2026-12-11 CFO：R&D 23:10 停、开发部 23:30 接管，05:00–05:30 交回）。

按当前时间判断阶段，往 state/gpu-handover.log 追加一行；同时打印最近 5 行，便于监控与复盘看到。

用法：
  python3 scripts/gpu_handover.py            # 按当前时间自动判断阶段
  python3 scripts/gpu_handover.py --show     # 只看不写
"""
import argparse, datetime, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "state", "gpu-handover.log")
LOCK = os.path.join(ROOT, "state", "gpu.lock")


def phase(now):
    hm = now.hour * 60 + now.minute
    if 23 * 60 + 5 <= hm <= 23 * 60 + 25:
        return ("rnd_release", "R&D 停止渲染，让出 GPU（23:10 窗口）", "R&D")
    if 23 * 60 + 25 < hm <= 23 * 60 + 45:
        return ("dev_takeover", "开发部接管 GPU（23:30 窗口）", "开发部")
    if 4 * 60 + 55 <= hm <= 5 * 60 + 15:
        return ("dev_release", "开发部停止渲染，交回 GPU（05:00 窗口）", "开发部")
    if 5 * 60 + 15 < hm <= 5 * 60 + 40:
        return ("rnd_resume", "R&D 恢复接管 GPU（05:30 窗口）", "R&D")
    return ("offwindow", "不在交接窗口内（只记录）", "-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    now = datetime.datetime.now()
    key, desc, who = phase(now)
    owner = ""
    try:
        lock = json.load(open(LOCK, encoding="utf-8"))
        owner = lock.get("owner") or lock.get("holder") or ""
    except Exception:
        pass
    line = f"{now.isoformat(timespec='seconds')} {key} who={who} gpu.lock={owner or '-'} {desc}"
    if not a.show:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        print("LOGGED", line)
    print("--- 最近交接 ---")
    try:
        for l in open(LOG, encoding="utf-8").read().strip().splitlines()[-5:]:
            print(" ", l)
    except FileNotFoundError:
        print("  （还没有交接记录）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
