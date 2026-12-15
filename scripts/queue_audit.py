#!/usr/bin/env python3
"""队列审计：今天几条发了、几条被拒、为什么被拒、几条还没动。
用法：python3 scripts/queue_audit.py [YYYY-MM-DD]
"""
import json, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
day = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
p = os.path.join(ROOT, "content", "queue", f"{day}.json")
if not os.path.exists(p):
    print(f"NO_QUEUE {day}"); sys.exit(0)
d = json.load(open(p, encoding="utf-8"))
items = d.get("items") or []
pub = [i for i in items if i.get("status") in ("published", "published_partial")]
partial = [i for i in items if i.get("status") == "published_partial"]
rej = [i for i in items if i.get("status") == "rejected"]
wait = [i for i in items if i.get("status") in ("pending", "ready")]
missing = [i for i in items if i.get("file") and not os.path.exists(os.path.join(ROOT, i["file"]))]
print(f"{day} 共 {len(items)} 条：已发 {len(pub)} / 被拒 {len(rej)} / 待发 {len(wait)} / 缺文件 {len(missing)}")
for i in rej:
    why = i.get("note") or i.get("reject_reason") or "**未写原因**"
    print(f"  [REJECTED] slot{i.get('slot')} {i.get('slug')} → {why}")
for i in missing:
    print(f"  [MISSING]  slot{i.get('slot')} {i.get('slug')} → {i.get('file')}")
for i in wait:
    print(f"  [WAIT]     slot{i.get('slot')} {i.get('slug')}")
for i in partial:
    print(f"  [PARTIAL]  slot{i.get('slot')} {i.get('slug')} → 已发但缺视频号（published_partial）：{(i.get('note') or '')[:60]}")
if rej and any(not (i.get("note") or i.get("reject_reason")) for i in rej):
    print("WARN 有被拒条目未写原因（违反 production.yaml publish.reject_reason_required）")
