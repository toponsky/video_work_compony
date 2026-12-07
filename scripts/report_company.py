#!/usr/bin/env python3
"""把公司视频的发布状态与数据推送到 Pi 中台的「公司发布」板块。
用法：
  python3 scripts/report_company.py add --slug day1-comedy-001 --day 2026-11-23 --type comedy --title "..." [--status ready] [--path ...]
  python3 scripts/report_company.py update --slug day1-comedy-001 --status published --platforms douyin,xhs --views 1200 --likes 80 --shares 9
"""
import argparse, json, urllib.request, datetime, sys

API = "http://192.168.178.132:8080/api/company"

def post(body):
    req = urllib.request.Request(API, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)

def patch(slug, body):
    req = urllib.request.Request(f"{API}/{slug}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="PATCH")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["add", "update"])
    ap.add_argument("--slug", required=True)
    ap.add_argument("--day", default=datetime.date.today().isoformat())
    ap.add_argument("--type", default=None)
    ap.add_argument("--title", default=None)
    ap.add_argument("--status", default=None)
    ap.add_argument("--path", default=None, dest="video_path")
    ap.add_argument("--platforms", default=None)
    ap.add_argument("--views", type=int, default=None)
    ap.add_argument("--likes", type=int, default=None)
    ap.add_argument("--shares", type=int, default=None)
    ap.add_argument("--comments", type=int, default=None)
    ap.add_argument("--note", default=None)
    a = ap.parse_args()
    if a.cmd == "add":
        body = {"slug": a.slug, "day": a.day, "type": a.type or "comedy",
                "title": a.title or a.slug, "status": a.status or "draft",
                "video_path": a.video_path, "note": a.note}
        print(json.dumps(post(body), ensure_ascii=False)[:200])
    else:
        body = {}
        for k in ("status", "views", "likes", "shares", "comments", "note", "video_path"):
            v = getattr(a, k, None)
            if v is not None: body[k] = v
        if a.platforms: body["platforms"] = a.platforms.split(",")
        print(json.dumps(patch(a.slug, body), ensure_ascii=False)[:200])

if __name__ == "__main__":
    main()
