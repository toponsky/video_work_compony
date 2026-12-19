#!/usr/bin/env python3
"""平台条数 vs 中台条数 对账（同窗口、逐条；2026-12-14 修）。

为什么改：旧版 collect_retry.py 的 SPH_GAP 拿「视频号近 7 天 post_list 条数」直接减
「中台全量 published 条数」——两边窗口不同，每天必然差出窗口外的老片。
2026-12-14 05:10 告警「平台 28 / 中台 64 / 差 -36」即此（核对见 state/audit/2026-12-14-sph-gap-36.md）：
  -36 = -39（窗口外老片） + 3（12-13 平台重复）；中台漏登 0。

口径（两侧同窗口）：
  平台侧：sph_stats_api.py 的输出（--days N 的 start..end 窗口；默认 /tmp/sph_stats.json）
  中台侧：/api/company 的 published / published_partial 行，且 platforms 含 sph；按窗口首尾日裁边
  匹配：① export_id ↔ video_id 精确匹配（首选；注意中台 video_id 有脏值/空值，不能只靠它）
        ② 兜底：标题归一（前 10 个字母数字）+ 同日或 6 小时内，取时间最近的一条
  平台有、中台无 → 按内容指纹（同 dup_scan：sha 优先，否则 day+标题前24字+时长）：
                   同组已有中台匹配条 = 重复发布（保留较早那条）；否则 = 未登记（非公司内容/漏登）
  中台有、平台无 → 窗口内中台行无任何平台对应 = 平台漏/被删（真异常）
  平台快照条数 ≥ 50（post_list 单页上限）→ 警告可能被截断

用法：
  python3 scripts/sph_gap_check.py [--stats /tmp/sph_stats.json] [--json]
退出码：0 一致 / 2 有重复、漏登或未登记 / 3 取数失败
"""
import argparse
import collections
import datetime
import json
import os
import sys
import urllib.request

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080"
TZ = ZoneInfo("Europe/Dublin") if ZoneInfo else datetime.timezone.utc
PAGE_CAP = 50
NEAR_SEC = 6 * 3600
BOUNDARY_SEC = 30 * 60   # 2026-12-19 CFO：窗口裁边只容 30min（原用 NEAR_SEC 6h → 窗外 c24 被当 MISSING）


def _fmt(ts, fmt="%m-%d %H:%M:%S"):
    try:
        return datetime.datetime.fromtimestamp(int(ts), tz=TZ).strftime(fmt)
    except Exception:
        return "?"


def _ts_day(ts):
    try:
        return datetime.datetime.fromtimestamp(int(ts), tz=TZ).strftime("%Y-%m-%d")
    except Exception:
        return "?"


def _norm_title(s):
    return "".join(ch for ch in (s or "") if ch.isalnum())[:10]


def _title_hit(a, b):
    if not a or not b:
        return False
    if a == b:
        return True
    m = min(len(a), len(b))
    return m >= 6 and (a.startswith(b) or b.startswith(a))


def _fp(it):
    for k in ("sha256", "md5", "etag", "content_hash"):
        if it.get(k):
            return f"{k}:{it[k]}"
    return (f"day={_ts_day(it.get('create_time'))}"
            f"|title={str(it.get('short_title') or '')[:24]}"
            f"|dur={it.get('duration')}")


def _has_sph(row):
    p = row.get("platforms") or []
    if isinstance(p, str):
        try:
            p = json.loads(p)
        except Exception:
            p = []
    return "sph" in p or "channels" in p


def _row_day(row):
    d = str(row.get("day") or "").strip()[:10]
    if d:
        return d
    pa = row.get("published_at")
    if pa:
        try:
            dt = datetime.datetime.fromisoformat(str(pa).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=datetime.timezone.utc)
            return dt.astimezone(TZ).strftime("%Y-%m-%d")
        except Exception:
            pass
    return ""


def _row_pub_ts(row):
    pa = row.get("published_at")
    if not pa:
        return None
    try:
        dt = datetime.datetime.fromisoformat(str(pa).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.timestamp()
    except Exception:
        return None


def _plat_export(x):
    return (x.get("export_id") or "").replace("export/", "").strip()


def reconcile(stats_path, company_path=None):
    if not os.path.exists(stats_path):
        raise SystemExit(f"STATS_MISSING {stats_path}")
    S = json.load(open(stats_path, encoding="utf-8"))
    platform = S.get("items") or []
    start, end = S.get("start"), S.get("end")
    if not start or not end or not platform:
        raise SystemExit(f"STATS_BAD {stats_path} items={len(platform)}")

    if company_path and os.path.exists(company_path):
        comp = json.load(open(company_path, encoding="utf-8"))
    else:
        comp = json.load(urllib.request.urlopen(f"{PI}/api/company", timeout=20))
    sph_rows = [i for i in (comp.get("items") or [])
                if i.get("status") in ("published", "published_partial") and _has_sph(i)]

    start_d = _ts_day(start)
    end_d = _ts_day(end)

    # 窗口内的中台行（首尾日按 published_at 裁边，避免把窗口前后的当天行算进来）
    centrals = []
    for i in sph_rows:
        d = _row_day(i)
        if not d or d < start_d or d > end_d:
            continue
        pts = _row_pub_ts(i)
        if pts is not None:
            if d == start_d and pts < start - BOUNDARY_SEC:
                continue
            if d == end_d and pts > end + BOUNDARY_SEC:
                continue
        centrals.append(i)

    plat = []
    for x in platform:
        ct = int(x.get("create_time") or 0)
        plat.append({**x, "_ct": ct, "_day": _ts_day(ct),
                     "_title": _norm_title(x.get("short_title") or x.get("desc"))})

    exp2idx = {}
    for k, x in enumerate(plat):
        e = _plat_export(x)
        if e:
            exp2idx[e] = k

    used_plat = set()
    matched = []  # (central_row, plat_idx)
    matched_central = set()

    # ① 精确：video_id ↔ export_id
    for ci, row in enumerate(centrals):
        v = (row.get("video_id") or "").strip()
        k = exp2idx.get(v) if v else None
        if k is not None and k not in used_plat:
            used_plat.add(k)
            matched.append((row, k))
            matched_central.add(ci)

    # ② 兜底：标题归一 + 同日或 6h 内，取时间最近
    for ci, row in enumerate(centrals):
        if ci in matched_central:
            continue
        ct_row = _norm_title(row.get("title"))
        d_row = _row_day(row)
        pts = _row_pub_ts(row)
        best, best_delta = None, None
        for k, x in enumerate(plat):
            if k in used_plat:
                continue
            if not _title_hit(ct_row, x["_title"]):
                continue
            same_day = (d_row == x["_day"])
            delta = abs((pts if pts is not None else 0) - x["_ct"]) if pts is not None else 0
            if not same_day and delta > NEAR_SEC:
                continue
            if best is None or delta < best_delta:
                best, best_delta = k, delta
        if best is not None:
            used_plat.add(best)
            matched.append((row, best))
            matched_central.add(ci)

    central_missing = [{"slug": r.get("slug"), "title": r.get("title"), "day": _row_day(r),
                        "published_at": r.get("published_at"), "video_id": r.get("video_id")}
                       for ci, r in enumerate(centrals) if ci not in matched_central]

    # 平台多出的：按内容指纹分组；同组有中台匹配条 = 重复，否则未登记
    fp_groups = collections.defaultdict(list)
    for k, x in enumerate(plat):
        fp_groups[_fp(x)].append(k)
    plat_matched_fp = {}
    for row, k in matched:
        plat_matched_fp.setdefault(_fp(plat[k]), []).append(k)

    dups, unknown = [], []
    for k, x in enumerate(plat):
        if k in used_plat:
            continue
        canon_idxs = [j for j in (plat_matched_fp.get(_fp(x)) or []) if j != k]
        if canon_idxs:
            cj = sorted(canon_idxs, key=lambda j: plat[j]["_ct"])[0]
            c = plat[cj]
            slug = next((r.get("slug") for r, j in matched if j == cj), None)
            dups.append({
                "title": x.get("short_title") or (x.get("desc") or "")[:24],
                "extra": {"time": _fmt(x["_ct"]), "create_time": x["_ct"],
                          "object_id": x.get("object_id"), "read": x.get("read")},
                "canonical": {"time": _fmt(c["_ct"]), "create_time": c["_ct"],
                              "object_id": c.get("object_id"), "read": c.get("read"), "slug": slug},
            })
        else:
            unknown.append({"title": x.get("short_title") or (x.get("desc") or "")[:24],
                            "time": _fmt(x["_ct"]), "object_id": x.get("object_id"), "read": x.get("read")})
    dups.sort(key=lambda d: d["extra"]["create_time"])
    unknown.sort(key=lambda u: u["time"])

    trunc = len(platform) >= PAGE_CAP
    window = f"{_fmt(start, '%m-%d %H:%M')} → {_fmt(end, '%m-%d %H:%M')}"
    res = {
        "window": window, "days": round((end - start) / 86400, 2),
        "platform_count": len(platform), "central_in_window": len(centrals),
        "central_total": len(sph_rows), "matched": len(matched),
        "duplicates": dups, "unknown": unknown, "central_missing": central_missing,
        "platform_truncated": trunc,
        "ok": not dups and not central_missing and not unknown and not trunc,
        "gap": len(platform) - len(centrals),
    }
    return res


def render(res):
    L = []
    L.append(f"SPH_GAP 近 {res['days']:g} 天（{res['window']}）：平台 {res['platform_count']} / 中台 {res['central_in_window']}（同窗口逐条）"
             f"｜重复 {len(res['duplicates'])}｜中台漏 {len(res['central_missing'])}｜未登记 {len(res['unknown'])}")
    for d in res["duplicates"]:
        L.append(f"  DUP 《{d['title']}》 平台多出 {d['extra']['time']}（read {d['extra']['read']}, object_id {d['extra']['object_id']}）"
                 f"；中台登记的是 {d['canonical']['time']}（{d['canonical'].get('slug') or '?'}, read {d['canonical']['read']}）")
    for m in res["central_missing"]:
        L.append(f"  MISSING 中台有、平台无：{m['slug']}（day {m['day']}, published_at {m['published_at']}）")
    for u in res["unknown"]:
        L.append(f"  UNKNOWN 平台多出且非重复：{u['time']} read {u['read']} object_id {u['object_id']} 《{u['title']}》")
    if res["platform_truncated"]:
        L.append(f"  WARN 平台列表条数 {res['platform_count']} 已达 post_list 单页上限 {PAGE_CAP}，可能被截断；请给 sph_stats_api 加翻页后再对账")
    if res["ok"]:
        L.append("SPH_GAP_OK 同窗口逐条一致")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", default="/tmp/sph_stats.json")
    ap.add_argument("--company", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        res = reconcile(a.stats, a.company)
    except SystemExit as e:
        print(str(e))
        return 3
    except Exception as e:
        print(f"SPH_GAP_CHECK_FAIL {str(e)[:160]}")
        return 3
    print(render(res))
    if a.json:
        print(json.dumps(res, ensure_ascii=False))
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
