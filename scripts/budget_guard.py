#!/usr/bin/env python3
"""月度预算闸。

口径来源：state/policy.yaml 的 budget.monthly_cap_cny / budget.exclude
（Owner 2026-12-04 定 500，2026-12-07 调回章程默认 1000；不要再写死在脚本里）。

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
  python3 scripts/budget_guard.py              # 正常检查，可能发邮件
  python3 scripts/budget_guard.py --dry-run    # 只算不发、不写状态
  python3 scripts/budget_guard.py --cap 300 --dry-run   # 临时换上限做推演
"""
import argparse, calendar, datetime, json, os, statistics, subprocess, sys, urllib.request

API = "http://192.168.178.132:8080"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY = os.path.join(ROOT, "state", "policy.yaml")
STATE = os.environ.get("BUDGET_STATE_PATH") or os.path.join(ROOT, "state", "budget_guard.json")
DEFAULT_CAP, DEFAULT_EXCLUDE = 1000.0, {"power", "network"}
ONE_OFF_CNY = 50.0     # 单笔 ≥ 这个数视为一次性支出
LOOKBACK_DAYS = 14


def get(path):
    with urllib.request.urlopen(API + path, timeout=20) as r:
        return json.load(r)


def load_policy():
    """返回 (cap, exclude)。读不到就用章程默认值，并大声提示。"""
    try:
        import yaml
        d = (yaml.safe_load(open(POLICY, encoding="utf-8")) or {}).get("budget") or {}
        cap = float(d.get("monthly_cap_cny", DEFAULT_CAP))
        excl = set(d.get("exclude") or DEFAULT_EXCLUDE)
        return cap, excl
    except Exception as e:
        print(f"[warn] 读 {POLICY} 失败（{e}），用默认上限 {DEFAULT_CAP:.0f} 元")
        return DEFAULT_CAP, set(DEFAULT_EXCLUDE)


def load_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {}


def save_state(s):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(s, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def send_email(subject, body):
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "notify_email.py"),
                    "--subject", subject, "--body", body], timeout=120)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="只算不发、不写状态")
    ap.add_argument("--cap", type=float, help="临时覆盖上限（推演用）")
    a = ap.parse_args()

    cap, exclude = load_policy()
    if a.cap:
        cap = a.cap

    today = datetime.date.today()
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
    if len(big_days) >= 3:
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
    left = days_in_month - today.day          # 今天之后还剩几天
    proj = round(spent + rate * left, 2)
    todays = round(by_day.get(today.isoformat(), 0.0), 2)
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
            if st.get("level") == "alert":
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
    body += f"\n\n口径：日耗取已过完整日中位数（{rate:.1f} 元/天），剩余 {left} 天；" \
            f"上限来自 state/policy.yaml。"

    subject = f"【视频翻拍公司】日预算报警：本月已花 {spent:.0f}/{cap:.0f} 元，预测月底 {proj:.0f} 元"
    if a.dry_run:
        print(f"[dry-run] 会发邮件（{reason}）：{subject}")
        return

    send_email(subject, body)
    st.update({"level": "alert", "last_sent": today.isoformat(),
               "last_proj": proj, "reason": reason})
    save_state(st)
    print(f"已发预算告警邮件（{reason}）")


if __name__ == "__main__":
    main()
