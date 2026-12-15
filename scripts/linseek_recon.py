#!/usr/bin/env python3
"""LinSeek 出图对账（2026-12-15 CFO P1）：逐笔明细 vs 钱包差，缺账/扣费失败要报出来。

口径：**钱包差为准**（每笔 spent_usd = wallet_before − wallet_after）；张数×单价只是估算参考。
检查三项（按天）：
  ① 张数×$0.0444 与 钱包差合计 之差 > $0.05 → 告警
  ② status=error 但 spent_usd > 0.005（扣了费没出图）→ 告警
  ③ attempt 没有对应 success/error（请求发出但无结果 = 缺账）→ 告警
用法：python3 scripts/linseek_recon.py [--day 2026-12-14] [--days 2]
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COST = os.path.join(ROOT, "state", "linseek-cost.json")
UNIT = 0.0444


def day_of(rec):
    return str(rec.get("at") or "")[:10]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=2)
    ap.add_argument("--day")
    a = ap.parse_args()
    hist = json.load(open(COST, encoding="utf-8")) if os.path.exists(COST) else []
    days = set(day_of(r) for r in hist[-500:])
    if a.day:
        days = {a.day}
    else:
        days = set(sorted(days)[-a.days:])

    bad = 0
    for d in sorted(days):
        rows = [r for r in hist if day_of(r) == d]
        ok_rows = [r for r in rows if (r.get("status") or "success") == "success"]
        err_rows = [r for r in rows if r.get("status") == "error"]
        att_rows = [r for r in rows if r.get("status") == "attempt"]
        n_img = sum(int(r.get("images") or 0) for r in ok_rows)
        # 口径：**钱包差为准**。优先用日边界快照（state/linseek-wallet.json）；没有才退回逐笔 spent 合计
        spent = sum(float(r.get("spent_usd") or 0) for r in ok_rows) + sum(float(r.get("spent_usd") or 0) for r in err_rows)
        snap = None
        try:
            w = json.load(open(os.path.join(ROOT, "state", "linseek-wallet.json"), encoding="utf-8"))
            if w.get("day") == d and w.get("prev_day") == d:
                snap = round(float(w.get("prev_wallet") or 0) - float(w.get("wallet") or 0), 6)
        except Exception:
            pass
        fixed = n_img * UNIT
        diff = round((snap if snap is not None else spent) - fixed, 6)
        if snap is not None:
            print(f"  （钱包日边界差 ${snap:.6f}；逐笔合计 ${spent:.6f}——并发时逐笔会重复计，**以快照为准**）")
        # attempt 无后续结果（同日同 hash 无 success/error）
        orphans = []
        for r in att_rows:
            h = r.get("prompt_hash")
            t = str(r.get("at") or "")
            later = [x for x in rows if x.get("prompt_hash") == h and str(x.get("at") or "") >= t
                     and (x.get("status") not in ("attempt",))]
            if not later:
                orphans.append(t)
        charged_fail = [r for r in err_rows if float(r.get("spent_usd") or 0) > 0.005]
        line = f"{d}: 成功 {len(ok_rows)} 笔/{n_img} 张｜失败 {len(err_rows)}｜attempt {len(att_rows)}｜钱包差合计 ${spent:.6f}｜估算 ${fixed:.6f}｜差 ${diff:+.6f}"
        print(line)
        probs = []
        if abs(diff) > 0.05:
            probs.append(f"差额 ${diff:+.4f} > $0.05")
        if charged_fail:
            probs.append(f"{len(charged_fail)} 笔失败但扣费（合计 ${sum(float(r.get('spent_usd') or 0) for r in charged_fail):.4f}）")
        if orphans:
            probs.append(f"{len(orphans)} 笔 attempt 无结果（{', '.join(o[11:19] for o in orphans[:5])}）")
        if probs:
            bad += 1
            print("  ALERT " + "；".join(probs))
            try:
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "normal",
                                "--title", f"LinSeek 对账异常 {d}",
                                "--body", "；".join(probs) + "\n明细见 state/linseek-cost.json"], timeout=90)
            except Exception:
                pass
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
