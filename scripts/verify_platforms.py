#!/usr/bin/env python3
"""三平台齐发核对（2026-12-11 CFO 要求：视频号发了不等于发了）。

每天每批发布后跑：把当天的「已发布」条目逐条对 platforms，缺 douyin/xhs/sph 任一项就：
  1) 打印缺失清单
  2) 发邮件（主题【视频翻拍公司】三平台未齐）
  3) 退出码 2

用法：
  python3 scripts/verify_platforms.py [--day YYYY-MM-DD] [--no-email]
"""
import argparse, datetime, json, os, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080"
NEED = ["sph", "douyin", "xhs"]
NAME = {"sph": "视频号", "douyin": "抖音", "xhs": "小红书"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=datetime.date.today().isoformat())
    ap.add_argument("--no-email", action="store_true")
    a = ap.parse_args()
    try:
        data = json.load(urllib.request.urlopen(f"{PI}/api/company", timeout=15))
    except Exception as e:
        print(f"API_FAIL {e}"); sys.exit(3)
    # 2026-12-15：published_partial 也是"发了但缺平台"，绝不能被当成"无内容 ↑ exit 0"漏报
    rows = [i for i in data.get("items", [])
            if i.get("day") == a.day and i.get("status") in ("published", "published_partial")]
    if not rows:
        print(f"{a.day} 没有已发布条目（无内容，不是失败）"); sys.exit(0)
    part = [i for i in rows if i.get("status") == "published_partial"]
    if part:
        print(f"PARTIAL {len(part)} 条＝published_partial（已发但平台不全）: " + ", ".join(i["slug"] for i in part))
    gaps = []
    for r in rows:
        plats = r.get("platforms") or []
        if isinstance(plats, str):
            try: plats = json.loads(plats)
            except Exception: plats = []
        missing = [p for p in NEED if p not in plats]
        if missing:
            gaps.append((r["slug"], missing))
    # 2026-12-14 新增：重复发布检测（同 slug 当天后台 object_id >1 → 告警）
    # 背景：12-13 08:30 视频号被并发发了两条（object_id …491859/…185171，差 4 秒），中台只登 1 条，日报看不见
    dup = []
    for r in rows:
        oid = r.get("object_id") or r.get("object_ids")
        if isinstance(oid, (list, tuple)) and len(oid) > 1:
            dup.append((r["slug"], len(oid)))
        cnt = r.get("post_count") or r.get("publish_count")
        try:
            if cnt and int(cnt) > 1:
                dup.append((r["slug"], int(cnt)))
        except Exception:
            pass
    if dup:
        print(f"DUP_PUBLISH {len(dup)} 条存在同日多条发布：")
        for s_, n_ in dup:
            print(f"  DUP {s_}: 后台 {n_} 条（需下架多余条目并合并口径）")

    print(f"{a.day} 已发布 {len(rows)} 条，三平台未齐 {len(gaps)} 条")
    for slug, missing in gaps:
        print(f"  GAP {slug}: 缺 {'/'.join(NAME[m] for m in missing)}")
    if not gaps:
        print("ALL_OK 三平台齐")
        sys.exit(0)
    if not a.no_email:
        body = f"{a.day} 有三平台未齐的条目：\n" + "\n".join(f"- {s}: 缺 {'/'.join(NAME[m] for m in ms)}" for s, ms in gaps)
        try:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "notify_email.py"),
                            "--subject", f"【视频翻拍公司】三平台未齐 {a.day}", "--body", body], timeout=120)
            print("已发邮件")
        except Exception as e:
            print("邮件失败", str(e)[:80])
    sys.exit(2)


if __name__ == "__main__":
    raise SystemExit(main())
