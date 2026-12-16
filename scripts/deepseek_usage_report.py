#!/usr/bin/env python3
"""DeepSeek 用量归因报告（2026-12-16 起 pro.py 每次调用落 state/deepseek-usage.jsonl）。

用法：python3 scripts/deepseek_usage_report.py [--days 7]
输出：按日 total_tokens / 按标签（line）份额 / 按输出路径份额；并提示"日志开始日期"（之前的历史无法归因）。
注意：**只归因 tokens**；现金花费仍以「钱包余额差」为准（/api/cost 的 deepseek 行）。
"""
import argparse
import collections
import datetime
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "state", "deepseek-usage.jsonl")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    if not os.path.exists(LOG):
        print(f"NO_USAGE_LOG {LOG}（pro.py 2026-12-16 起才落账；历史无法归因）")
        return
    rows = []
    for line in open(LOG, encoding="utf-8", errors="ignore"):
        try:
            rows.append(json.loads(line))
        except Exception:
            pass
    if not rows:
        print("EMPTY_LOG")
        return
    first = min(r.get("at", "") for r in rows)[:10]
    cutoff = (datetime.date.today() - datetime.timedelta(days=a.days)).isoformat()
    by_day = collections.defaultdict(int)
    by_tag = collections.defaultdict(int)
    by_out = collections.defaultdict(int)
    by_model = collections.defaultdict(int)
    for r in rows:
        d = (r.get("at") or "")[:10]
        if d < cutoff:
            continue
        t = int(r.get("total_tokens") or 0)
        by_day[d] += t
        by_tag[r.get("tag") or "(none)"] += t
        by_out[os.path.basename(r.get("out") or "") or "(stdout)"] += t
        by_model[r.get("model") or "?"] += t
    tot = sum(by_day.values()) or 1
    print(f"DeepSeek 用量归因 · 最近 {a.days} 天｜日志起 {first}（之前的历史无法按调用归因）")
    print("按日：", "，".join(f"{d[:5]} {v/1000:.1f}k" for d, v in sorted(by_day.items())))
    print("按线(tag) 份额：")
    for k, v in sorted(by_tag.items(), key=lambda x: -x[1])[:10]:
        print(f"  {k}: {v/1000:.1f}k ({100*v/tot:.0f}%)")
    print("按输出(out) 前 8：")
    for k, v in sorted(by_out.items(), key=lambda x: -x[1])[:8]:
        print(f"  {k}: {v/1000:.1f}k ({100*v/tot:.0f}%)")
    print("按模型：", "，".join(f"{k} {v/1000:.1f}k" for k, v in by_model.items()))
    print("说明：这是 tokens 归因；现金花费请以 /api/cost 的 deepseek 余额差为准（两者不可直接换算）")


if __name__ == "__main__":
    main()
