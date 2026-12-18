#!/usr/bin/env python3
"""DSH 归档执行（2026-12-18 CFO L3 批：**只归档不删、可恢复**；先跑 dsh_archive_plan.py 出 manifest 确认）。

读 `state/audit/2026-12-18-archive-manifest.json`，把各 group 的 files 移到
`~/.dsh/archive/2026-12-18/<group>/<原相对路径>`，并写 `moved.json`（可恢复清单）。
默认 **dry-run**；`--execute` 才移动。**不动** state/content/company 任何文件。
"""
import argparse, json, os, shutil, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, "state", "audit", "2026-12-18-archive-manifest.json")
HOME = os.path.expanduser("~")
DEST = os.path.join(HOME, ".dsh", "archive", "2026-12-18")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    plan = json.load(open(PLAN, encoding="utf-8"))
    moved, errors, skipped = [], [], []
    for grp, g in (plan.get("groups") or {}).items():
        for f in g.get("files") or []:
            src = f.get("path") or os.path.join(HOME, f.get("rel", ""))
            if not os.path.isabs(src):
                src = os.path.join(HOME, src)   # 2026-12-18 18:28：sessions 条目 path 是相对 HOME → 补绝对
            if any(k in src for k in ("/data/dsh-remotion/projects/", "/data/dsh-remotion/user-home/",
                                      "/data/dsh-remotion/workbench-slot/")):
                skipped.append({"src": src, "why": "remotion current project (skip per CFO)"})
                continue
            if not os.path.exists(src):
                skipped.append({"src": src, "why": "not found"}); continue
            rel = os.path.relpath(src, HOME)
            dst = os.path.join(DEST, grp, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if a.execute:
                try:
                    shutil.move(src, dst)
                    moved.append({"src": src, "dst": dst, "bytes": f.get("bytes")})
                except Exception as e:
                    errors.append({"src": src, "error": str(e)[:120]})
            else:
                moved.append({"src": src, "dst": dst, "bytes": f.get("bytes")})
    out = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "execute": a.execute,
           "dest": DEST, "moved": moved, "errors": errors, "skipped": skipped,
           "moved_mb": round(sum(x.get("bytes", 0) for x in moved) / 1048576, 1)}
    mf = os.path.join(ROOT, "state", "audit", "2026-12-18-archive-moved.json")
    json.dump(out, open(mf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(("EXECUTED" if a.execute else "DRYRUN"), "files", len(moved), "mb", out["moved_mb"],
          "errors", len(errors), "skipped", len(skipped), "->", os.path.relpath(mf, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
