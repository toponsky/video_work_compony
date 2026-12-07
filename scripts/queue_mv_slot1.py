#!/usr/bin/env python3
"""把 MV《错过也成全》插进指定日期的队列 slot 1（09:00 发布）。
原 slot1 顺延到 slot4；slot4 已被占则原 slot1 标 backup。
用法：python3 scripts/queue_mv_slot1.py [--day 2026-12-03] [--dry]
"""
import argparse, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = "mv01-huo-xu"
FILE = "content/output/mv01/final.mp4"
ITEM = {
    "slug": SLUG, "file": FILE,
    "title": "错过也成全",
    "desc": "路灯把影子拉得很长，末班车经过我身旁。有些错过，也是一种成全。 原创AI歌曲，MV 为唯一定稿版。 本视频由 AI 生成。#音乐 #治愈 #原创音乐 #AI生成",
    "status": "pending", "platform": "sph",
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=None)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--slug", default=None, help="默认 mv01-huo-xu")
    ap.add_argument("--file", default=None, help="默认 content/output/mv01/final.mp4")
    ap.add_argument("--title", default=None)
    ap.add_argument("--desc", default=None)
    a = ap.parse_args()
    global SLUG, FILE, ITEM
    if a.slug: SLUG = a.slug
    if a.file: FILE = a.file
    if a.title: ITEM["title"] = a.title
    if a.desc: ITEM["desc"] = a.desc
    ITEM["slug"] = SLUG; ITEM["file"] = FILE
    day = a.day or os.popen("date +%Y-%m-%d").read().strip()
    qpath = os.path.join(ROOT, "content/queue", f"{day}.json")
    fpath = os.path.join(ROOT, FILE)
    if not os.path.isfile(fpath) or os.path.getsize(fpath) < 1_000_000:
        print(f"NO_FILE {FILE}"); sys.exit(7)
    q = {"day": day, "platform": "sph", "items": []}
    if os.path.isfile(qpath):
        q = json.load(open(qpath))
    q.setdefault("items", [])
    # 去重
    q["items"] = [i for i in q["items"] if i.get("slug") != SLUG]
    slot4_taken = any(i.get("slot") == 4 for i in q["items"])
    for i in q["items"]:
        if i.get("slot") == 1:
            if slot4_taken:
                i["status"] = "backup"
                i["slot"] = i.get("slot", 1)
            else:
                i["slot"] = 4
                slot4_taken = True
    q["items"].insert(0, dict(ITEM, slot=1))
    q["note"] = (q.get("note", "") + f" | 09:00 插入 MV《{ITEM['title']}》").strip(" |")
    if a.dry:
        print(json.dumps(q, ensure_ascii=False, indent=1)); return
    shutil.copy(qpath, qpath + ".bak") if os.path.isfile(qpath) else None
    json.dump(q, open(qpath, "w"), ensure_ascii=False, indent=1)
    print(f"OK {qpath}: slot1={SLUG}, items={len(q['items'])}")

if __name__ == "__main__":
    main()
