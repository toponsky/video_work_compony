#!/usr/bin/env python3
"""插单/换档工具（CFO 或 IT 用）。改队列但不发布。

用法：
  # 插一条到今天的 slot 3（文件必须已存在且已过 QC）
  python3 scripts/insert_video.py --slug my-video --slot 3 \
      --title "标题" --desc "描述" --day 2026-12-08 --by CFO

  # 撤掉某条（改成 rejected，并写原因）
  python3 scripts/insert_video.py --slug my-video --remove "画面不符合要求" --day 2026-12-08 --by CFO

  # 只检查不改
  python3 scripts/insert_video.py ... --dry
规则：
  - 文件不存在 → 拒绝（GUARD_NO_FILE）
  - 同 slug 已在队列 → 更新而不是重复插入
  - 每次改动写 state/queue-changes.log
"""
import argparse, datetime, json, os, sys

ROOT = "/Users/yimingliu/视频翻拍公司"
LOG = os.path.join(ROOT, "state", "queue-changes.log")

def qpath(day): return os.path.join(ROOT, "content", "queue", f"{day}.json")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--day", default=datetime.date.today().isoformat())
    ap.add_argument("--slot", type=int)
    ap.add_argument("--file")
    ap.add_argument("--title", default="")
    ap.add_argument("--desc", default="")
    ap.add_argument("--remove", metavar="REASON")
    ap.add_argument("--by", default="CFO")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    p = qpath(a.day)
    if not os.path.exists(p):
        sys.exit(f"NO_QUEUE {p}（先建队列骨架）")
    d = json.load(open(p, encoding="utf-8"))
    items = d.setdefault("items", [])
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    cur = next((i for i in items if i.get("slug") == a.slug), None)

    if a.remove:
        if not cur:
            sys.exit(f"NOT_IN_QUEUE {a.slug}")
        cur["status"] = "rejected"; cur["slot"] = None
        cur["note"] = (cur.get("note") or "") + f"｜{ts} {a.by} 撤下：{a.remove}"
        action = f"remove slot(was {cur.get('slot')})"
    else:
        f = a.file or (cur or {}).get("file")
        if not f: sys.exit("缺 --file")
        full = f if os.path.isabs(f) else os.path.join(ROOT, f)
        if not os.path.exists(full):
            sys.exit(f"GUARD_NO_FILE {f}")
        item = cur or {"slug": a.slug, "platform": "sph"}
        item.update({"slot": a.slot, "file": f, "title": a.title or item.get("title", ""),
                     "desc": a.desc or item.get("desc", ""), "status": "pending", "platform": "sph"})
        item["note"] = f"{ts} {a.by} 插单/改档"
        if not cur: items.append(item)
        # 同 slot 冲突检查
        clash = [i["slug"] for i in items if i.get("slot") == a.slot and i is not item]
        if clash:
            print(f"WARN slot {a.slot} 已被 {clash} 占用，两者会抢同一档")
        action = f"insert/update slot={a.slot} file={f}"

    if a.dry:
        print(f"[DRY] {action}")
        return
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(f"{ts}\t{a.day}\t{a.slug}\t{action}\tby={a.by}\n")
    print(f"OK {action} → {os.path.relpath(p, ROOT)}")

if __name__ == "__main__":
    main()
