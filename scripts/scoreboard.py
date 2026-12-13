#!/usr/bin/env python3
"""每日/每周记分卡（D-20261213-11 奖惩机制）。

口径（五项，成对使用，禁止单指标）：
  有效产出 25%  过闸率 25%  发布成功率 20%  完播率 20%  违规 -10%/次
奖励 = 资源（卡时/预算/自选题权），不是钱；惩罚上限 = 停自主选题 + 降卡时。

用法：
  python3 scripts/scoreboard.py                 # 算今天
  python3 scripts/scoreboard.py --day 2026-12-12
  python3 scripts/scoreboard.py --week          # 算本周（周一至今）
输出：state/scoreboard.json（本地）+ POST /api/scoreboard（中台，失败不阻塞）
"""
import argparse, datetime, glob, json, os, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "http://192.168.178.132:8080"
LINES = {"comedy": "搞笑", "dance": "跳舞", "insight": "生活真相", "news": "新闻", "mv": "MV", "drama": "3D漫剧"}
PENALTY_FILE = os.path.join(ROOT, "state", "penalties.json")

def get(url, timeout=20):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")

def spec_type(slug):
    for p in glob.glob(os.path.join(ROOT, "content", "*", f"{slug}.json")):
        try:
            return (json.load(open(p, encoding="utf-8")).get("type") or "").lower()
        except Exception:
            pass
    return ""

def qc_ok(slug):
    p = os.path.join(ROOT, "content", "output", slug, "qc.json")
    if not os.path.exists(p): return None
    try:
        d = json.load(open(p, encoding="utf-8"))
        return not d.get("fails")
    except Exception:
        return None

def penalties(day):
    """返回 [(line, reason, points)]；points 缺省 10"""
    try:
        d = json.load(open(PENALTY_FILE, encoding="utf-8"))
        return [(x.get("line"), x.get("reason"), float(x.get("points", 10)))
                for x in d if x.get("day") == day]
    except Exception:
        return []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day"); ap.add_argument("--week", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    today = datetime.date.today()
    if a.week:
        start = today - datetime.timedelta(days=today.weekday()); end = today; label = f"周 {start}~{end}"
        days = [(start + datetime.timedelta(days=i)).isoformat() for i in range((end - start).days + 1)]
    else:
        day = a.day or today.isoformat(); days = [day]; label = day

    items = []
    try:
        d = get(f"{API}/api/company")
        items = [i for i in d.get("items") or [] if i.get("day") in days]
    except Exception as e:
        print(f"API_ERR {e}")

    agg = {}
    for it in items:
        slug = it.get("slug") or ""
        line = LINES.get(spec_type(slug), "其他")
        s = agg.setdefault(line, {"produced": 0, "passed": 0, "checked": 0,
                                  "published": 0, "platform_full": 0, "comp_sum": 0.0, "comp_n": 0})
        s["produced"] += 1
        q = qc_ok(slug)
        if q is not None:
            s["checked"] += 1; s["passed"] += 1 if q else 0
        if it.get("status") == "published":
            s["published"] += 1
            plats = it.get("platforms") or []
            if isinstance(plats, str):          # 中台 platforms 可能是 JSON 字符串
                try: plats = json.loads(plats)
                except Exception: plats = []
            if {"sph", "douyin", "xhs"} <= set(plats): s["platform_full"] += 1
            if it.get("completion_rate"):
                s["comp_sum"] += float(it["completion_rate"]); s["comp_n"] += 1

    pen, pen_points = {}, {}
    for line, reason, pts in penalties(days[0] if len(days) == 1 else days[-1]):
        k = line or "其他"
        pen.setdefault(k, []).append(reason)
        pen_points[k] = pen_points.get(k, 0.0) + pts

    rows = []
    for line, s in agg.items():
        score = 0.0
        score += 25 * min(1.0, s["produced"] / 2)
        score += 25 * (s["passed"] / s["checked"]) if s["checked"] else 0
        score += 20 * (s["platform_full"] / s["published"]) if s["published"] else 0
        avg_comp = (s["comp_sum"] / s["comp_n"]) if s["comp_n"] else 0
        score += 20 * min(1.0, avg_comp / 0.5)
        score -= pen_points.get(line, 0.0)
        rows.append({"line": line, "score": round(max(0, score), 1),
                     "produced": s["produced"], "passed": s["passed"], "checked": s["checked"],
                     "published": s["published"], "platform_full": s["platform_full"],
                     "avg_completion": round(avg_comp, 3), "penalties": pen.get(line, [])})
    if pen_points.get("CFO"):
        rows.append({"line": "CFO", "score": round(max(0, 100 - pen_points["CFO"]), 1),
                     "produced": None, "passed": None, "checked": None, "published": None,
                     "platform_full": None, "avg_completion": None,
                     "penalties": pen.get("CFO", [])})
    rows.sort(key=lambda r: -r["score"])
    for i, r in enumerate(rows, 1):
        r["rank"] = i
        if i == 1: r["reward"] = "下周优先卡时 + 图片额度+30% + 可自选题"
        elif i == 2: r["reward"] = "卡时次优先 + 额度+15%"
        else: r["reward"] = "—"
        if i == len(rows) and len(rows) > 1: r["penalty"] = "下周卡时段排最后"
        if r["penalties"]: r["penalty"] = (r.get("penalty") or "") + "；违规：" + "、".join(r["penalties"])

    out = {"label": label, "days": days, "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "rule": "产出25/过闸25/发布20/完播20/违规-10；奖励=资源，惩罚上限=停自选题+降卡时",
           "rows": rows}
    os.makedirs(os.path.join(ROOT, "state"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "state", "scoreboard.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if not a.dry_run:
        try:
            req = urllib.request.Request(API + "/api/scoreboard",
                                         data=json.dumps(out, ensure_ascii=False).encode(),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as r:
                print("POST /api/scoreboard →", r.status)
        except Exception as e:
            print(f"POST 失败（中台接口未就绪，不影响本地）：{str(e)[:100]}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
