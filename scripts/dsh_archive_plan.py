#!/usr/bin/env python3
"""DSH 归档清单 dry-run（2026-12-18 CFO L3 裁：保留近 7 天；>7 天且 >10MB 附件归档；sessions >14d；data 全 >7d；cache >7d 清）。
**只读**：不移动/不删除；生成 manifest（目标 `~/.dsh/archive/2026-12-18/`）+ 摘要。
用法：python3 scripts/dsh_archive_plan.py [--write-manifest]
"""
import argparse, datetime, json, os, time

HOME = os.path.expanduser("~")


def walk_files(root, min_age_days, min_bytes=0, now=None):
    now = now or time.time()
    out = []
    for dp, _, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                st = os.stat(p)
            except OSError:
                continue
            age_d = (now - st.st_mtime) / 86400.0
            if age_d > min_age_days and st.st_size > min_bytes:
                out.append({"path": p, "rel": os.path.relpath(p, HOME), "age_days": round(age_d, 1),
                            "bytes": st.st_size})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-manifest", action="store_true")
    a = ap.parse_args()
    now = time.time()
    plan = {"generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "policy": {"attachments": ">7d 且 >10MB", "data": ">7d", "cache": ">7d", "sessions": ">14d"},
            "archive_dir": os.path.join(HOME, ".dsh", "archive", "2026-12-18"),
            "KEEP": ["审计/决策/队列/题库/需求单（state/ content/ company/ 不动）", "近 7 天", "在飞会话（session.lock 存在 / 最近 7 天有 mtime）"],
            "groups": {}}
    att = walk_files(os.path.join(HOME, ".dsh", "attachments"), 7, 10 * 1024 * 1024, now)
    # 2026-12-18 18:26 CFO：**data 里 dsh-remotion 当前工程文件（>7d 但被引用）跳过并注记**
    _skip_rem = ("/data/dsh-remotion/projects/", "/data/dsh-remotion/user-home/", "/data/dsh-remotion/workbench-slot/")
    plan["groups"]["attachments"] = {"count": len(att), "bytes": sum(x["bytes"] for x in att),
                                     "mb": round(sum(x["bytes"] for x in att) / 1048576, 1), "files": att, "truncated": False}
    for name, days in (("data", 7), ("cache", 7)):
        fs = walk_files(os.path.join(HOME, ".dsh", name), days, 0, now)
        if name == "data":
            _before = len(fs)
            fs = [x for x in fs if not any(k in x["path"] for k in _skip_rem)]
            plan["groups"]["data_skipped_remotion"] = {"count": _before - len(fs),
                                                       "note": "dsh-remotion projects/user-home/workbench-slot 当前工程 → 跳过不归档"}
        plan["groups"][name] = {"count": len(fs), "bytes": sum(x["bytes"] for x in fs),
                                "mb": round(sum(x["bytes"] for x in fs) / 1048576, 1), "files": fs, "truncated": False}
    # sessions: dir >14d
    sroot = os.path.join(HOME, ".dsh", "sessions")
    sess = []
    if os.path.isdir(sroot):
        for ws in sorted(os.listdir(sroot)):
            wsp = os.path.join(sroot, ws)
            if not os.path.isdir(wsp):
                continue
            for d in sorted(os.listdir(wsp)):
                dp = os.path.join(wsp, d)
                if not os.path.isdir(dp):
                    continue
                newest = 0.0; total = 0
                for ddp, _, fns in os.walk(dp):
                    for fn in fns:
                        try:
                            st = os.stat(os.path.join(ddp, fn))
                        except OSError:
                            continue
                        newest = max(newest, st.st_mtime); total += st.st_size
                if newest and (now - newest) / 86400.0 > 14:
                    sess.append({"path": os.path.relpath(dp, HOME), "age_days": round((now - newest) / 86400.0, 1), "bytes": total})
    plan["groups"]["sessions"] = {"count": len(sess), "bytes": sum(x["bytes"] for x in sess),
                                  "mb": round(sum(x["bytes"] for x in sess) / 1048576, 1), "files": sess, "truncated": False}
    plan["total_mb"] = round(sum(g.get("bytes", 0) for g in plan["groups"].values()) / 1048576, 1)
    outp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "audit", "2026-12-18-archive-manifest.json")
    if a.write_manifest:
        json.dump(plan, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("manifest ->", os.path.relpath(outp, os.getcwd()))
    for k, v in plan["groups"].items():
        if "count" in v and "mb" in v:
            print(k, "count", v["count"], "mb", v["mb"], "truncated", v.get("truncated"))
        else:
            print(k, v)
    print("TOTAL_MB", plan["total_mb"])


if __name__ == "__main__":
    main()
