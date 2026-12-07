#!/usr/bin/env python3
"""把一条《动物界蹦迪》插进指定日期队列的指定 slot。
用法：python3 scripts/queue_anim_slot.py --day 2026-12-04 --slot 2 --slug anim01 --file content/output/anim01/final.mp4
不传 --title/--desc 时用默认文案。占用冲突时把原条目顺延到下一个空 slot（4、5），都满则标 backup。
"""
import argparse, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLE = "动物界蹦迪大赛｜谁才是 C 位？"
DESC = ("熊猫、小虎、橘猫、狸花、泰迪，五只一起蹦迪，你投谁？ 本视频由 AI 生成。"
        "#动物 #蹦迪 #萌宠 #AI生成")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", required=True)
    ap.add_argument("--slot", type=int, required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--title", default=TITLE)
    ap.add_argument("--desc", default=DESC)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    fpath = os.path.join(ROOT, a.file)
    if not os.path.isfile(fpath) or os.path.getsize(fpath) < 1_000_000:
        print(f"NO_FILE {a.file}"); sys.exit(7)
    qpath = os.path.join(ROOT, "content/queue", f"{a.day}.json")
    q = {"day": a.day, "platform": "sph", "items": []}
    if os.path.isfile(qpath):
        q = json.load(open(qpath, encoding="utf-8"))
    items = [i for i in q.get("items", []) if i.get("slug") != a.slug]

    # 目标 slot 被占则顺延占位者
    taken = {i.get("slot") for i in items}
    if a.slot in taken:
        free = next((s for s in (4, 5, 3, 2, 1) if s not in taken and s != a.slot), None)
        for i in items:
            if i.get("slot") == a.slot:
                if free:
                    i["slot"] = free
                    i["note"] = ((i.get("note") or "") + f"｜slot {a.slot} 让给 {a.slug}，顺延到 {free}").strip("｜")
                else:
                    i["status"] = "backup"
                    i["note"] = ((i.get("note") or "") + f"｜slot {a.slot} 让给 {a.slug}，标 backup").strip("｜")
                break

    items.append({"slug": a.slug, "file": a.file, "title": a.title, "desc": a.desc,
                  "status": "pending", "platform": "sph", "slot": a.slot})
    items.sort(key=lambda x: (x.get("slot") is None, x.get("slot") or 99))
    q["items"] = items
    q["note"] = (q.get("note", "") + f" | {a.day} slot{a.slot} 插入《动物界蹦迪》{a.slug}").strip(" |")

    if a.dry:
        print(json.dumps(q, ensure_ascii=False, indent=1)); return
    if os.path.isfile(qpath):
        shutil.copy(qpath, qpath + ".bak")
    json.dump(q, open(qpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"OK {qpath}: slot{a.slot}={a.slug}, items={len(items)}")

if __name__ == "__main__":
    main()
