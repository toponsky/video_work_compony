#!/usr/bin/env python3
"""每日数据拉取：Pi 中台 → reviews/data-YYYY-MM-DD.md"""
import json, urllib.request, os, datetime, sys

PI = "http://192.168.178.132:8080"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "reviews")

def get(path):
    try:
        with urllib.request.urlopen(PI + path, timeout=15) as r:
            return json.load(r)
    except Exception as e:
        return {"error": str(e)}

def hours_since(ts):
    """把 ISO 时间串换成「距今几小时」，解析不了就返回 None。"""
    if not ts:
        return None
    try:
        t = datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except Exception:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=datetime.timezone.utc)
    return (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds() / 3600.0


def main():
    today = datetime.date.today().isoformat()
    out_override = None
    if "--out" in sys.argv:
        out_override = sys.argv[sys.argv.index("--out") + 1]
    os.makedirs(OUT, exist_ok=True)
    ov = get("/api/overview")
    pl = get("/api/pulse")

    lines = [f"# 数据日报 {today}", ""]
    lines.append("## 自有账号")
    if "platforms" in ov:
        lines.append("| 平台 | 账号 | 粉丝 | 视频数 | 备注 |")
        lines.append("|---|---|---|---|---|")
        for p in ov["platforms"]:
            n = len(p.get("videos") or [])
            lines.append(f"| {p.get('label')} | {p.get('account','-')} | {p.get('followers',0)} | {n} | {p.get('status','')} |")
        vs = ov.get("topVideos") or []
        if vs:
            lines.append("")
            lines.append("## 自有高播放")
            lines.append("| 标题 | 播放 | 点赞 | 时长 |")
            lines.append("|---|---|---|---|")
            for v in vs[:8]:
                lines.append(f"| {str(v.get('title',''))[:28]} | {v.get('views',0)} | {v.get('likes',0)} | {v.get('duration_s','-')} |")
    else:
        lines.append(f"取数失败：{ov.get('error')}")

    # ── 数据时效（2026-11-24 新增：采集 05:00 一次、发布 09:00–21:00，报告必须写明数据是哪一刻的）──
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    bj = now_utc + datetime.timedelta(hours=8)
    lines += ["", "## 数据时效"]
    lines.append(f"- 报告生成：{now_utc:%Y-%m-%d %H:%M} UTC｜北京时间 {bj:%Y-%m-%d %H:%M}")
    stale = []
    for p in ov.get("platforms") or []:
        h = hours_since(p.get("updated_at"))
        if h is None:
            lines.append(f"- {p.get('label')}：无采集时间戳")
            continue
        flag = "⚠ 过期" if h > 6 else "ok"
        if h > 6:
            stale.append(f"{p.get('label')} {h:.1f}h")
        lines.append(f"- {p.get('label')}：采集于 {str(p.get('updated_at'))[:19]}（{h:.1f} 小时前）{flag}")
    if stale:
        lines.append(f"- **警告：{('、'.join(stale))} 超过 6 小时未更新 → 本报告所有播放数只代表该时刻的快照，不是实时值，不能拿来做「条与条之间差多少」的结论。**")

    # ── 今日发布进度（队列 + 中台登记对账）──
    pb = get("/api/publish")
    lines += ["", "## 今日发布"]
    d0 = next((x for x in (pb.get("days") or []) if x.get("day") == today), None) if "days" in pb else None
    if d0:
        lines.append(f"- 中台登记：今日 {d0.get('total', 0)} 条（成功 {d0.get('ok', 0)} / 失败 {d0.get('bad', 0)}）")
        for pid, s in (d0.get("platforms") or {}).items():
            lines.append(f"  - {pid}：n={s.get('n')} ok={s.get('ok')} bad={s.get('bad')} pending={s.get('pending')}")
    else:
        lines.append("- 中台登记：今日无发布记录")
    qp = os.path.join(ROOT, "content", "queue", f"{today}.json")
    if os.path.exists(qp):
        q = json.load(open(qp, encoding="utf-8"))
        items = q.get("items") or []
        done = sum(1 for x in items if x.get("status") == "published")
        fail = sum(1 for x in items if x.get("status") == "failed")
        lines.append(f"- 队列 `content/queue/{today}.json`（{q.get('platform')}）：{len(items)} 条｜已发 {done}｜失败 {fail}｜待发 {len(items) - done - fail}")
        for x in items:
            lines.append(f"  - slot{x.get('slot')} {x.get('status')} {x.get('title')}")
    else:
        lines.append(f"- 队列：今日无排期文件（`content/queue/{today}.json`）→ 今日应发 0 条")

    lines += ["", "## 市场榜（结构对标）"]
    if "keywords" in pl:
        for k in pl["keywords"]:
            for p in k.get("platforms", []):
                it = (p.get("items") or [])
                if not it:
                    continue
                top = it[0]
                lines.append(f"- {k['keyword']} / {p['label']}：Top1「{str(top.get('title',''))[:20]}」{top.get('duration_s',0)}s 点赞 {top.get('likes',0)}")
        b = pl.get("brief") or {}
        if b.get("target_seconds"):
            lines.append(f"- 今日建议时长：{b.get('target_seconds')}（依据：{b.get('target_source','-')}）")
    else:
        lines.append(f"取数失败：{pl.get('error')}")

    lines += ["", "## 今日可试", "- （待填：一条具体动作）", "", "## 对审查标准的提示", "- 样本不足 5 条时不做权重调整（见 company/07-data-loop.md）", ""]
    path = out_override or os.path.join(OUT, f"data-{today}.md")
    open(path, "w", encoding="utf-8").write("\n".join(lines))
    print(path)

if __name__ == "__main__":
    main()
