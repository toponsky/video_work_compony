#!/usr/bin/env python3
"""假期余额跑道看板（D-20261213-09）：月度上限暂停，平台余额是硬顶。

做三件事：
1. 读各平台余额（DeepSeek / LinSeek / RunningHub CN / rnote）
2. 按最近 7 天实测日均估算「还能跑几天」
3. 余额 <20% 发飞书提醒；<5% 标 CRITICAL（应停新线、只保现有线）

用法：python3 scripts/budget_vacation.py [--dry-run]
退出码：0 正常 / 2 有平台 <20% / 3 有平台 <5%
"""
import argparse, datetime, json, os, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "http://192.168.178.132:8080"
VACATION_END = datetime.date(2027, 1, 4)

def get(url, timeout=15):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")

def deepseek_balance():
    """从 api_credit_watch 文本输出里抽 DeepSeek 余额"""
    import re
    try:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "api_credit_watch.py"),
                            "--runninghub-min", "50"], capture_output=True, text=True, timeout=240)
        m = re.search(r"deepseek\s+ok\s+¥([0-9.]+)", (r.stdout or "") + (r.stderr or ""))
        return float(m.group(1)) if m else None
    except Exception:
        return None

def linseek_balance():
    try:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "linseek_watch.py")],
                           capture_output=True, text=True, timeout=120)
        import re
        m = re.search(r"余额 \$([0-9.]+)", r.stdout or "")
        return float(m.group(1)) if m else None
    except Exception:
        return None

def daily_burn():
    """最近 7 天现金日均（不含一次性 ≥50 元）"""
    today = datetime.date.today()
    frm = (today - datetime.timedelta(days=7)).isoformat()
    try:
        d = get(f"{API}/api/cost?from={frm}&to={today.isoformat()}")
        items = d.get("items") or []
        by = {}
        for i in items:
            if i.get("category") in ("power", "network"): continue
            by.setdefault(i.get("day"), 0.0)
            by[i["day"]] += float(i.get("amount_cny") or 0)
        # 一次性判定：单日 ≥50 且前后日历日都不 ≥50 才算一次性（连续 2 天大额 = 新常态，进日耗）
        big = {d for d, v in by.items() if v >= 50}
        oneoff = set()
        for d in big:
            dt = datetime.date.fromisoformat(d)
            prev = (dt - datetime.timedelta(days=1)).isoformat()
            nxt = (dt + datetime.timedelta(days=1)).isoformat()
            if prev in big or nxt in big:
                continue
            oneoff.add(d)
        vals = [v for d, v in by.items() if d not in oneoff]
        return round(sum(vals) / len(vals), 2) if vals else None
    except Exception:
        return None

def deepseek_daily_burn():
    """DeepSeek 单独日耗：近 7 天（含今日）deepseek 类目日均，用于跑道单列。"""
    try:
        today = datetime.date.today()
        frm = (today - datetime.timedelta(days=6)).isoformat()
        d = get(f"{API}/api/cost?from={frm}&to={today.isoformat()}")
        by = {}
        for i in d.get("items") or []:
            if i.get("voided") or i.get("category") != "deepseek": continue
            by.setdefault(i["day"], 0.0)
            by[i["day"]] += float(i.get("amount_cny") or 0)
        if not by: return None
        return round(sum(by.values()) / 7, 2)
    except Exception:
        return None

def current_burn():
    """2026-12-16 CFO D-20261216-10：**当前速率 = 最近一段连续大额日的日均**（主口径，告警/跑道用它）。
    7 天均值（daily_burn）作副参考 —— 它把低耗日也平均进去会高估跑道 2.3 倍（22.55→28 天；61.4→10.1 天）。"""
    today = datetime.date.today()
    frm = (today - datetime.timedelta(days=7)).isoformat()
    try:
        d = get(f"{API}/api/cost?from={frm}&to={today.isoformat()}")
        by = {}
        for i in d.get("items") or []:
            if i.get("category") in ("power", "network"): continue
            by.setdefault(i["day"], 0.0)
            by[i["day"]] += float(i.get("amount_cny") or 0)
        days = sorted(by)
        best, run, prev = [], [], None
        for dd in days:
            try:
                cur = datetime.date.fromisoformat(dd)
            except Exception:
                continue
            if by[dd] >= 50 and prev is not None and (cur - prev).days == 1:
                run.append((dd, by[dd]))
            elif by[dd] >= 50:
                run = [(dd, by[dd])]
            else:
                run = []
            if len(run) > len(best):
                best = list(run)
            prev = cur
        if len(best) >= 2:
            # 2026-12-16 CFO D-10：主口径 = **最近 2 个大额日**的日均（12-15/16 = 147.41/137.75 → 142.6 → 4.4 天）
            # （取最近 2 天而不是整段连续：连续段含 12-13/14 的 65/51，会把"当前速率"拉低到 100 → 6.2 天）
            tail = best[-2:]
            return round(sum(v for _, v in tail) / len(tail), 2)
        return None
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    ds = deepseek_balance(); ls = linseek_balance(); burn = daily_burn(); ds_burn = deepseek_daily_burn()
    cur = current_burn()  # 2026-12-16 D-10：主口径（当前速率）；burn=7 天均值（副）
    days_left = (VACATION_END - datetime.date.today()).days
    lines, level = [], 0
    lines.append(f"假期剩余 {days_left} 天（到 {VACATION_END}）")
    if cur: lines.append(f"**当前速率 ¥{cur}/天（最近 2 个大额日日均）→ 主口径/告警/跑道**")
    if burn: lines.append(f"参考：7 天均值 ¥{burn}/天（把低耗日也平均进来 → 会高估跑道）")
    if ds_burn: lines.append(f"DeepSeek 近 7 天日均 ¥{ds_burn}/天 → 余额约 {ds/burn:.0f} 天" if False else f"DeepSeek 近 7 天日均 ¥{ds_burn}/天（单列）")
    checks = []
    if ds is not None:
        checks.append(("DeepSeek", ds, 963.72, "CNY"))
    if ls is not None:
        checks.append(("LinSeek", ls, 68.20, "USD"))
    for name, bal, start, unit in checks:
        pct = bal / start * 100 if start else 0
        _rate = cur or burn
        runway = f"，约 {bal/_rate:.1f} 天（当前速率）" if (_rate and unit == "CNY") else ""
        lines.append(f"{name}: {bal:.2f} {unit}（{pct:.0f}% of 假期起点{runway}）")
        if pct < 5: level = max(level, 3)
        elif pct < 20: level = max(level, 2)
    print("\n".join(lines))
    if level >= 2 and not a.dry_run:
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                        "--level", "urgent" if level == 3 else "normal",
                        "--title", "假期余额告警" if level == 3 else "假期余额偏低",
                        "--body", "\n".join(lines)], capture_output=True, timeout=120)
    return 0 if level == 0 else level

if __name__ == "__main__":
    sys.exit(main())
