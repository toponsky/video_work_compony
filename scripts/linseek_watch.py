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
    ap = argparse.ArgumentParser(); ap.add_argument("--quiet", action="store_true")
    # 2026-12-15 CFO：日边界快照要 --snap-only——**只写 {ts, wallet} 到 jsonl**，
    # 不写 day_sum、不覆盖 linseek-wallet.json 的 day/prev 语义（否则 00:02 跑会复现跨天覆盖 bug）
    ap.add_argument("--snap-only", action="store_true", dest="snap_only")
    a = ap.parse_args()
    w = wallet()
    if a.snap_only:
        import json as _j
        pth = os.path.join(ROOT, "state", "linseek-wallet-snaps.jsonl")
        rec = {"ts": datetime.datetime.now().isoformat(timespec="seconds"), "wallet": w}
        with open(pth, "a", encoding="utf-8") as f:
            f.write(_j.dumps(rec, ensure_ascii=False) + "\n")
        print(f"SNAP_ONLY {rec['ts']} wallet ${w:.6f} -> {os.path.relpath(pth, ROOT)}")
        return 0
    today = datetime.date.today().isoformat()
    prev = {}
    if os.path.exists(SNAP):
        try: prev = json.load(open(SNAP, encoding="utf-8"))
        except Exception: prev = {}
    last_w = prev.get("wallet")
    last_day = prev.get("day")
    spent = round(last_w - w, 4) if last_w is not None else None
    _prev_wallet = last_w
    _prev_day = last_day
    try:
        _y = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        _yr = [r for r in json.load(open(os.path.join(ROOT, "state", "linseek-cost.json"), encoding="utf-8"))
               if str(r.get("at", "")).startswith(_y) and r.get("wallet_after") is not None]
        if _yr:
            _yr.sort(key=lambda r: str(r.get("at") or ""))
            _prev_wallet = float(_yr[-1]["wallet_after"])
            _prev_day = _y
    except Exception:
        pass
    json.dump({"day": today, "wallet": w, "prev_day": _prev_day, "prev_wallet": _prev_wallet},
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
    # 2026-12-15 IM 会话：10:05 看门狗跑正常模式时，wallet.json 是旧时点（12-14 23:24）→ 会把
    # 跨天消费算进今天。改用 cost.json 钱包链首尾 + 充值；有日边界 jsonl 时优先用 jsonl。
    chain_spend = None
    chain_start = None
    chain_end = None
    topup_from_rows = 0.0
    try:
        _rows = [r for r in json.load(open(cost_json, encoding="utf-8"))
                 if str(r.get("at", "")).startswith(today)] if os.path.exists(cost_json) else []
        _buckets = {}
        for r in _rows:
            sp = r.get("spent_usd")
            if sp is not None and float(sp) < 0:
                wb = str(r.get("wallet_before"))
                _buckets[wb] = max(_buckets.get(wb, 0.0), -float(sp))
        _cash = 0.0
        for _v in _buckets.values():
            _near = round(_v)
            _cash += _near if abs(_v - _near) <= 3 * 0.044446 else _v
        # 2026-12-15 32d93466：行间钱包跳升也是充值（12-10/12-11 无负行；同一套逻辑）
        def _istop(r):
            sp = r.get("spent_usd"); wb = r.get("wallet_before"); wa = r.get("wallet_after")
            if sp is not None and float(sp) < 0:
                return True
            try:
                return wb is not None and wa is not None and float(wa) - float(wb) > 0.5
            except Exception:
                return False
        _non = [r for r in _rows if not _istop(r)
                and r.get("wallet_before") is not None and r.get("wallet_after") is not None]
        _non.sort(key=lambda r: str(r.get("at") or ""))
        # gap 只在「全部行里相邻、且都不是充值行」时计（防 12-13 双算）
        _allr = [r for r in _rows if r.get("wallet_before") is not None and r.get("wallet_after") is not None]
        _allr.sort(key=lambda r: str(r.get("at") or ""))
        for _a, _b in zip(_allr, _allr[1:]):
            if _istop(_a) or _istop(_b):
                continue
            _gap = float(_b["wallet_before"]) - float(_a["wallet_after"])
            if _gap > 0.5:
                _near = round(_gap)
                _cash += _near if abs(_gap - _near) <= 3 * 0.044446 else _gap
        topup_from_rows = round(_cash, 6)
        if _non:
            chain_spend = round(float(_non[0]["wallet_before"]) + topup_from_rows - float(_non[-1]["wallet_after"]), 6)
            chain_start = float(_non[0]["wallet_before"])
            chain_end = float(_non[-1]["wallet_after"])
    except Exception:
        chain_spend = None
    # jsonl 日边界（若已有今天 00:02 与 23:58 成对）优先
    try:
        _sn = [json.loads(l) for l in open(os.path.join(ROOT, "state", "linseek-wallet-snaps.jsonl"),
                                           encoding="utf-8") if l.strip()]
        _sn.sort(key=lambda x: str(x.get("ts") or ""))
        _early = [x for x in _sn if str(x.get("ts") or "")[:10] == today and str(x.get("ts") or "")[11:19] <= "06:00"]
        _late = [x for x in _sn if str(x.get("ts") or "")[:10] == today and str(x.get("ts") or "")[11:19] >= "21:00"]
        if _early and _late:
            chain_spend = round(float(_early[0]["wallet"]) + topup_from_rows - float(_late[-1]["wallet"]), 6)
    except Exception:
        pass

    # 口径（2026-12-12 CFO 定）：**钱包差额为准**，逐次记账只做交叉核对。
    # 旧逻辑在 day_sum>0 时用 cost.json 求和覆盖钱包差，导致 12-12 记成 $4.71（真实 $1.7778）。
    topup = round(w - last_w, 4) if last_w is not None and w > last_w + 0.005 else 0.0
    wallet_diff = round(last_w - w, 4) if last_w is not None else None
    if wallet_diff is not None and wallet_diff >= -0.005:
        spent = max(0.0, wallet_diff + topup)      # 充值日把充值额加回，避免把花费算成负数
    elif day_sum > 0:
        spent = day_sum                              # 没有可用快照时才退回逐次记账
    if chain_spend is not None:
        spent = chain_spend          # 2026-12-15：优先钱包链/日边界，不依赖旧 wallet.json 时点
        topup = topup_from_rows or topup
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
    # 同一天重复跑（钱包没动）时不要用 0 覆盖已记录的花费
    prev_today = bydate.get(today)
    # 2026-12-15 P1：chain_start/chain_end 优先于 prev_today 的旧 wallet_before
    if chain_start is not None:
        last_w_disp = f"{chain_start:.6f}"
        if wallet_diff is not None and abs(wallet_diff) < 0.005 and prev_today \
                and float(prev_today.get("spent_usd") or 0) > 0:
            row_spent = float(prev_today.get("spent_usd") or 0)
    elif (wallet_diff is not None and abs(wallet_diff) < 0.005 and prev_today
            and float(prev_today.get("spent_usd") or 0) > 0):
        row_spent = float(prev_today.get("spent_usd") or 0)
        last_w_disp = prev_today.get("wallet_before") or ("" if last_w is None else f"{last_w:.6f}")
    else:
        last_w_disp = "" if last_w is None else f"{last_w:.6f}"
    _after_disp = chain_end if chain_end is not None else w
    bydate[today] = {"date": today,
                     "wallet_before": last_w_disp,
                     "wallet_after": f"{_after_disp:.6f}", "spent_usd": f"{row_spent:.4f}",
                     "topup_usd": f"{topup:.4f}"}
    rows = [bydate[d] for d in sorted(bydate)]
    with open(CSV, "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["date", "wallet_before", "wallet_after", "spent_usd", "topup_usd"])
        wr.writeheader(); wr.writerows(rows)
    # 月度累计：口径与台账一致——按 CSV 的每日钱包差额求和（cost.json 仅交叉核对）。
    month_total = sum(float(r.get("spent_usd") or 0) for r in rows
                      if str(r.get("date", "")).startswith(today[:7]))
    if not a.quiet:
        print(f"LinSeek 余额 ${w:.2f}（阈值 ${LOW_USD}）")
        print(f"今日出图花费 ${row_spent:.4f}" + ("" if spent is not None else "（首次快照，无法算差）"))
        print(f"本月累计 ${month_total:.4f}")
        if w < LOW_USD: print(f"ALERT 余额低于 ${LOW_USD}，需充值")

if __name__ == "__main__":
    main()
