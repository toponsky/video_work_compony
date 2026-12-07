#!/usr/bin/env python3
"""day21 批次：写当天队列 + 登记中台（POST upsert）。

用法：python3 scripts/queue_day21.py --choices content/day21/choices.json
choices.json: {"day":"2026-12-03","note":"...","items":[{slot,slug,file,title,desc,note,variant,type}]}
"""
import argparse, json, os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080"


def req(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method=method)
    with urllib.request.urlopen(r, timeout=20) as resp:
        return json.load(resp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--choices", required=True)
    a = ap.parse_args()
    ch = json.load(open(a.choices, encoding="utf-8"))
    day = ch["day"]
    q = {"day": day, "platform": "sph", "note": ch.get("note", ""), "items": []}
    for it in ch["items"]:
        q["items"].append({
            "slot": it["slot"], "slug": it["slug"], "file": it["file"],
            "title": it["title"], "desc": it["desc"], "status": "pending",
            "platform": "sph", "note": it.get("note", ""),
        })
    qp = os.path.join(ROOT, "content", "queue", f"{day}.json")
    os.makedirs(os.path.dirname(qp), exist_ok=True)
    old = None
    if os.path.exists(qp):
        old = json.load(open(qp, encoding="utf-8"))
    if old:
        # 旧队列留档，不覆盖历史
        bak = qp.replace(".json", f"-superseded-{len(old.get('items', []))}.json")
        json.dump(old, open(bak, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("old queue archived ->", os.path.relpath(bak, ROOT))
    json.dump(q, open(qp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("queue written", qp, len(q["items"]), "items")

    for it in ch["items"]:
        body = {"slug": it["slug"], "day": day, "type": it.get("type", "insight"),
                "title": it["title"], "platforms": ["sph"], "status": "backup",
                "video_path": it["file"], "made_by": it.get("made_by", "local"),
                "note": it.get("note", "")}
        try:
            r = req("POST", f"{PI}/api/company", body)
            print("registered", it["slug"], "id=", r.get("id") if isinstance(r, dict) else r)
        except Exception as e:
            print("register FAIL", it["slug"], str(e)[:120])


if __name__ == "__main__":
    main()
