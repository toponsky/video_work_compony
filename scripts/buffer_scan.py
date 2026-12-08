#!/usr/bin/env python3
"""缓冲池扫描：找出「已签核 + fails 空 + 未发布」的成片，写 state/buffer.json。
用法：python3 scripts/buffer_scan.py [--json]
"""
import glob, json, os, sys, urllib.request

ROOT = "/Users/yimingliu/视频翻拍公司"

def published_slugs():
    try:
        d = json.load(urllib.request.urlopen("http://192.168.178.132:8080/api/company", timeout=10))
        return {i.get("slug") for i in d.get("items", []) if i.get("status") == "published"}
    except Exception:
        return set()

def main():
    pub = published_slugs()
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
    buf = [r for r in rows if not r["published"] and r["final"]]
    out = {"scanned_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
           "approved_total": len(rows), "buffer_items": len(buf), "items": buf}
    json.dump(out, open(os.path.join(ROOT, "state", "buffer.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False, indent=1)); return
    print(f"已签核 {len(rows)} 条，其中未发布且有成片 = 缓冲池 {len(buf)} 条（目标 6）")
    for r in buf:
        print(f"  - {r['slug']:<40}{r['duration']}s  签核 {r['signed_by']} @ {r['signed_at']}")

if __name__ == "__main__":
    main()
