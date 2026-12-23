#!/usr/bin/env python3
"""视频号后台条数 vs 中台条数 每日自动核对（CFO 2026-12-14 P0）。

背景：12-13 水壶、12-13 c17/v10、12-14 入籍，三次都是「后台比中台多出一条」，
中台显示正常，只有人工逐条对后台才发现。

做法：
  1. 跑 sph_stats_api.py --days 2 拉后台 post 列表（objectId / create_time / 标题）
  2. 读 /api/company 当天 published 且含 sph 的条目
  3. 按「标题前 10 字 + create_time 5 分钟内」配对；后台同标题出现 >1 条 = 重复
  4. 后台条数 > 中台条数 或出现重复 → alert.py urgent
  5. 写 state/audits/<day>-backend-count.json

用法：python3 scripts/audit_backend_count.py [--day YYYY-MM-DD] [--no-email]
  --day 缺省：08:30（首档发布）前核「昨天」，其余时间核「今天」。
  —— 05:25 早班任务是复核前一日最终状态（含 21:55 之后 23:xx 的深夜发布/补发）；
     若 05:25 核「今天」= 0 条已发，必然 0=0「一致」，还会让 21:30 汇报读到假「是」。
  取不到后台（登录失效）：计划内登录失效窗口（login_expected）内不告警，写
  expected_down 留痕；窗口外照常告警。不覆盖该日已有的真实核对结果（另存 .unavailable.json）。
退出码：0 一致；2 不一致/有重复；3 取不到后台
"""
import argparse, datetime, json, os, subprocess, sys, time, urllib.request
try:
    from zoneinfo import ZoneInfo
except Exception:
    ZoneInfo = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080"
TZ = ZoneInfo("Europe/Dublin") if ZoneInfo else datetime.timezone.utc
AUD = os.path.join(ROOT, "state", "audits")

# D-20261214-43：计划内登录失效窗口（如 22:58–07:00 收页等 07:00 再出码）内，
# 登录失效导致的「取不到后台」不重复催扫码；文件不存在/过期/字段不全时不静默。
sys.path.insert(0, os.path.join(ROOT, "scripts"))
try:
    from login_expected import in_expected_down as _in_login_expected_down
except Exception:
    def _in_login_expected_down(platform):
        return False, ""


FIRST_PUBLISH = datetime.time(8, 30)  # 日报第一档 08:30；之前跑默认复核昨天


def default_day(now=None):
    """缺省核对日：08:30 前 → 昨天（复核已封账的前一日）；08:30 起 → 今天。"""
    now = now or datetime.datetime.now(TZ)
    if now.timetz().replace(tzinfo=None) < FIRST_PUBLISH:
        return (now.date() - datetime.timedelta(days=1)).isoformat()
    return now.date().isoformat()


def norm(s):
    return "".join(ch for ch in (s or "") if ch.isalnum())[:10]


def create_dt(v):
    if v is None:
        return None
    try:
        if isinstance(v, (int, float)) or (isinstance(v, str) and v.isdigit()):
            n = int(v)
            if n > 1e12:
                n //= 1000
            return datetime.datetime.fromtimestamp(n, tz=datetime.timezone.utc)
        s = str(v).replace("/", "-").replace("Z", "+00:00")
        d = datetime.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=TZ)
        return d.astimezone(datetime.timezone.utc)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=None,
                    help="核对哪一天（缺省：08:30 前=昨天，其余=今天）")
    ap.add_argument("--no-email", action="store_true")
    a = ap.parse_args()
    if not a.day:
        a.day = default_day()
    os.makedirs(AUD, exist_ok=True)

    raw = "/tmp/sph_audit.json"
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sph_stats_api.py"), "--days", "2", "--out", raw],
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0 or not os.path.exists(raw):
        msg = f"后台拉取失败 rc={r.returncode}：{(r.stderr or r.stdout)[-200:]}"
        out = (r.stderr or "") + (r.stdout or "")
        login_fail = any(x in out for x in ("NO_SESSION", "AUTH_FAIL", "300342"))
        quiet, why = _in_login_expected_down("sph") if login_fail else (False, "")
        rec = {"day": a.day, "status": "unavailable", "equal": None, "error": msg,
               "checked_at": datetime.datetime.now(TZ).isoformat(timespec="seconds")}
        today = datetime.datetime.now(TZ).date().isoformat()
        if quiet:
            rec["expected_down"] = True
            rec["note"] = ("计划内登录失效窗口（D-20261214-43/D-20261215-07）：未告警；登录恢复后重跑 "
                           f"python3 scripts/audit_backend_count.py --day {a.day} 补核"
                           + (f"（当日 {today} 由 21:55 例行核对照常覆盖）" if a.day != today else ""))
        target = os.path.join(AUD, f"{a.day}-backend-count.json")
        existing = None
        try:
            existing = json.load(open(target, encoding="utf-8"))
        except Exception:
            pass
        if isinstance(existing, dict) and isinstance(existing.get("equal"), bool):
            # 该日已有真实核对结果（21:55 或发后核过）→ 未核另存，不覆盖
            rec["note"] = ((rec.get("note", "") + "；").lstrip("；")
                           + f"保留既有核对结果（{existing.get('checked_at', '?')}，equal={existing.get('equal')}），未覆盖 {target}")
            out_path = os.path.join(AUD, f"{a.day}-backend-count.unavailable.json")
        else:
            out_path = target
        json.dump(rec, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if quiet:
            print(f"BACKEND_UNAVAILABLE QUIET_WINDOW day={a.day}", msg, "|", why)
            sys.exit(3)
        print("BACKEND_UNAVAILABLE", msg)
        if not a.no_email:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "normal",
                            "--title", "平台后台条数未核（取不到后台）", "--body", msg], timeout=90)
        sys.exit(3)

    data = json.load(open(raw, encoding="utf-8"))
    items = data.get("items") or []
    day_items = []
    for it in items:
        dt = create_dt(it.get("create_time"))
        if dt is None:
            continue
        if dt.astimezone(TZ).date().isoformat() == a.day:
            day_items.append({**it, "_iso": dt.isoformat(timespec="seconds")})

    try:
        comp = json.load(urllib.request.urlopen(f"{PI}/api/company?day={a.day}", timeout=20))
    except Exception:
        comp = json.load(urllib.request.urlopen(f"{PI}/api/company", timeout=20))
    rows = comp.get("items", [])
    central = []
    for i in rows:
        if i.get("day") != a.day or i.get("status") not in ("published", "published_partial"):
            continue
        plats = i.get("platforms") or []
        if isinstance(plats, str):
            try: plats = json.loads(plats)
            except Exception: plats = []
        if "sph" in plats or "channels" in plats:
            central.append({"slug": i.get("slug"), "title": i.get("title"), "platforms": plats,
                            "published_at": i.get("published_at"), "video_id": i.get("video_id")})

    # 配对：标题前 10 字
    matched, unmatched_backend, dups = [], [], []
    # 标题匹配 + 时间兜底（标题被缩短/改了时用 create_time 与 published_at 相近来配）
    matched_central = set()
    for it in day_items:
        # 2026-12-17 19:20 CFO P-14：**配对键优先 video_id**（后台 export_id = "export/" + 中台 video_id）
        # 标题只作显示（短标题 vs 长标题本就配不上 → RPPI 误报 BACKEND_ONLY）
        hit = None
        _vid = str(it.get("export_id") or it.get("video_id") or "").replace("export/", "")
        if _vid:
            for c in central:
                if c.get("slug") in matched_central:
                    continue
                if str(c.get("video_id") or "").replace("export/", "") == _vid:
                    hit = c; break
        key = norm(it.get("short_title") or it.get("desc"))
        if hit is None:
            for c in central:
                if key and norm(c.get("title")).startswith(key[:10]):
                    hit = c; break
        if hit is None:
            bt = create_dt(it.get("create_time"))
            for c in central:
                if c.get("slug") in matched_central:
                    continue
                try:
                    ct2 = datetime.datetime.fromisoformat(str(c.get("published_at")).replace("Z", "+00:00"))
                except Exception:
                    continue
                if bt and ct2 and abs((bt - ct2).total_seconds()) <= 1200:
                    hit = c; break
        if hit:
            matched_central.add(hit.get("slug"))
            matched.append({"backend": {"title": it.get("short_title"), "create_time": it.get("_iso"),
                                        "object_id": it.get("object_id")}, "central": hit})
        else:
            unmatched_backend.append({"title": it.get("short_title"), "create_time": it.get("_iso"),
                                      "object_id": it.get("object_id")})

    # 重复判定改用内容指纹式（CFO 2026-12-14 D-20261214-31）：day + 标题前 24 字 + 时长；
    # 若后台给了 sha256/md5/etag 则优先用（同指纹=重复，不分时间）。不再按 desc 分组。
    from collections import defaultdict

    def fp(it):
        for k in ("sha256", "md5", "etag", "content_hash"):
            if it.get(k):
                return f"{k}:{it[k]}"
        return f"day={a.day}|title={str(it.get('short_title') or '')[:24]}|dur={it.get('duration')}"

    g = defaultdict(list)
    for it in day_items:
        g[fp(it)].append(it)
    for k, v in g.items():
        if len(v) > 1:
            dups.append({"key": k, "count": len(v),
                         "times": [x.get("_iso") for x in v],
                         "titles": [x.get("short_title") for x in v]})

    # 2026-12-23 发布班：BACKEND_ONLY 若标题能在中台「其他 day」找到（补发次日）→ 跨日补发（非真不一致）
    crossday, true_unmatched = [], []
    try:
        _all = json.load(urllib.request.urlopen(f"{PI}/api/company", timeout=20)).get("items") or []
    except Exception:
        _all = []
    # 跨日补发识别（2026-12-23 发布班）：中台 **day != 今日**、但 published_at 落在今日 的行（补发回写）
    # + 后台 create_time 与该 published_at 相差 ≤2h → 同一条；标题可能被改写（短标题 vs 长标题），所以按时间配
    _other = [i for i in _all
              if i.get("day") != a.day and i.get("status") in ("published", "published_partial")
              and str(i.get("published_at") or "")[:10] == a.day]
    _used = set()
    for u in unmatched_backend:
        try:
            _ut = datetime.datetime.fromisoformat(str(u.get("create_time")).replace("Z", "+00:00")).timestamp()
        except Exception:
            _ut = None
        hit = None
        if _ut is not None:
            for o in _other:
                if o.get("slug") in _used:
                    continue
                try:
                    _pt = datetime.datetime.fromisoformat(str(o.get("published_at")).replace("Z", "+00:00")).timestamp()
                except Exception:
                    continue
                if abs(_ut - _pt) <= 7200:
                    hit = o; break
        if hit:
            _used.add(hit.get("slug"))
            crossday.append({**u, "central_day": hit.get("day"), "central_slug": hit.get("slug")})
        else:
            true_unmatched.append(u)

    backend_n, central_n = len(day_items), len(central)
    eff_backend = backend_n - len(crossday)
    mismatch = eff_backend > central_n
    report = {"day": a.day, "checked_at": datetime.datetime.now(TZ).isoformat(timespec="seconds"),
              "backend_count": backend_n, "central_count": central_n,
              "equal": backend_n == central_n and not dups, "duplicates": dups,
              "unmatched_backend": unmatched_backend, "matched": len(matched),
              "central": central, "backend": [{k: it.get(k) for k in ("object_id", "short_title", "create_time", "_iso", "desc")} for it in day_items]}
    out = os.path.join(AUD, f"{a.day}-backend-count.json")
    json.dump(report, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"{a.day} 后台 {backend_n} 条 / 中台 {central_n} 条 / 配对 {len(matched)} / 重复 {len(dups)}")
    for d in dups:
        print(f"  DUP {d['count']}x {d['titles'][0]} @ {', '.join(t or '?' for t in d['times'])}")
    for u in true_unmatched:
        print(f"  BACKEND_ONLY {u['title']} @ {u['create_time']}")
    for u in crossday:
        print(f"  CROSSDAY 后台 {u['title']} @ {u['create_time']} ← 中台 day={u['central_day']}（{u['central_slug']}，跨日补发，不计 mismatch）")
    if mismatch or dups:
        body = (f"{a.day} 视频号后台 {backend_n} 条 vs 中台 {central_n} 条\n"
                f"重复：{json.dumps(dups, ensure_ascii=False)[:300]}\n"
                f"后台独有：{json.dumps(true_unmatched, ensure_ascii=False)[:300]}\n"
                f"跨日补发(不计)：{json.dumps(crossday, ensure_ascii=False)[:300]}\n"
                f"明细：state/audits/{a.day}-backend-count.json")
        if not a.no_email:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "urgent",
                            "--title", f"视频号后台与中台条数不一致({a.day})", "--body", body], timeout=90)
        sys.exit(2)
    if backend_n < central_n:
        # 2026-12-23 发布班：跨日补发（12-22 4 条 sph 于 12-23 09:1x 补）→ 后台 create_time 归 12-23，中台 day 归 12-22
        # → 「后台 0 / 中台 4」**不能打印 OK**；跨日补发按中台 day 归属，标 NOTE 不算一致
        print(f"NOTE 后台 {backend_n} < 中台 {central_n}：疑跨日补发（后台按 create_time 归当日；中台按 day）→ 不判 OK；请按中台 day 归属复核")
        sys.exit(0)
    print("OK 后台=中台 且无重复")
    sys.exit(0)


if __name__ == "__main__":
    raise SystemExit(main())
