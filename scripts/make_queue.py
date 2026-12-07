#!/usr/bin/env python3
"""从 content/dayN/ 自动生成当天发布队列。
用法：python3 scripts/make_queue.py --dir content/day7 --platform sph --date 2026-11-26
"""
import argparse, json, os, glob, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAGS = {
  "comedy": "#搞笑 #打工人 #职场 #日常 #共鸣 #反转",
  "news":   "#热点解读 #社会观察 #生活 #普通人 #现实",
  "drama":  "#剧情 #反转 #情感 #婚姻 #家庭 #扎心",
  "music":  "#原创歌曲 #AI音乐 #治愈 #深夜 #单曲循环",
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--platform", required=True, choices=["xhs", "dy", "sph"])
    ap.add_argument("--date", required=True)
    a = ap.parse_args()
    d = os.path.join(ROOT, a.dir)
    specs = []
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        if "music" in os.path.basename(f) and not os.path.exists(os.path.join(ROOT, "content/output", f"day{d.rstrip('/').split('/')[-1]}-music", "song.wav")):
            pass
        specs.append((f, json.load(open(f, encoding="utf-8"))))
    items = []
    for i, (path, s) in enumerate(specs[:4], 1):
        slug = s["slug"]
        out = os.path.join(ROOT, "content/output", slug, "final.mp4")
        if not os.path.exists(out):
            print("SKIP missing video", slug); continue
        title = (s.get("hook") or s["lines"][0])[:20]
        title = re.sub(r"[，。！？、]", " ", title).strip()
        last = s["lines"][-1]
        if isinstance(last, dict): last = last["text"]
        desc = f"{last} 本视频由 AI 生成。{TAGS.get(s['type'], '')}"
        items.append({"slot": i, "slug": slug, "file": os.path.relpath(out, ROOT),
                      "title": title, "desc": desc, "status": "pending"})
    q = {"day": a.date, "platform": a.platform, "items": items}
    os.makedirs(os.path.join(ROOT, "content/queue"), exist_ok=True)
    p = os.path.join(ROOT, "content/queue", f"{a.date}.json")
    json.dump(q, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(p, len(items), "items")

if __name__ == "__main__":
    main()
