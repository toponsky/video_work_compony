#!/usr/bin/env python3
"""把当天队列里 blocked 的条目恢复成 pending。用法：python3 scripts/resume_queue.py [--day YYYY-MM-DD]"""
import argparse, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--day", default=None)
a = ap.parse_args()
day = a.day or os.popen("date +%Y-%m-%d").read().strip()
p = os.path.join(ROOT, "content/queue", f"{day}.json")
d = json.load(open(p))
n = 0
for i in d["items"]:
    if i.get("status") == "blocked":
        i["status"] = "pending"; i.pop("block_reason", None); n += 1
json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)
print(f"resumed {n} items in {p}")
