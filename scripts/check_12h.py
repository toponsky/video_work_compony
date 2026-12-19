#!/usr/bin/env python3
"""12h 判点：拉中台 /api/company，按近 7 日同类型基线判「正常/异常」，追加台账。

用法：
  python3 scripts/check_12h.py --slugs 20261216-news-sppi,20261216-insight-sweater
  python3 scripts/check_12h.py --recent 14      # 自动取 14 小时内发布、且已过 12h 的条目
  python3 scripts/check_12h.py --slugs ... --dry # 只打印不写台账

判异常口径（可在 COMPANY_12H_THRESHOLDS 里改）：
  低播放:     views < 0.6 × 近7日同类型中位
  高完播低播放: completion ≥ 1.2×中位 且 views < 0.8×中位
  低 AVG:     avg_view_s < 0.6 × 近7日同类型中位
"""
import argparse, datetime, json, os, re, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080"
LEDGER = os.path.join(ROOT, "state", "12h-checks.md")
VIEWS_LOG = os.path.join(ROOT, "state", "views-12h.log")


def snap_status():
    """返回最近一次 views-12h 快照状态：UNVERIFIED_SPH_DOWN / OK / unknown（P-11：未采到 ≠ 0 播放）"""
    try:
        lines = [l for l in open(VIEWS_LOG, encoding="utf-8").read().splitlines() if l.strip()]
        last = lines[-1] if lines else ""
        if "UNVERIFIED_SPH_DOWN" in last:
            return "UNVERIFIED_SPH_DOWN", last
        if "snapped=0" in last and "NO_NEW" in last:
            return "NO_NEW", last
        return "OK", last
    except Exception:
        return "unknown", ""


def family(t):
    """把 c19/c29 这类变体归回主类型（comedy/insight/drama/mv），保证近 7 日基线有样本。"""
    t = t or ""
    if re.match(r"^c\d+$", t):
        return "comedy"
    if re.match(r"^i\d+$", t):
        return "insight"
    if re.match(r"^b\d+$", t):
        return "drama"
    if t.startswith("day"):
        return "drama"
    if re.match(r"^mv", t):
        return "mv"
    return t


DATA_JSON = os.path.expanduser("~/Documents/deepseek-harness/default-workspace/video-stats/data/channels.json")


def data_age_h():
    """全局采集新鲜度（小时）：以 Pi /api/runs 里最新一条 channels 采集的 run_at 为准。
    不再读本地 video-stats/data/channels.json —— 那条路径只有 collect_video_stats.sh 走，
    sph_stats_api → import_sph_api 的 05:10 明细采集直接写 Pi DB，不会更新本地文件。"""
    try:
        d = get("/api/runs?limit=30")
        rows = [r for r in (d if isinstance(d, list) else d.get("items", [])) if r.get("platform_id") == "channels"]
        if not rows:
            return None
        ages = []
        t = max(datetime.datetime.fromisoformat(str(r.get("run_at")).replace("Z", "+00:00")) for r in rows if r.get("run_at"))
        ages.append((datetime.datetime.now(datetime.timezone.utc) - t).total_seconds() / 3600)
        # sph_stats_api → import_sph_api → sync_company 这条路径不写 collect_runs，只更新 company.updated_at
        try:
            comp = get("/api/company")
            ts = [datetime.datetime.fromisoformat(str(i.get("updated_at")).replace("Z", "+00:00"))
                  for i in comp.get("items", []) if i.get("updated_at")]
            if ts:
                ages.append((datetime.datetime.now(datetime.timezone.utc) - max(ts)).total_seconds() / 3600)
        except Exception:
            pass
        return round(min(ages), 1)
    except Exception:
        return None


def get(path):
    with urllib.request.urlopen(PI + path, timeout=15) as r:
        return json.load(r)


def median(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def fmt_time(iso):
    try:
        t = datetime.datetime.fromisoformat(iso)
        return t.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        return str(iso)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slugs", default="", help="逗号分隔的 slug 或 slug 片段")
    ap.add_argument("--recent", type=int, default=0, help="自动选 N 小时内发布且已过 12h 的条目")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    d = get("/api/company")
    items = d.get("items", [])
    now = datetime.datetime.now(datetime.timezone.utc)

    def pub_dt(it):
        try:
            return datetime.datetime.fromisoformat(it.get("published_at", ""))
        except Exception:
            return None

    targets = []
    if a.slugs:
        keys = [s.strip() for s in a.slugs.split(",") if s.strip()]
        for it in items:
            if any(k in (it.get("slug") or "") for k in keys):
                targets.append(it)
    elif a.recent:
        for it in items:
            t = pub_dt(it)
            if t and 12 <= (now - t).total_seconds() / 3600 <= a.recent:
                targets.append(it)

    if not targets:
        print("没有匹配的条目")
        return 0

    age_h = data_age_h()
    out_lines = [f"\n## {now.astimezone().strftime('%Y-%m-%d %H:%M %Z')} 12h 判点"]
    abnormal = 0
    for it in targets:
        day = (it.get("published_at") or "")[:10]
        t = pub_dt(it)
        age = round((now - t).total_seconds() / 3600, 1) if t else None
        ptype = it.get("type")
        # 近 7 日同类型基线（不含本条）
        base = []
        for o in items:
            if o is it or family(o.get("type")) != family(ptype):
                continue
            od = (o.get("published_at") or "")[:10]
            if od < day:
                try:
                    delta = (datetime.date.fromisoformat(day) - datetime.date.fromisoformat(od)).days
                except Exception:
                    continue
                if 0 < delta <= 7 and o.get("views"):
                    base.append(o)
        mv = median([o.get("views") for o in base])
        mc = median([o.get("completion_rate") for o in base if o.get("completion_rate") is not None])
        ma = median([o.get("avg_view_s") for o in base if o.get("avg_view_s") is not None])
        v = it.get("views")
        c = it.get("completion_rate")
        av = it.get("avg_view_s")
        # 2026-12-18 CFO D-01⑤①：**数据过期门禁**（item.updated_at > 2h 前 → 未核，不判正常/异常）
        _age_h = None
        try:
            _ud = datetime.datetime.fromisoformat(str(it.get("updated_at") or "").replace("Z", "+00:00"))
            if _ud.tzinfo is not None:
                _ud = _ud.astimezone().replace(tzinfo=None)
            _age_h = (now.replace(tzinfo=None) - _ud).total_seconds() / 3600.0
        except Exception:
            pass

        flags = []
        if mv and v is not None and v < 0.6 * mv:
            flags.append("低播放")
        if mv and mc and c is not None and c >= 1.2 * mc and (v is None or v < 0.8 * mv):
            flags.append("高完播低播放")
        if ma and av is not None and av < 0.6 * ma:
            flags.append("低 AVG")
        if c is None or av is None:
            flags.append("完播/AVG 未采到")

        snap, snap_line = snap_status()
        # 数据已采到（有播放+完播）就当本轮快照 OK，不再看 views-12h.log 的历史行
        if (v or 0) > 0 and c is not None:
            snap = "OK"
        # P-11（2026-12-17 审查部）：区分 未采到（0 占位）/ 已采到且=0（真 0）/ 正常
        not_collected = (v in (0, None)) and snap == "UNVERIFIED_SPH_DOWN"
        if not_collected:
            flags.append("未核（数据缺：UNVERIFIED_SPH_DOWN）")
        elif v in (0, None):
            flags.append("数据缺失/无基线，不可判定")
        bad = [x for x in flags if x not in ("完播/AVG 未采到", "数据缺失/无基线，不可判定", "未核（数据缺：UNVERIFIED_SPH_DOWN）")]
        if not_collected:
            verdict = "未核（数据缺：UNVERIFIED_SPH_DOWN；sph 300342 未采到，0 为占位）"
        elif v == 0 and base:
            verdict = "异常: 真 0 播放（已采到且=0，需复看内容+发布）"
        elif v in (0, None) or not base:
            verdict = "不可判定（数据缺失/无同类基线）"
        elif bad:
            verdict = "异常: " + "、".join(bad)
        else:
            verdict = "正常"
        if "完播/AVG 未采到" in flags:
            verdict += "（完播/AVG 未采到）"
        # 2026-12-19 01:47 修（审查部报）：**过期字段随 fresh 行更新**——逐条用 item.updated_at（_age_h），
        # 只有 item 无 updated_at 时才回退全局 data_age_h（原全局值会在新采集后仍把行判过期）
        _age_use = _age_h if _age_h is not None else age_h
        # 2026-12-19 01:55 R&D 提醒：**无法核新鲜度 → fail-closed 未核**（缺 updated_at 且 data_age_h 取不到不再放行）
        _fresh = (_age_use is not None) and not (_age_use > 2) and snap != "UNVERIFIED_SPH_DOWN"
        if _age_use is None:
            verdict = "未核（无法核新鲜度：item.updated_at 与 data_age 均取不到；不能据此判正常/异常）"
        elif _age_use > 2:
            verdict = f"未核（数据过期 {round(_age_use, 1)}h，本轮没采到新数；不能据此判正常/异常）"
        # 2026-12-19 R&D 修（P-16 测试发现）：**异常按最终 verdict 记账**——未核覆盖（过期/无法核新鲜度）之后才计，
        # 否则低播放+过期条目行文=未核却仍计入「异常 N 条」（原 L206-207 在覆盖之前）
        if verdict.startswith("异常"):
            abnormal += 1
        line = (
            f"- {it.get('title')}（{it.get('slug')} / {ptype} / 发布 {fmt_time(it.get('published_at'))} / {age}h）"
            f"：播放 {v}，完播率 {c if c is None else round(c, 4)}，AVG {'None' if av is None else round(av, 1)}s，"
            f"点赞 {it.get('likes')}，评论 {it.get('comments')}，转发 {it.get('shares')}；"
            f"基线（近7日{ptype}, n={len(base)}）中位：播放 {mv}，完播 {None if mc is None else round(mc, 4)}，AVG {None if ma is None else round(ma, 1)}s"
            f" → {verdict}  [snap={snap}]｜data_ok={'true' if _fresh else 'false'}｜reason={snap}｜match=title"
        )
        print(line)
        out_lines.append(line + ("  " + "、".join(flags) if flags else ""))

    print(f"\n本轮 {len(targets)} 条，异常 {abnormal} 条")
    if not a.dry:
        os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write("\n".join(out_lines) + f"\n\n本轮 {len(targets)} 条，异常 {abnormal} 条\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
