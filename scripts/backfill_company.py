#!/usr/bin/env python3
"""把 content/queue/*.json 里已发布的条目登记到 Pi 中台「公司发布」。
用法：python3 scripts/backfill_company.py [--force] [--dry]
说明：Pi 的 PATCH 只更新已存在记录，未登记的 slug 会 404；登记必须走 POST（upsert）。
"""
import argparse, glob, json, os, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080/api/company"


def req(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method=method)
    with urllib.request.urlopen(r, timeout=15) as resp:
        return json.load(resp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="已存在的也重新写一遍")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    existing = {x["slug"] for x in (req("GET", PI).get("items") or [])}
    print(f"Pi 现有 {len(existing)} 条")

    todo = []
    for path in sorted(glob.glob(os.path.join(ROOT, "content", "queue", "*.json"))):
        q = json.load(open(path, encoding="utf-8"))
        for it in q.get("items", []):
            if it.get("status") != "published":
                continue
            todo.append({
                "slug": it["slug"], "day": q["day"],
                "type": it["slug"].split("-")[1] if it["slug"].count("-") >= 2 else "unknown",
                "title": it["title"], "platforms": [q["platform"]],
                "status": "published", "published_at": it.get("published_at"),
                "video_path": it.get("file"), "note": "backfill from queue",
            })

    n_new = n_skip = 0
    for body in todo:
        if body["slug"] in existing and not a.force:
            n_skip += 1
            continue
        if a.dry:
            print("DRY", json.dumps(body, ensure_ascii=False))
            n_new += 1
            continue
        try:
            req("POST", PI, body)
            n_new += 1
            print("POST ok", body["slug"], body["day"], body["type"])
        except urllib.error.HTTPError as e:
            print("POST fail", body["slug"], e.code, e.read()[:120])
    print(f"登记 {n_new} 条，跳过已存在 {n_skip} 条")


if __name__ == "__main__":
    main()
