#!/usr/bin/env python3
"""月度预算闸。

口径来源：state/policy.yaml 的 budget 段
- 生效上限 = budget.effective_cap_cny（缺省 = monthly_cap_cny + approved_overspend_cny）
  （Owner 2026-12-04 定 500，2026-12-07 调回章程默认 1000；2026-12-11 批准 12 月超支 57 → 实际 1057。
   2026-12-12 standup 已指出「budget_guard 只读 1000」是缺口，本条修为读生效上限。）
- budget.exclude 里的分类（power / network）不计
- 假期模式（D-20261213-09，2026-12-14 → 2027-01-04）：
  budget.vacation_mode.enabled 且今天在 from~to 内时，**月度上限暂停**，硬顶=各平台现有余额。
  此时本脚本不再报「超月度上限」，改报「各平台余额跑道」（D-20261213-09 §5 / D-20261213-10）；
  余额 <20% 发提醒、<5% 发 urgent，绝不透支。

预测口径（2026-12-07 修正）：
起因 —— 12-04 用「4 天线性外推」报出 2030 元，其中 164.34 元是 12-02 的一次性
漫剧对照，却被当成每天都会发生的成本，外推了 28 天。实际月化约 900 元。

现在的算法：
1. 单笔 ≥ ONE_OFF_CNY 的支出按「一次性」处理：计入已花，但不参与日耗、不外推
2. 日耗 = 已过完整日（不含今天）每日现金合计的中位数，最多回看 14 天
3. 剩余天数 = 当月天数 - 今天（旧版把今天重复算了一天，多出 ~3%）
4. 预测 = 已花 + 日耗 × 剩余天数

告警去重（state/budget_guard.json）：
- 本月第一次越线必报
- 越线后预测再涨 > 20% 才补报一次/天
- 预测回落到上限以内就重置，下次越线重新报
- 不因「已经超了」每天重复发同一封信

用法：
  python3 scripts/budget_guard.py                     # 正常检查，可能发通知
  python3 scripts/budget_guard.py --dry-run           # 只算不发、不写状态
  python3 scripts/budget_guard.py --cap 300 --dry-run # 临时换上限做推演
  python3 scripts/budget_guard.py --today 2026-12-13 --dry-run  # 用指定日期推演（只配合 dry-run）
  python3 scripts/budget_guard.py --dry-run --no-balance        # 推演时不查平台余额（快）
"""
import argparse, calendar, datetime, importlib.util, json, os, statistics, subprocess, sys, urllib.request

API = "http://192.168.178.132:8080"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY = os.path.join(ROOT, "state", "policy.yaml")
STATE = os.environ.get("BUDGET_STATE_PATH") or os.path.join(ROOT, "state", "budget_guard.json")
VACATION_SCRIPT = os.path.join(ROOT, "scripts", "budget_vacation.py")
DEFAULT_CAP, DEFAULT_EXCLUDE = 1000.0, {"power", "network"}
ONE_OFF_CNY = 50.0     # 单笔 ≥ 这个数视为一次性支出
LOOKBACK_DAYS = 14


def get(path):
    with urllib.request.urlopen(API + path, timeout=20) as r:
        return json.load(r)


def load_policy():
    """返回 (cap, exclude, vacation)。cap 优先用 effective_cap_cny（含已批超支）。读不到就用默认值并大声提示。"""
    try:
        import yaml
        d = (yaml.safe_load(open(POLICY, encoding="utf-8")) or {}).get("budget") or {}
        base = float(d.get("monthly_cap_cny", DEFAULT_CAP))
        extra = float(d.get("approved_overspend_cny") or 0)
        cap = float(d.get("effective_cap_cny", base + extra))
        excl = set(d.get("exclude") or DEFAULT_EXCLUDE)
        vac = d.get("vacation_mode") or {}
        return cap, excl, vac
    except Exception as e:
        print(f"[warn] 读 {POLICY} 失败（{e}），用默认上限 {DEFAULT_CAP:.0f} 元")
        return DEFAULT_CAP, set(DEFAULT_EXCLUDE), {}


def _as_date(v):
    try:
        return datetime.date.fromisoformat(str(v)[:10])
    except Exception:
        return None


def vacation_state(vac, today):
    """返回 (whether active, from, to, note)。enabled 且 today 在 [from, to] 内才算假期模式。"""
    if not vac or not vac.get("enabled"):
        return False, None, None, ""
    frm, to = _as_date(vac.get("from")), _as_date(vac.get("to"))
    active = bool(frm and to and frm <= today <= to)
    return active, frm, to, str(vac.get("note") or "")


def load_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {}


def save_state(s):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(s, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def notify(level, title, body):
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                    "--level", level, "--title", title, "--body", body], timeout=300)


def _vacation_module():
    """复用 budget_vacation.py 的余额/日耗读取（同一口径，不重复实现）。"""
    spec = importlib.util.spec_from_file_location("budget_vacation", VACATION_SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def vacation_report(vac_from, vac_to, today, spent, rate, todays, one_offs, fetch_balance=True):
    """假期口径：月度上限暂停，报平台余额跑道。返回 (lines, level)，level 0/2/3。"""
    days_left = (vac_to - today).days
    lines = [f"假期模式 {vac_from}→{vac_to}（月度上限已暂停，硬顶=平台余额；D-20261213-09）",
             f"本月已花 {spent:.2f} 元（假期期间不按月度上限报警）",
             f"今日 {todays:.2f} 元，日耗中位数 {rate:.1f} 元/天",
             f"假期剩余 {days_left} 天（到 {vac_to}）"]
    for d, cat, item, amt in one_offs:
        lines.append(f"一次性（不计入日耗）：{d} {amt:.2f} 元 {cat} · {item}")
    level = 0
    if not fetch_balance:
        lines.append("平台余额：本次未查（--no-balance）")
        return lines, level
    try:
        bv = _vacation_module()
        ds = bv.deepseek_balance()
        ls = bv.linseek_balance()
        burn = bv.daily_burn()
        try:
            cur = bv.current_burn()  # 2026-12-16 D-10：当前速率（最近 2 个大额日均）= 主口径
        except Exception:
            cur = None
    except Exception as e:
        lines.append(f"[warn] 平台余额读取失败（{e}）→ 请人工核 DeepSeek / LinSeek / RunningHub / rnote")
        return lines, level
    if cur:
        lines.append(f"**当前速率 ¥{cur}/天（最近 2 个大额日均）→ 主口径（告警/跑道）**")
    if burn:
        lines.append(f"近 7 天现金日均 ¥{burn}（副口径）")
    checks = []
    if ds is not None:
        checks.append(("DeepSeek", ds, 963.72, "CNY"))
    if ls is not None:
        checks.append(("LinSeek", ls, 68.20, "USD"))
    if not checks:
        lines.append("[warn] 两家余额都没读到 → 请人工核")
        return lines, level
    for name, bal, start, unit in checks:
        pct = bal / start * 100 if start else 0
        _rate = cur or burn
        if unit == "CNY" and _rate:
            runway = f"，约还能撑 {bal / _rate:.1f} 天" + (f"（7 天均值口径 {bal/burn:.0f} 天，参考）" if burn else "")
        else:
            runway = ""
        lines.append(f"{name}: {bal:.2f} {unit}（假期起点 {start} 的 {pct:.0f}%{runway}）")
        if pct < 5:
            level = 3
        elif pct < 20 and level < 3:
            level = 2
    lines.append("余额正常（均 ≥20%）" if level == 0 else
                 ("CRITICAL：有平台 <5%，停新线试产、只保现有 5 条线" if level == 3 else
                  "提醒：有平台 <20%，该充值了"))
    return lines, level


DEEPSEEK_CAP_DEFAULT = 15.0
DEEPSEEK_CAP_FROM = datetime.date(2026, 12, 19)   # 鸣总 2026-12-18 18:55：12-19 起生效
CAP_FLAG = os.path.join(ROOT, "state", "locks", "deepseek-cap.flag")
CAP_STATE = os.path.join(ROOT, "state", "deepseek-cap.json")


def deepseek_cap_gate(today, dry_run=False):
    """DeepSeek 日耗机器闸：当日 deepseek 类目合计 > cap → urgent + 写 flag；次日自动清。
    返回 (total, cap) 供输出。"""
    try:
        import yaml
        b = (yaml.safe_load(open(POLICY, encoding="utf-8")) or {}).get("budget") or {}
    except Exception:
        b = {}
    policy_cap = float(b.get("deepseek_daily_cap_cny") or DEEPSEEK_CAP_DEFAULT)
    cap = policy_cap
    cap_source = "policy"
    ov_cap = None
    # 临时降速 override（CFO 12-25 令：日 ≤10–15；只保 spec/审稿）——取 min(policy, override)
    # 2026-12-26 澄清：cap 回退 15 ≠ 读错 policy（policy 仍 30）；15 来自会计 12-25 10:30 设的
    # state/locks/deepseek-slowdown.json（cap_cny 15, until 2027-01-04）→ min(30,15)=15。flag 现记录两种上限与来源。
    ov = os.path.join(ROOT, "state", "locks", "deepseek-slowdown.json")
    if os.path.exists(ov):
        try:
            o = json.load(open(ov, encoding="utf-8"))
            c = float(o.get("cap_cny") or 0)
            if c > 0:
                ov_cap = c
                if c < cap:
                    cap = c
                    cap_source = "slowdown"
        except Exception:
            pass
    # 次日自动清（flag 里的 date 不是今天就清）
    if os.path.exists(CAP_FLAG):
        try:
            info = json.load(open(CAP_FLAG, encoding="utf-8"))
            fdate = info.get("date")
        except Exception:
            fdate = None
        if fdate and fdate != today.isoformat():
            if not dry_run:
                os.remove(CAP_FLAG)
            print(f"[deepseek-cap] 清掉旧 flag（{fdate}）")
    try:
        rows = get(f"/api/cost?from={today.isoformat()}&to={today.isoformat()}")["items"]
        total = round(sum(float(x.get("amount_cny") or 0) for x in rows
                          if not x.get("voided") and x.get("category") == "deepseek"), 2)
    except Exception as e:
        print(f"[deepseek-cap] 取数失败：{e}")
        return None, cap
    _src = f"policy ¥{policy_cap:.0f}" + (f" × slowdown ¥{ov_cap:.0f}（state/locks/deepseek-slowdown.json）" if ov_cap else "") + f"，cap 来源={cap_source}"
    print(f"[deepseek-cap] 今日 DeepSeek ¥{total:.2f} / 上限 ¥{cap:.0f}（{_src}；生效日 {DEEPSEEK_CAP_FROM}）")
    if cap <= 0 or today < DEEPSEEK_CAP_FROM:
        return total, cap
    if total <= cap:
        if os.path.exists(CAP_FLAG) and not dry_run:
            os.remove(CAP_FLAG)
        return total, cap
    if not dry_run:
        os.makedirs(os.path.dirname(CAP_FLAG), exist_ok=True)
        json.dump({"date": today.isoformat(), "deepseek_cny": total, "cap_cny": cap,
                   "policy_cap_cny": policy_cap, "override_cap_cny": ov_cap, "cap_source": cap_source},
                  open(CAP_FLAG, "w", encoding="utf-8"))
    st = {}
    try:
        st = json.load(open(CAP_STATE, encoding="utf-8"))
    except Exception:
        pass
    if st.get("alerted_day") != today.isoformat():
        if not dry_run:
            notify("urgent", f"DeepSeek 日耗超限 ¥{total:.2f} / 上限 ¥{cap:.0f}",
                   f"{today} deepseek ¥{total:.2f} 超过日上限 ¥{cap:.0f}（鸣总 2026-12-18 令）。"
                   f"已写 state/locks/deepseek-cap.flag：各会话停新增 pro/文本生产，次日自动清。"
                   f"请 CFO 评估是否停非必要对话/巡检。")
            json.dump({"alerted_day": today.isoformat(), "total": total}, open(CAP_STATE, "w", encoding="utf-8"))
        print(f"[deepseek-cap] 超限 → 写 flag + urgent（dry-run 未写）")
    else:
        print(f"[deepseek-cap] 超限（今日已告警，不重复发）")
    return total, cap


def deepseek_balance_gate(today, dry_run=False):
    """DeepSeek 余额阈值（CFO 2026-12-18 20:xx）：<200 normal 告 CFO+值班；<100 urgent 告鸣总+CFO。"""
    try:
        d = get("/api/balances")
        bal = None
        for it in d.get("items") or []:
            if it.get("service") == "deepseek":
                bal = float(it.get("balance"))
                break
    except Exception as e:
        print(f"[deepseek-bal] 取余额失败：{e}")
        return None
    if bal is None:
        return None
    level = "urgent" if bal < 100 else ("normal" if bal < 200 else None)
    print(f"[deepseek-bal] 余额 ¥{bal:.2f}" + (f" → {level} 告警" if level else "（正常）"))
    if not level:
        return bal
    st = {}
    try:
        st = json.load(open(CAP_STATE, encoding="utf-8"))
    except Exception:
        pass
    key = f"balance_{level}"
    if st.get(key) != today.isoformat():
        if not dry_run:
            title = (f"DeepSeek 余额仅 ¥{bal:.2f}（<100，urgent）" if level == "urgent"
                     else f"DeepSeek 余额 ¥{bal:.2f}（<200，提醒）")
            notify(level, title,
                   f"DeepSeek 余额 ¥{bal:.2f}（{today}）。阈值：<200 提醒 CFO+值班，<100 告鸣总+CFO。"
                   f"请评估充值/停非必要生产。")
            st[key] = today.isoformat()
            json.dump(st, open(CAP_STATE, "w", encoding="utf-8"))
        print(f"[deepseek-bal] 已发 {level}（dry-run 未发）")
    else:
        print(f"[deepseek-bal] 今日 {level} 已告警，不重复发")
    return bal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="只算不发、不写状态")
    ap.add_argument("--cap", type=float, help="临时覆盖上限（推演用）")
    ap.add_argument("--today", help="用指定日期推演（YYYY-MM-DD，仅配合 --dry-run）")
    ap.add_argument("--no-balance", action="store_true", help="假期模式下不查平台余额（快）")
    ap.add_argument("--deepseek-only", action="store_true", help="只跑 DeepSeek 日上限闸（>15 写 flag+urgent）")
    a = ap.parse_args()
    if a.today and not a.dry_run:
        ap.error("--today 只用于 --dry-run")

    today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
    ds_total, ds_cap = deepseek_cap_gate(today, dry_run=a.dry_run)
    deepseek_balance_gate(today, dry_run=a.dry_run)
    if a.deepseek_only:
        print(f"DeepSeek 今日 ¥{ds_total if ds_total is not None else '?'} / 上限 ¥{ds_cap:.0f}"
              f"（{'未生效，12-19 起' if today < DEEPSEEK_CAP_FROM else ('超限' if (ds_total or 0) > ds_cap else '正常')}）")
        return
    cap, exclude, vac = load_policy()
    if a.cap:
        cap = a.cap
    vac_active, vac_from, vac_to, _vac_note = vacation_state(vac, today)

    first = today.replace(day=1)
    days_in_month = calendar.monthrange(today.year, today.month)[1]

    rows = get(f"/api/cost?from={first.isoformat()}&to={today.isoformat()}")["items"]

    daily_all, large = {}, []
    for x in rows:
        if x.get("voided") or x.get("category") in exclude:
            continue
        day = x["day"][:10]
        amt = float(x["amount_cny"])
        daily_all[day] = daily_all.get(day, 0.0) + amt
        if amt >= ONE_OFF_CNY:
            large.append((day, x["category"], x.get("item", "")[:48], amt))

    # 大额单笔默认当一次性；但如果超过 2 个不同日子都有大额，说明它是日常节奏的一部分，
    # 再当一次性就会把预测压得过低（例如以后每天买一批火山）。
    big_days = {x[0] for x in large}
    # 连续 2 天都有大额 → 新常态，不进一次性（CFO 2026-12-16 口径）
    consec = False
    for d0 in big_days:
        try:
            nxt = (datetime.date.fromisoformat(d0) + datetime.timedelta(days=1)).isoformat()
        except Exception:
            continue
        if nxt in big_days:
            consec = True; break
    if len(big_days) >= 3 or consec:
        by_day, one_offs = daily_all, []
        large_note = [x for x in large]
    else:
        one_offs = large
        large_note = []
        by_day = {}
        for day, total in daily_all.items():
            by_day[day] = total - sum(x[3] for x in large if x[0] == day)
    spent = round(sum(daily_all.values()), 2)

    # 日耗：只看已过完整日；今天还没跑完，不参与中位数
    done_days = [first + datetime.timedelta(days=i)
                 for i in range((today - first).days)][-LOOKBACK_DAYS:]
    rates = [by_day.get(d.isoformat(), 0.0) for d in done_days]
    rate = statistics.median(rates) if rates else by_day.get(today.isoformat(), 0.0)
    todays = round(by_day.get(today.isoformat(), 0.0), 2)

    # ---- 假期模式：月度上限暂停，改报余额跑道 ----
    if vac_active:
        lines, level = vacation_report(vac_from, vac_to, today, spent, rate, todays, one_offs,
                                       fetch_balance=not a.no_balance)
        print("\n".join(lines))
        if not a.dry_run:
            st = load_state()
            month = today.strftime("%Y-%m")
            if st.get("month") != month:
                st = {"month": month}
            st.update({"level": "vacation", "last_checked": today.isoformat(),
                       "reason": "假期模式：月度上限暂停，改报余额跑道（D-20261213-09）"})
            save_state(st)
            if level == 3:
                notify("urgent", "假期余额告警（<5%）", "\n".join(lines))
            elif level == 2:
                notify("normal", "假期余额偏低（<20%）", "\n".join(lines))
        return

    # ---- 正常口径：月度上限 ----
    proj = round(spent + rate * (days_in_month - today.day), 2)
    daily_cap = cap / days_in_month

    issues = []
    if todays > daily_cap * 1.5:
        issues.append(f"今日 {todays:.2f} 元，超过日均上限 {daily_cap:.1f} 元的 1.5 倍")
    if proj > cap:
        issues.append(f"月度预测 {proj:.0f} 元，超出上限 {cap:.0f} 元 {proj - cap:.0f} 元")

    print(f"本月已花 {spent:.2f} / {cap:.0f} 元（日耗中位数 {rate:.1f}），"
          f"预测月底 {proj:.0f} 元，今日 {todays:.2f}")
    for d, cat, item, amt in one_offs:
        print(f"  一次性（不计入日耗）：{d} {amt:.2f} 元 {cat} · {item}")
    for d, cat, item, amt in large_note:
        print(f"  大额单笔（≥3 天都有，已计入日耗）：{d} {amt:.2f} 元 {cat} · {item}")

    if not issues:
        if not a.dry_run:
            st = load_state()
            if st.get("level") in ("alert", "vacation"):
                st["level"] = "ok"
                save_state(st)
        print("预算正常")
        return

    # ---- 去重：同一封信不在一个月里天天发 ----
    st = load_state()
    month = today.strftime("%Y-%m")
    if st.get("month") != month:
        st = {"month": month}
    should_send = True
    reason = "本月首次越线"
    if st.get("level") == "alert":
        last_proj = float(st.get("last_proj", 0))
        last_sent = st.get("last_sent", "")
        if proj <= last_proj * 1.2:
            should_send = False
        elif last_sent == today.isoformat():
            should_send = False
        else:
            reason = f"预测较上次报警（{last_proj:.0f} 元）上涨超过 20%"

    if not should_send:
        print(f"已超上限，但预测未明显恶化（上次报警 {st.get('last_proj', '?')} 元），本次不重复发信")
        return

    body = "\n".join(issues) + "\n\n明细（不含电费网费）：\n" + \
        "\n".join(f"  {k}: {v:.2f}" for k, v in sorted(by_day.items()))
    if one_offs:
        body += "\n\n一次性支出（已计入已花，未外推）：\n" + \
            "\n".join(f"  {d}: {amt:.2f} 元 {cat} · {item}" for d, cat, item, amt in one_offs)
    body += f"\n\n口径：日耗取已过完整日中位数（{rate:.1f} 元/天），剩余 {days_in_month - today.day} 天；" \
            f"上限 {cap:.0f} 元 = 月上限 + 已批超支，来自 state/policy.yaml。"

    subject = f"【视频翻拍公司】日预算报警：本月已花 {spent:.0f}/{cap:.0f} 元，预测月底 {proj:.0f} 元"
    if a.dry_run:
        print(f"[dry-run] 会发通知（{reason}）：{subject}")
        return

    notify("urgent" if "成本" in subject else "normal", subject, body)
    st.update({"level": "alert", "last_sent": today.isoformat(),
               "last_proj": proj, "reason": reason})
    save_state(st)
    print(f"已发预算告警（{reason}）")


if __name__ == "__main__":
    main()
