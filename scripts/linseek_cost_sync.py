#!/usr/bin/env python3
"""把 LinSeek 出图花费写进中台成本台账（category=linseek_image）。
- 读 state/linseek-daily.csv 的今日 spent_usd
- USD→CNY 用固定汇率（默认 7.2，可用 --fx 覆盖）
- POST 到 /api/cost，已写过当天则不重复写（用 source+day 去重）
用法：python3 scripts/linseek_cost_sync.py [--fx 7.2] [--day YYYY-MM-DD] [--dry]
"""
import argparse, csv, datetime, json, os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "state", "linseek-daily.csv")
API = "http://192.168.178.132:8080/api/cost"
SRC = "linseek_image"

def today_spend(day):
    """2026-12-13 改口径：唯一真相 = state/linseek-cost.json 的逐条 spent_usd 求和。

    旧实现读 linseek-daily.csv 的「当天最后一行」，两个 bug：
      ① CSV 只有 12-10 之后的数据 → 12-09 整段丢
      ② 同一天多次出图只在第一次同步，后续永不入账（配合 already() 的 skip）
    """
    p = os.path.join(ROOT, "state", "linseek-cost.json")
    if not os.path.exists(p):
        return 0.0, 0
    recs = json.load(open(p, encoding="utf-8"))
    if isinstance(recs, dict):
        recs = recs.get("records") or []
    usd = 0.0; n = 0
    for r in recs:
        if str(r.get("at") or "")[:10] != day:
            continue
        try:
            usd += float(r.get("spent_usd") or 0); n += 1
        except Exception:
            pass
    return round(usd, 6), n

def already(day):
    try:
        d = json.load(urllib.request.urlopen(f"{API}?from={day}&to={day}", timeout=15))
        return any(i.get("source") == SRC and not i.get("voided") for i in d.get("items", []))
    except Exception:
        return False

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--fx", type=float, default=7.2)
    ap.add_argument("--day", default=datetime.date.today().isoformat())
    ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
    usd, n = today_spend(a.day)
    cny = round(usd * a.fx, 2)
    if usd <= 0:
        print(f"{a.day} 无 LinSeek 花费（USD 0），不写台账"); return
    if already(a.day):
        print(f"{a.day} 已有 {SRC} 记录，跳过"); return
    body = {"day": a.day, "category": "linseek_image", "item": "GPT Image 2.6 出图",
            "amount_cny": cny, "detail": f"USD {usd:.4f} × {a.fx}（{n} 次记录，余额差法）",
            "source": SRC}
    if a.dry:
        print("[DRY]", json.dumps(body, ensure_ascii=False)); return
    req = urllib.request.Request(API, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    r = urllib.request.urlopen(req, timeout=20).read().decode()
    print(f"已记：{a.day} LinSeek ¥{cny}（USD {usd:.4f}）→ {r[:120]}")

if __name__ == "__main__":
    main()
