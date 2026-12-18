#!/usr/bin/env python3
"""池「G5 可用」数（2026-12-18 CFO D-20261218-04①：22:30 建队报告固定数）。

定义：content/output/**/qc.json 里 human_checked.by 含「审查部」（G5 已签），
      且**未排入任何 content/queue/*.json**（排除 YouTube pilot 线 yt-*）→ 可上五档的片数。
输出：G5_AVAILABLE n（+ 列表）；n<3 → 打印 WARN（建队报告要点名 + 当日补池计划）
用法：python3 scripts/g5_available.py [--json]
"""
import glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def compute():
    queued = set()
    for d in glob.glob(os.path.join(ROOT, "content", "queue", "2026-*.json")):
        try:
            q = json.load(open(d, encoding="utf-8"))
            for i in q.get("items", []):
                queued.add(i.get("slug"))
        except Exception:
            pass
    signed, free = [], []
    for p in glob.glob(os.path.join(ROOT, "content", "output", "*", "qc.json")):
        try:
            d = json.load(open(p, encoding="utf-8"))
            h = d.get("human_checked") or {}
            if "审查部" not in str(h.get("by")):
                continue
            slug = os.path.basename(os.path.dirname(p))
            signed.append(slug)
        except Exception:
            continue
    for s in signed:
        if s in queued:
            continue
        if s.startswith("yt-"):
            continue
        free.append(s)
    return {"g5_available": len(free), "free": sorted(free),
            "signed_total": len(signed), "in_queue": len(signed) - len(set(signed) - queued)}


def main():
    r = compute()
    if "--json" in sys.argv:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    print(f"G5_AVAILABLE {r['g5_available']}（G5 已签 {r['signed_total']}，已排 {r['in_queue']}；free={r['free']}）")
    if r["g5_available"] < 3:
        print("WARN 池 G5 可用 <3 → 建队报告要点名 + 当日补池计划（owner 产品部+开发部）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
