#!/usr/bin/env python3
"""会计日结：核对已发布视频的成本记录是否齐全、合计是否对得上。"""
import argparse, json, urllib.request, datetime

PI = "http://192.168.178.132:8080"

def get(path):
    with urllib.request.urlopen(PI + path, timeout=15) as r:
        return json.load(r)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=datetime.date.today().isoformat())
    a = ap.parse_args()
    comp = get("/api/company")
    cost = get(f"/api/cost?from={a.day}&to={a.day}")
    items = [i for i in comp["items"] if i["day"] == a.day]
    published = [i for i in items if i["status"] == "published"]
    missing = [i["slug"] for i in published if not (i.get("cost") or 0) > 0]
    prod = sum(float(i.get("cost") or 0) for i in published)
    total = float(cost["totals"]["total"] or 0)
    delta = round(total - prod, 2)  # 网费已停记（2026-12-01），不再有固定项
    print(f"【对账】已发布 {len(published)} 条，有成本 {len(published)-len(missing)} 条；缺失 {len(missing)}")
    if missing: print("  缺失:", ", ".join(missing))
    print(f"【合计】生产 {prod:.2f} 元 = {total:.2f} 元")
    print(f"【异常】{'无' if abs(delta) < 0.01 else f'差额 {delta:+.2f} 元'}")
    cats = {c["category"]: round(float(c["total"]), 2) for c in cost["by_category"]}
    print("【分类】", ", ".join(f"{k} {v}" for k, v in cats.items()))

if __name__ == "__main__":
    main()
