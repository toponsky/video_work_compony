#!/usr/bin/env python3
"""缓冲池扫描：找出「已签核 + fails 空 + 未发布 + 没作废」的成片，写 state/buffer.json。
排除三类（2026-12-08 修：之前只认 qc.json 的 human_checked，把判死的片也算成可用）：
  1. 中台上已发布
  2. 任一队列里 status=rejected / cancelled
  3. state/voided.json 里列出的作废片（Owner/CFO 判死、清池作废的旧 take）
用法：python3 scripts/buffer_scan.py [--json]
"""
import glob, json, os, sys, urllib.request

ROOT = "/Users/yimingliu/视频翻拍公司"

def queued_slugs():
    """已经排进某天队列（slot 有值且不是 rejected）的，算「已排期」，不算池子。"""
    out = set()
    for qp in glob.glob(os.path.join(ROOT, "content", "queue", "*.json")):
        try:
            q = json.load(open(qp, encoding="utf-8"))
        except Exception:
            continue
        for it in q.get("items", []):
            if it.get("slot") is not None and it.get("status") not in ("rejected", "cancelled"):
                out.add(it.get("slug"))
    return out


def dead_slugs():
    """队列里被拒/取消的 + voided.json 里作废的，一律不算可用。"""
    dead = set()
    for qp in glob.glob(os.path.join(ROOT, "content", "queue", "*.json")):
        try:
            q = json.load(open(qp, encoding="utf-8"))
        except Exception:
            continue
        for it in q.get("items", []):
            if it.get("status") in ("rejected", "cancelled", "failed", "blocked"):
                dead.add(it.get("slug"))
    try:
        v = json.load(open(os.path.join(ROOT, "state", "voided.json"), encoding="utf-8"))
        for it in v.get("items", []):
            if it.get("slug"):
                dead.add(it["slug"])
    except Exception:
        pass
    return dead


BACKUP_FILE = os.path.join(ROOT, "state", "buffer-backup.json")


def backup_slugs():
    """只作档期 backup、不计入「真实可用」条数的片（规则见 buffer-pool.md）。"""
    try:
        d = json.load(open(BACKUP_FILE, encoding="utf-8"))
        return set(d.get("slugs") or [])
    except Exception:
        return set()


def published_slugs():
    try:
        d = json.load(urllib.request.urlopen("http://192.168.178.132:8080/api/company", timeout=10))
        return {i.get("slug") for i in d.get("items", []) if i.get("status") == "published"}
    except Exception:
        return set()

def main():
    pub = published_slugs()
    queued = queued_slugs()
    dead = dead_slugs()
    rows = []
    for p in glob.glob(os.path.join(ROOT, "content", "output", "*", "qc.json")):
        slug = os.path.basename(os.path.dirname(p))
        try: q = json.load(open(p, encoding="utf-8"))
        except Exception: continue
        hc = q.get("human_checked")
        if not hc or (q.get("fails") or []): continue
        # 与成片同目录的 final 文件
        cands = [f for f in ("final.mp4", "final3.mp4", "final4.mp4") if os.path.exists(os.path.join(ROOT, "content", "output", slug, f))]
        rows.append({"slug": slug, "duration": q.get("duration"), "signed_by": hc.get("by"),
                     "signed_at": hc.get("at"), "published": slug in pub, "final": cands[:1]})
    backup_set = backup_slugs()
    buf_all = [r for r in rows if not r["published"] and r["final"] and r["slug"] not in dead
               and r["slug"] not in queued]
    backup = [r for r in buf_all if r["slug"] in backup_set]
    buf = [r for r in buf_all if r["slug"] not in backup_set]
    out = {"scanned_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
           "approved_total": len(rows), "buffer_items": len(buf),
           "backup_items": len(backup), "items": buf, "backups": backup}
    json.dump(out, open(os.path.join(ROOT, "state", "buffer.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False, indent=1)); return
    print(f"已签核 {len(rows)} 条；排除已发布 / 队列 rejected / 已排期 / voided.json 后 = "
          f"缓冲池 {len(buf)} 条 + backup-only {len(backup)} 条（真实可用目标 6）")
    for r in buf:
        print(f"  - {r['slug']:<40}{r['duration']}s  签核 {r['signed_by']} @ {r['signed_at']}")
    for r in backup:
        print(f"  - [backup-only，不计池] {r['slug']:<40}{r['duration']}s  签核 {r['signed_by']} @ {r['signed_at']}")

if __name__ == "__main__":
    main()
