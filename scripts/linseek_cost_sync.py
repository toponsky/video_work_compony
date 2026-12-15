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
    """口径（CFO 2026-12-13 固化）：**钱包差额为准**。

    来源优先级：
      1. state/linseek-daily.csv 当天行（linseek_watch 写入的「钱包前后差」，已按 topup 修正）
      2. 没有 CSV 行时才退回 state/linseek-cost.json 的逐条求和（并标注 fallback）
    cost.json 的逐条 spent 是并发下的近似值，只能交叉核对，不能当账。
    """
    # 1) CSV
    if os.path.exists(CSV):
        try:
            row = None
            for r in csv.DictReader(open(CSV, encoding="utf-8")):
                if r.get("date") == day:
                    row = r
            if row and row.get("spent_usd") not in (None, ""):
                return round(float(row["spent_usd"]), 6), 1, "wallet_diff"
        except Exception:
            pass
    # 2) fallback
    p = os.path.join(ROOT, "state", "linseek-cost.json")
    if not os.path.exists(p):
        return 0.0, 0, "none"
    recs = json.load(open(p, encoding="utf-8"))
    if isinstance(recs, dict):
        recs = recs.get("records") or []
    usd = 0.0; n = 0
    for r in recs:
        if str(r.get("at") or "")[:10] != day:
            continue
        try:
            v = float(r.get("spent_usd") or 0)
            if v > 0:
                usd += v; n += 1
        except Exception:
            pass
    return round(usd, 6), n, "cost_json_fallback"

def already(day):
    try:
        d = json.load(urllib.request.urlopen(f"{API}?from={day}&to={day}", timeout=15))
        return any(i.get("source") == SRC and not i.get("voided") for i in d.get("items", []))
    except Exception:
        return False

def existing_cny(day):
    try:
        d = json.load(urllib.request.urlopen(f"{API}?from={day}&to={day}", timeout=15))
        return round(sum(float(i.get("amount_cny") or 0) for i in d.get("items", [])
                         if i.get("source") == SRC and not i.get("voided")), 2)
    except Exception:
        return 0.0

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--fx", type=float, default=7.2)
    ap.add_argument("--day", default=datetime.date.today().isoformat())
    ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
    usd, n, src = today_spend(a.day)
    cny = round(usd * a.fx, 2)
    have = existing_cny(a.day)
    delta = round(cny - have, 2)
    print(f"{a.day} 钱包差额 USD {usd:.4f}（来源 {src}）→ 应记 ¥{cny}；已记 ¥{have}；差额 ¥{delta}")
    if usd <= 0:
        print("无花费，不写台账"); return
    if delta < 0.01:
        print("台账已足额，无需补记"); return
    # 2026-12-15 CFO：脚本侧加 (day, category, item) 幂等键——
    # 同一天同一 (category,item) 同一金额只写一次（12-13 08:34 同批写过两次）
    item = "GPT Image 2.6 出图"
    idem_key = f"{a.day}|linseek_image|{item}|{delta:.2f}"
    led_path = os.path.join(ROOT, "state", "cost-sync-ledger.json")
    try:
        led = json.load(open(led_path, encoding="utf-8"))
    except Exception:
        led = {}
    if idem_key in led and not a.dry:
        print(f"IDEM_SKIP 已写过：{idem_key}（{led[idem_key].get('at')}）")
        return
    body = {"day": a.day, "category": "linseek_image",
            "item": item,
            "amount_cny": delta,
            "detail": f"钱包差额 USD {usd:.4f} × {a.fx}（{src}）；已记 ¥{have}，本次补 ¥{delta}",
            "source": SRC,
            "idem_key": idem_key}
    if a.dry:
        print("[DRY]", json.dumps(body, ensure_ascii=False)); return
    req = urllib.request.Request(API, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    r = urllib.request.urlopen(req, timeout=20).read().decode()
    led[idem_key] = {"at": datetime.datetime.now().isoformat(timespec="seconds"), "amount_cny": delta}
    json.dump(led, open(led_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"已记：{a.day} LinSeek +¥{delta}（idem_key={idem_key}）→ {r[:120]}")

if __name__ == "__main__":
    main()
