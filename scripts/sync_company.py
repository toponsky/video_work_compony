#!/usr/bin/env python3
"""把 Pi 采集库的播放/互动/完播/留存指标同步到「公司发布」条目（按发布时间 ±15 分钟匹配）。"""
import json, os, subprocess, urllib.request, datetime, sys

PI = "http://192.168.178.132:8080"
SSH = ["ssh", "-o", "BatchMode=yes", "pi5@192.168.178.132"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QFILE = "/tmp/q_company_rows.py"

QUERY = '''import sqlite3, json
c = sqlite3.connect("/opt/videostats/data/videostats.db")
rows = c.execute("""
  select v.platform_id, v.title, v.views, v.likes, v.shares, v.comments, v.published_at, v.id,
         m.completion_rate, m.avg_view_s, m.recommends, m.follows
  from videos v left join video_metrics m
    on m.platform_id = v.platform_id and m.video_id = v.id
  where v.published_at is not null
""").fetchall()
print(json.dumps(rows, ensure_ascii=False))
'''

def rows():
    open(QFILE, "w", encoding="utf-8").write(QUERY)
    subprocess.run(["scp", "-q", QFILE, "pi5@192.168.178.132:/tmp/q_company_rows.py"], capture_output=True, timeout=60)
    out = subprocess.run(SSH + ["python3", "/tmp/q_company_rows.py"], capture_output=True, text=True, timeout=120)
    return json.loads(out.stdout or "[]")

ALIAS = {"sph": "channels", "dy": "douyin", "yt": "youtube", "xhs": "xhs"}

def main():
    db = rows()
    comp = json.load(urllib.request.urlopen(PI + "/api/company", timeout=20))
    updated = 0
    missed = []
    used = set()
    # 2026-12-21 同值 bug：两条中台行共用同一 video_id（棉被 c24 与 shoes 都是鞋的 ID）。
    # 共用 ID 时只有发布时间最近那条保留 ID 匹配，其余走标题/时间重新解析。
    by_id = {}
    for r in db:
        by_id.setdefault(r[7], []).append(r)
    _groups = {}
    for it in comp["items"]:
        v = (it.get("video_id") or "").replace("export/", "")
        if v and v in by_id:
            _groups.setdefault(v, []).append(it)
    for v, grp in _groups.items():
        if len(grp) < 2:
            continue
        row_pub = by_id[v][0][6]

        def _gap(x):
            try:
                tt = datetime.datetime.fromisoformat(str(x.get("published_at")).replace("Z", "+00:00"))
                tp = datetime.datetime.fromisoformat(str(row_pub).replace("Z", "+00:00"))
                if tt.tzinfo is None: tt = tt.replace(tzinfo=datetime.timezone.utc)
                if tp.tzinfo is None: tp = tp.replace(tzinfo=datetime.timezone.utc)
                return abs((tt - tp).total_seconds())
            except Exception:
                return 1e18
        grp.sort(key=_gap)
        for x in grp[1:]:
            x["_ignore_id"] = True
            print(f"SHARED_ID_RESOLVE {x.get('slug')} (keep {grp[0].get('slug')}) vid={v[:14]}")
    for item in comp["items"]:
        if not item.get("published_at"): continue
        # 2026-12-21：已删条目不再参与匹配（否则会先占 used / video_id，害到同名在架条）
        if (item.get("status") or "") == "deleted": continue
        try:
            t0 = datetime.datetime.fromisoformat(item["published_at"].replace("Z", "+00:00"))
        except Exception:
            continue
        try:
            raw_plats = item.get("platforms") or []
            # /api/company 现在返回 JSON 数组（list）；旧行可能是 JSON 字符串，两种都吃
            if isinstance(raw_plats, str):
                raw_plats = json.loads(raw_plats)
            plats = [ALIAS.get(x, x) for x in raw_plats]
        except Exception:
            plats = []
        best = None
        # 1) 已有 video_id 的按 ID 直接匹配
        if item.get("video_id"):
            vid0 = item["video_id"].replace("export/", "")
            hit = next((r for r in db if r[7] == vid0), None)
            if hit:
                # 2026-12-21：ID 命中也要校时间距离（sph 补发最多 6h）——
                # c24 曾因标题 5 字重合 + 4h 窗口被错配到 shoes 的 video_id，
                # 之后按 ID 直接匹配就一直复制同一条的数（两行同值 1345/0.3451/9.965）。
                try:
                    t1 = datetime.datetime.fromisoformat(str(hit[6]).replace("Z", "+00:00"))
                    if t1.tzinfo is None: t1 = t1.replace(tzinfo=datetime.timezone.utc)
                    d_id = abs((t1 - t0).total_seconds())
                except Exception:
                    d_id = None
                id_win = 21600 if (not plats or "channels" in plats) else 900
                # 2026-12-21：不再按标题收紧（会误杀合法的 sph 补发：rppi 2.4h/标题 0 字重合）；
                # 改为「一个视频只能归一条中台行」+ 共用 ID 时只保留发布时间最近的那条。
                if not item.get("_ignore_id") and vid0 not in used:
                    best = (d_id or 0.0, hit[2], hit[3], hit[4], hit[5], hit[1], hit[7], hit[8], hit[9], hit[10], hit[11])
        # 2) 否则按时间就近，且该视频不能被别的条目占用
        if best is None:
            for pid, title, views, likes, shares, comments, pub, vid, comp_r, avg, recs, fols in db:
                if pid not in plats: continue
                # 2026-12-16：视频号口径优先（有 sph 就不许被 dy/xhs 的同名行抢走 video_id/views）
                if "channels" in plats and pid != "channels": continue
                if vid in used: continue
                try:
                    t1 = datetime.datetime.fromisoformat(str(pub).replace("Z", "+00:00"))
                    if t1.tzinfo is None: t1 = t1.replace(tzinfo=datetime.timezone.utc)
                except Exception:
                    continue
                d = abs((t1 - t0).total_seconds())
                # 标题相似度门禁：至少 3 个字重合，防止时间相近就乱配
                ct = (item.get("title") or "")[:8]; pt = (title or "")[:12]
                same = len({ch for ch in ct if ch in pt})
                # 2026-12-21 同值 bug：标题兜底放宽到 6h + 3 字重合会把「我妈寄了…腊肠」错配到「我妈寄来一箱鞋/棉被」
                # 收紧为：标题重合 ≥5 字 且 时间 ≤2h；更长延迟的只走下面 ±30min 时间兜底
                win = 7200 if pid == "channels" else 900
                if d <= win and same >= 5 and (best is None or d < best[0]):
                    best = (d, views, likes, shares, comments, title, vid, comp_r, avg, recs, fols)
        # 2026-12-17 01:28 审查部 P-12：**短标题匹配失败**（公司短标题「先交押金」 vs 频道长标题 → 仅 1 字重合 → 漏配 → c19 中台显示 0 / Pi 原始 1,203）
        # 兜底：按**发布时间紧窗**匹配（sph API 直发时刻精确 → ±30min；唯一性或标题重合择优），打印 MATCH_FALLBACK_TIME
        if best is None:
            for pid, title, views, likes, shares, comments, pub, vid, comp_r, avg, recs, fols in db:
                if pid not in plats: continue
                if "channels" in plats and pid != "channels": continue
                if vid in used: continue
                try:
                    t1 = datetime.datetime.fromisoformat(str(pub).replace("Z", "+00:00"))
                    if t1.tzinfo is None: t1 = t1.replace(tzinfo=datetime.timezone.utc)
                except Exception:
                    continue
                d = abs((t1 - t0).total_seconds())
                if d <= 1800 and (best is None or d < best[0]):
                    best = (d, views, likes, shares, comments, title, vid, comp_r, avg, recs, fols)
            if best:
                print(f"MATCH_FALLBACK_TIME {item['slug']} d={best[0]:.0f}s title={(best[5] or '')[:24]}")
        if not best:
            # 2026-12-17 01:40 审查部：**无匹配必须告警（别静默记 0）**——P-12 兜底仍可能漏（0 字重合/跨日）
            try:
                missed.append(item.get("slug"))
            except Exception:
                pass
            continue
        if best[6]: used.add(best[6])
        body = {"views": int(best[1] or 0), "likes": int(best[2] or 0),
                "shares": int(best[3] or 0), "comments": int(best[4] or 0), "video_id": (best[6] or "").replace("export/","") or None}
        if best[7] is not None: body["completion_rate"] = float(best[7])
        if best[8] is not None: body["avg_view_s"] = float(best[8])
        if best[9] is not None: body["recommends"] = int(best[9])
        if best[10] is not None: body["follows"] = int(best[10])
        # 2026-12-15 防旧快照覆盖：播放只能涨（12-15 05:09 采到了 12-14 15:33 的旧文件，把 12-14 从 5,547 打回 3,330）
        cur_v = int(item.get("views") or 0)
        if int(body.get("views") or 0) < cur_v:
            print(f"GUARD_STALE {item['slug']} 新 {body.get('views')} < 现 {cur_v}，跳过（等新采集）")
            continue
        req = urllib.request.Request(f"{PI}/api/company/{item['slug']}",
            data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="PATCH")
        try:
            urllib.request.urlopen(req, timeout=15).read(); updated += 1
            print(item["slug"], "->", body.get("views"), "完播", body.get("completion_rate"))
        except Exception as e:
            print("FAIL", item["slug"], e)
    print("updated", updated)
    # 2026-12-17：无匹配告警（日志 + 终端；最近 3 天内发布的更显眼）
    try:
        import time as _t
        _log = os.path.join(ROOT, "state", "sync-company-unmatched.log")
        with open(_log, "a", encoding="utf-8") as f:
            f.write(f"{_t.strftime('%Y-%m-%dT%H:%M:%S')}\tunmatched={len(missed)}\t{','.join(missed[:30])}\n")
        if missed:
            print(f"UNMATCHED_WARN {len(missed)} 条无匹配（views 可能停旧/为 0）：" + ",".join(missed[:12]))
    except Exception as _e:
        print("UNMATCHED_LOG_FAIL", str(_e)[:80])

if __name__ == "__main__":
    main()
