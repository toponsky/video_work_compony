#!/usr/bin/env python3
"""DSH 存储治理 dry-run（2026-12-18 CFO 批 L3；**只读**，不删不移）。

口径：
 · sessions：`~/.dsh/sessions/<ws>/session-*/` 目录，目录内最新文件 mtime > 14 天 → 归档候选
 · attachments：`~/.dsh/attachments/**` 文件 mtime > 30 天 → 归档候选
 · data：`~/.dsh/data/**` 文件 mtime > 7 天｜cache：`~/.dsh/cache/**` > 7 天 → 清理候选
 · **不动** 审计/决策/队列/题库/需求单（在仓库 state/、content/、company/，不在 ~/.dsh）
输出：state/audit/2026-12-18-dsh-storage-dryrun.json + 摘要
用法：python3 scripts/dsh_storage_dryrun.py [--days-session 14] [--days-attach 30] [--days-tmp 7]
"""
import argparse, datetime, json, os, time

HOME = os.path.expanduser("~")
DSH = os.path.join(HOME, ".dsh")


def _walk_files(root):
    for dp, _, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                st = os.stat(p)
            except OSError:
                continue
            yield p, st.st_size, st.st_mtime


def _dir_age_size(d):
    newest, total = 0.0, 0
    for dp, _, fns in os.walk(d):
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                st = os.stat(p)
            except OSError:
                continue
            total += st.st_size
            newest = max(newest, st.st_mtime)
    return newest, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days-session", type=int, default=14)
    ap.add_argument("--days-attach", type=int, default=30)
    ap.add_argument("--days-tmp", type=int, default=7)
    a = ap.parse_args()
    now = time.time()
    out = {"generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
           "cutoffs": {"sessions_days": a.days_session, "attachments_days": a.days_attach, "data_cache_days": a.days_tmp},
           "totals": {}, "candidates": {}}

    # sessions
    sroot = os.path.join(DSH, "sessions")
    sess_all, sess_old, sess_old_bytes = 0, 0, 0
    sess_total_bytes = 0
    for ws in (sorted(os.listdir(sroot)) if os.path.isdir(sroot) else []):
        wsp = os.path.join(sroot, ws)
        if not os.path.isdir(wsp):
            continue
        for d in sorted(os.listdir(wsp)):
            dp = os.path.join(wsp, d)
            if not os.path.isdir(dp):
                continue
            newest, size = _dir_age_size(dp)
            sess_all += 1; sess_total_bytes += size
            age_d = (now - newest) / 86400.0 if newest else 9999
            if age_d > a.days_session:
                sess_old += 1; sess_old_bytes += size
                out["candidates"].setdefault("sessions", []).append(
                    {"path": os.path.relpath(dp, HOME), "age_days": round(age_d, 1), "bytes": size})
    out["totals"]["sessions"] = {"all": sess_all, "bytes": sess_total_bytes,
                                 "old_candidates": sess_old, "old_bytes": sess_old_bytes,
                                 "old_mb": round(sess_old_bytes / 1048576, 1)}

    # attachments
    aroot = os.path.join(DSH, "attachments")
    a_all = a_old = 0; a_total = a_old_bytes = 0
    if os.path.isdir(aroot):
        for p, size, mt in _walk_files(aroot):
            a_all += 1; a_total += size
            if (now - mt) / 86400.0 > a.days_attach:
                a_old += 1; a_old_bytes += size
    out["totals"]["attachments"] = {"all": a_all, "bytes": a_total,
                                    "old_files": a_old, "old_bytes": a_old_bytes,
                                    "old_mb": round(a_old_bytes / 1048576, 1)}
    # data / cache
    for name in ("data", "cache"):
        root = os.path.join(DSH, name)
        n = ob = tl = 0
        for p, size, mt in _walk_files(root) if os.path.isdir(root) else []:
            tl += size
            if (now - mt) / 86400.0 > a.days_tmp:
                n += 1; ob += size
        out["totals"][name] = {"files": len(list(_walk_files(root))) if os.path.isdir(root) else 0,
                               "bytes": tl, "old_files": n, "old_bytes": ob, "old_mb": round(ob / 1048576, 1)}

    os.makedirs(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "audit"), exist_ok=True)
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "audit", "2026-12-18-dsh-storage-dryrun.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("DRYRUN (read-only) ->", os.path.relpath(p, os.getcwd()))
    for k, v in out["totals"].items():
        print(k, v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
