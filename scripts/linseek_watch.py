#!/usr/bin/env python3
"""LinSeek 钱包与出图成本看门狗（每日）。
- 读钱包余额 → 与上次快照比 → 记当日花费
- 输出：余额、今日花费、本月累计、是否低于阈值
- 追加 state/linseek-daily.csv
用法：python3 scripts/linseek_watch.py [--quiet]
"""
import argparse, csv, datetime, json, os, ssl, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP = os.path.join(ROOT, "state", "linseek-wallet.json")
CSV = os.path.join(ROOT, "state", "linseek-daily.csv")
LOW_USD = 3.0
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE

def key():
    k = os.environ.get("LINSEEK_EXT_KEY", "").strip()
    if k: return k
    try:
        return subprocess.check_output(["security","find-generic-password","-s","linseek-ext-key","-w"], text=True).strip()
    except Exception:
        sys.exit("找不到 linseek-ext-key")

def wallet():
    req = urllib.request.Request("https://www.linseekai.com/v1/billing",
                                 headers={"Authorization": f"Bearer {key()}"})
    d = json.load(urllib.request.urlopen(req, timeout=20, context=CTX))
    return float(d.get("wallet", {}).get("available_usd") or 0)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--quiet", action="store_true"); a = ap.parse_args()
    w = wallet()
    today = datetime.date.today().isoformat()
    prev = {}
    if os.path.exists(SNAP):
        try: prev = json.load(open(SNAP, encoding="utf-8"))
        except Exception: prev = {}
    last_w = prev.get("wallet")
    last_day = prev.get("day")
    spent = round(last_w - w, 4) if last_w is not None else None
    json.dump({"day": today, "wallet": w, "prev_day": last_day, "prev_wallet": last_w},
              open(SNAP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 今日真实花费：优先取逐次记录的余额差之和（更准，不怕跨天快照）
    cost_json = os.path.join(ROOT, "state", "linseek-cost.json")
    day_sum = 0.0
    if os.path.exists(cost_json):
        try:
            seen_k = set()
            for r in json.load(open(cost_json, encoding="utf-8")):
                if not str(r.get("at", "")).startswith(today) or r.get("spent_usd") is None:
                    continue
                k = (r.get("at"), r.get("images"), r.get("spent_usd"))
                if k in seen_k:  # cost_sync 已知有重复记账（2026-12-10 03:29:32）
                    continue
                seen_k.add(k)
                day_sum += float(r["spent_usd"])
        except Exception:
            pass
    if day_sum > 0:
        spent = round(day_sum, 4)
    # 充值日：钱包变多时不能把当天花费抹成 0（D-20261210-04 偏差 1 的根因）
    topup = round(w - last_w, 4) if last_w is not None and w > last_w + 0.005 else 0.0
    if topup and spent is not None and spent < 0:
        spent = day_sum if "day_sum" in dir() else spent
    row_spent = spent if spent is not None and spent >= 0 else 0.0
    # CSV 一天一行（upsert）。旧版每次运行都追加一行，月度累计把当日花费重复累加（2026-12-10 修）。
    rows = []
    if os.path.exists(CSV):
        try: rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
        except Exception: rows = []
    bydate = {}
    for r in rows:
        if r.get("date"):
            bydate[r["date"]] = r  # 同一天只保留最后一行，清掉旧版重复行
    bydate[today] = {"date": today,
                     "wallet_before": "" if last_w is None else f"{last_w:.6f}",
                     "wallet_after": f"{w:.6f}", "spent_usd": f"{row_spent:.4f}", "topup_usd": f"{topup:.4f}"}
    rows = [bydate[d] for d in sorted(bydate)]
    with open(CSV, "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["date", "wallet_before", "wallet_after", "spent_usd", "topup_usd"])
        wr.writeheader(); wr.writerows(rows)
    # 月度累计：以逐次记账 linseek-cost.json 为准（按 (at,images,spent) 去重），CSV 只做快照。
    month_total = 0.0
    if os.path.exists(cost_json):
        try:
            seen_k = set()
            for r in json.load(open(cost_json, encoding="utf-8")):
                if not str(r.get("at", "")).startswith(today[:7]):
                    continue
                k = (r.get("at"), r.get("images"), r.get("spent_usd"))
                if k in seen_k:
                    continue
                seen_k.add(k)
                month_total += float(r.get("spent_usd") or 0)
        except Exception:
            month_total = 0.0
    if month_total <= 0:
        month_total = row_spent
    if not a.quiet:
        print(f"LinSeek 余额 ${w:.2f}（阈值 ${LOW_USD}）")
        print(f"今日出图花费 ${row_spent:.4f}" + ("" if spent is not None else "（首次快照，无法算差）"))
        print(f"本月累计 ${month_total:.4f}")
        if w < LOW_USD: print(f"ALERT 余额低于 ${LOW_USD}，需充值")

if __name__ == "__main__":
    main()
