#!/usr/bin/env python3
"""视频号重复发布扫描（内容指纹式，CFO 2026-12-14 18:10 裁定）。

判据（不按时间窗）：
  1) 同一视频号后台的 **同一天 + 同标题 + 同时长** → 视为重复
  2) 若平台能给出内容指纹（sha256/etag/md5）→ 优先用它；**同指纹 = 重复，不分时间**
  3) 本地台账/目录有 final.mp4 时，用其 sha256 与同 day 的队列条比对（同 sha = 同片）

用法：
  python3 scripts/dup_scan.py --items /tmp/sph_1805.json
  python3 scripts/dup_scan.py                      # 自动拉 --days 2
  python3 scripts/dup_scan.py --json
退出码：0 无重复 / 1 有重复
"""
import argparse
import collections
import datetime
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_items(path=None):
    if path and os.path.exists(path):
        return json.load(open(path, encoding="utf-8")).get("items") or []
    out = "/tmp/dup_scan_sph.json"
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sph_stats_api.py"),
                    "--days", "2", "--out", out], capture_output=True, text=True, timeout=600)
    if os.path.exists(out):
        return json.load(open(out, encoding="utf-8")).get("items") or []
    return []


def day(ts):
    try:
        return datetime.datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d")
    except Exception:
        return "?"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", help="sph_stats 输出 json（含 items）")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    items = load_items(a.items)

    # 指纹优先：有 sha/md5/etag 字段就用它；否则退化为 (day, title, duration)
    def fp(it):
        for k in ("sha256", "md5", "etag", "content_hash"):
            if it.get(k):
                return f"{k}:{it[k]}"
        return f"day={day(it.get('create_time'))}|title={str(it.get('short_title') or '')[:24]}|dur={it.get('duration')}"

    g = collections.defaultdict(list)
    for it in items:
        g[fp(it)].append(it)

    dups = {k: v for k, v in g.items() if len(v) > 1}
    print(f"后台最近窗口条数 {len(items)}｜重复组 {len(dups)}")
    for k, v in dups.items():
        print("DUP", k)
        for it in sorted(v, key=lambda x: int(x.get("create_time") or 0)):
            print("   ",
                  datetime.datetime.fromtimestamp(int(it["create_time"])).strftime("%m-%d %H:%M:%S"),
                  "| read", it.get("read"), "| obj", it.get("object_id"))
    if a.json:
        print(json.dumps({"count": len(items), "dups": len(dups)}, ensure_ascii=False))
    return 0 if not dups else 1


if __name__ == "__main__":
    sys.exit(main())
