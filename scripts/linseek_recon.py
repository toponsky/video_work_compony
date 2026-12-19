#!/usr/bin/env python3
"""LinSeek 出图对账 v2（2026-12-15，按 IM 会话三方复核修正）。

口径（唯一正确）：**钱包差为准**；逐笔 spent 只作明细（并发下 before−after 互相包含 → 不可求和）。

日花费（按优先序）：
  ① 成对日边界快照（state/linseek-wallet-snaps.jsonl：d 日 00:02 或 d-1 23:58 → d 日 23:58 或 d+1 00:02）
  ② **钱包链首尾**：cost.json 当天首条 wallet_before → 末条 wallet_after（+ 当天充值）
  ③ 旧 state/linseek-wallet.json（时点不固定，可能截断；仅大概，标注）

充值/负行：spent_usd<0 或 wallet_after−wallet_before>0.5 视为 topup（可能重复行 → 去重），
          **不计入 spent、不计入张数**。

告警：|实际 − 张数×$0.044446| > $0.05（缺条/多记）；12-15 前仅记录不告警（无日边界快照，已知限制）。
用法：python3 scripts/linseek_recon.py [--days 2] [--day D] [--dry|--no-alert]
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COST = os.path.join(ROOT, "state", "linseek-cost.json")
SNAPS = os.path.join(ROOT, "state", "linseek-wallet-snaps.jsonl")
WSNAP = os.path.join(ROOT, "state", "linseek-wallet.json")
UNIT = 0.044446
NO_ALERT_BEFORE = "2026-12-15"


def load_cost(path=None):
    path = path or COST
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []


def is_topup(r):
    sp = r.get("spent_usd")
    wb, wa = r.get("wallet_before"), r.get("wallet_after")
    if sp is not None and float(sp) < 0:
        return True
    if wb is not None and wa is not None and float(wa) - float(wb) > 0.5:
        return True
    return False


def load_snaps():
    out = []
    if os.path.exists(SNAPS):
        for l in open(SNAPS, encoding="utf-8"):
            l = l.strip()
            if not l:
                continue
            try:
                out.append(json.loads(l))
            except Exception:
                pass
    out.sort(key=lambda x: str(x.get("ts") or ""))
    return out


def day_bounds(d, snaps, rows):
    """返回 (spend, source, topup) 或 (None, '', topup)"""
    topup = 0.0
    # 充值可能被写成两条（同一笔：同一 wallet_before，一条含 1 张扣费）
    # → 按 wallet_before 归组，取「最大的一次性到账」= max(-spent)
    buckets = {}
    for r in rows:
        if is_topup(r):
            wb = str(r.get("wallet_before"))
            buckets[wb] = max(buckets.get(wb, 0.0), -float(r.get("spent_usd") or 0))
    # 2026-12-15 a976 定论：负行是**真实出图请求**（各 1 张），不是重复充值行；
    # 净到账 = 现金 − 首张扣费（50 − 0.044446）→ 现金 ≈ 净到账取整到美元（容差 3×UNIT）
    _cash = 0.0
    for _v in buckets.values():
        _near = round(_v)
        _cash += _near if abs(_v - _near) <= 3 * UNIT else _v
    # 2026-12-15 32d93466：**行间钱包跳升**也是充值（12-10/12-11 无负行）
    # 排序后的非充值行：若 next.wallet_before − prev.wallet_after > 0.5 → gap topup
    try:
        # 只在「相邻两条**都在全部行里相邻**且都不是充值行」时计 gap——
        # 否则 12-13 那种「负行 + 之后跳升」会被算两次（2026-12-15 P1）
        _all = [r for r in rows if r.get("wallet_before") is not None
                and r.get("wallet_after") is not None]
        _all.sort(key=lambda r: str(r.get("at") or ""))
        for _a, _b in zip(_all, _all[1:]):
            if is_topup(_a) or is_topup(_b):
                continue
            _gap = float(_b["wallet_before"]) - float(_a["wallet_after"])
            if _gap > 0.5:
                _near = round(_gap)
                _cash += _near if abs(_gap - _near) <= 3 * UNIT else _gap
    except Exception:
        pass
    topup = round(_cash, 6)
    # ① jsonl 成对边界
    day_snaps = [x for x in snaps if str(x.get("ts") or "")[:10] == d]
    # 2026-12-19 修：边界只取「相邻日」（原 any earlier/any later 会跨多天：缺 12-18 00:02 时
    # 12-17 的 end 取了 12-19 00:02、12-18 的 start 取了 12-16 23:58 → 窗口 48h，误报 ~20 张）
    import datetime as _dt
    _d0 = _dt.date.fromisoformat(d)
    prev_day = (_d0 - _dt.timedelta(days=1)).isoformat()
    next_day = (_d0 + _dt.timedelta(days=1)).isoformat()
    prev_snaps = [x for x in snaps if str(x.get("ts") or "")[:10] == prev_day]
    nxt = [x for x in snaps if str(x.get("ts") or "")[:10] == next_day]

    def _early(lst):
        return [x for x in lst if str(x.get("ts") or "")[11:19] <= "06:00"]

    def _late(lst):
        return [x for x in lst if str(x.get("ts") or "")[11:19] >= "21:00"]

    start = end = None
    # 2026-12-15 32d93466：**同时点边界**（d 00:02 → d+1 00:02），
    # 避免 23:58–00:02 这 4 分钟被漏掉；23:58 只作容错。
    e_d = _early(day_snaps)
    if e_d:
        start = (float(e_d[0]["wallet"]), e_d[0]["ts"])
    if start is None:
        p_late = _late(prev_snaps)
        if p_late:
            start = (float(p_late[-1]["wallet"]), p_late[-1]["ts"])
    e_next = _early(nxt)
    if e_next:
        end = (float(e_next[0]["wallet"]), e_next[0]["ts"])
    if end is None and nxt:
        end = (float(nxt[0]["wallet"]), nxt[0]["ts"])
    # 2026-12-15：优先级 = 次日 00:02 → **次日首条 cost 行 before** → d 23:58（仅前两者都无时容错）
    # （原来 l_d 先跑，导致「缺次日 00:02 但次日有 cost 行」时仍用 d 23:58，少计 4 分钟）
    _end_fallback = ""
    if end is None:
        try:
            _allc = load_cost()
            _later = [r for r in _allc if str(r.get("at") or "")[:10] > d
                      and r.get("wallet_before") is not None]
            _later.sort(key=lambda r: str(r.get("at") or ""))
            if _later:
                end = (float(_later[0]["wallet_before"]), _later[0]["at"])
                _end_fallback = "次日首行兜底"
        except Exception:
            pass
    if end is None:
        l_d = _late(day_snaps)
        if l_d:
            end = (float(l_d[-1]["wallet"]), l_d[-1]["ts"])
            _end_fallback = "d 23:58 容错"
    if start and end:
        sp = round(start[0] + topup - end[0], 6)
        _src = f"jsonl 日边界（{start[1][5:16]} → {end[1][5:16]}" + (f"，{_end_fallback}" if _end_fallback else "") + "）"
        return sp, _src, topup
    # ② 钱包链首尾（cost.json 当天首 before → 末 after）
    non_top = [r for r in rows if not is_topup(r) and r.get("wallet_before") is not None
               and r.get("wallet_after") is not None]
    if non_top:
        non_top.sort(key=lambda r: str(r.get("at") or ""))
        a = float(non_top[0]["wallet_before"])
        b = float(non_top[-1]["wallet_after"])
        sp = round(a + topup - b, 6)
        return sp, f"钱包链首尾（{non_top[0]['at'][11:19]} → {non_top[-1]['at'][11:19]}）", topup
    # ③ 旧 wallet.json
    try:
        w = json.load(open(WSNAP, encoding="utf-8"))
        if w.get("day") == d and w.get("prev_day") == d:
            return round(float(w.get("prev_wallet") or 0) - float(w.get("wallet") or 0), 6), \
                "linseek-wallet.json（时点不固定，可能截断，仅大概）", topup
    except Exception:
        pass
    return None, "", topup


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=2)
    ap.add_argument("--day")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--cost", default=COST, help="成本 json 路径（测试用，默认 state/linseek-cost.json）")
    ap.add_argument("--no-alert", action="store_true", dest="no_alert")
    a = ap.parse_args()
    do_alert = not (a.dry or a.no_alert)
    _cost_path = a.cost
    rows_all = load_cost(_cost_path)
    snaps = load_snaps()
    days = {str(r.get("at"))[:10] for r in rows_all if r.get("at")}
    days = {a.day} if a.day else set(sorted(days)[-a.days:])
    today = datetime.date.today().isoformat()
    bad = 0
    for d in sorted(days):
        rows = [r for r in rows_all if str(r.get("at"))[:10] == d]
        # 2026-12-15 a976：负行/充值行**也是真实出图请求**（各 1 张）→ 计入 n_img
        ok_rows = [r for r in rows if (r.get("status") or "success") == "success"]
        err_rows = [r for r in rows if r.get("status") == "error"]
        att_rows = [r for r in rows if r.get("status") == "attempt"]
        # 2026-12-15 IM 会话核证：**不按 (at,images,spent) 去重**——12-14 23:17:20 两条同值行是
        # 两个真实并发请求（段内行数=units=20）。去重会把缺账数报多 1 张。
        uniq = ok_rows
        n_img = sum(int(r.get("images") or 0) for r in uniq)
        spend, src, topup = day_bounds(d, snaps, rows)
        est = round(n_img * UNIT, 6)
        diff = None if spend is None else round(spend - est, 6)
        print(f"{d}: 记录 {len(ok_rows)} 笔/{n_img} 张｜失败 {len(err_rows)}｜attempt {len(att_rows)}"
              + (f"｜充值 +${topup:.4f}" if topup else "")
              + (f"｜钱包差 ${spend:.6f}（{src}）" if spend is not None else "｜无钱包差")
              + (f"｜估算 ${est:.6f}｜差 ${diff:+.6f}" if diff is not None else ""))
        if spend is not None and 0.005 < abs(diff) <= 0.05:
            # 单笔缺账（<$0.05）不告警，但要提示——否则永远发现不了
            print(f"  NOTE 差 {diff:+.6f} ≈ {abs(diff)/UNIT:.1f} 张，**疑缺条**（低于 $0.05 告警阈值，仅提示）")
        probs = []
        if spend is None:
            probs.append("无可用日花费来源")
        elif abs(diff) > 0.05:
            probs.append(f"差 ${diff:+.4f}（≈{abs(diff)/UNIT:.1f} 张）")
        charged_fail = [r for r in err_rows if float(r.get("spent_usd") or 0) > 0.005]
        # ③ attempt 孤儿检查（2026-12-15 IM 会话：v2 丢回这条）
        # 请求前写 status=attempt（wallet_after=null）；若进程被 kill/超时未落 error → 孤儿
        orphans = []
        for r in att_rows:
            h = r.get("prompt_hash")
            if not h:
                continue
            t = str(r.get("at") or "")
            later = [x for x in rows if x.get("prompt_hash") == h and str(x.get("at") or "") >= t
                     and (x.get("status") or "success") in ("success", "error")]
            if not later:
                orphans.append(t)
        if orphans:
            probs.append(f"attempt 孤儿 {len(orphans)} 条（{', '.join(o[11:19] for o in orphans[:5])}）")
        if charged_fail:
            probs.append(f"失败但扣费 {len(charged_fail)} 笔")
        if d < NO_ALERT_BEFORE:
            print("  （历史日：仅记录不告警；快照时点不固定，已知限制）")
            probs = []
        elif d >= today:
            print("  （当日未封账：等次日 00:02 快照再对）")
            probs = [p for p in probs if "无可用日花费来源" not in p]
        if probs:
            bad += 1
            print("  ALERT " + "；".join(probs))
            if do_alert:
                try:
                    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "normal",
                                    "--title", f"LinSeek 对账异常 {d}", "--body", "；".join(probs)
                                    + "\n明细见 state/linseek-cost.json"], timeout=90)
                except Exception:
                    pass
            else:
                print("  ALERT_SUPPRESSED(--dry)")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
