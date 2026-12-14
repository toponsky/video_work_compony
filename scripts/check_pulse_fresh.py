#!/usr/bin/env python3
"""热榜快照新鲜度检查（2026-12-14 CFO 令）：>48 小时或取不到 → 飞书告警。

用法：python3 scripts/check_pulse_fresh.py [--no-email]
退出码：0 新鲜；2 陈旧/缺失
"""
import argparse, json, os, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "http://192.168.178.132:8080/api/pulse"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--no-email", action="store_true")
    a = ap.parse_args()
    try:
        d = json.load(urllib.request.urlopen(API, timeout=20))
    except Exception as e:
        msg = f"取不到 /api/pulse：{str(e)[:120]}"
        print("FAIL", msg)
        if not a.no_email:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "urgent",
                            "--title", "热榜快照取不到", "--body", msg], timeout=90)
        sys.exit(2)
    f = d.get("freshness") or {}
    scanned = f.get("scanned_at")
    hours = f.get("hours_old")
    top = d.get("summary", {}).get("totals", {})
    line = f"热榜快照 {scanned}（{hours}h 前）· 入榜 {top.get('items')} 条 / {top.get('videos')} 视频"
    if not scanned:
        print("FAIL 没有 scanned_at（可能从未扫描）")
        if not a.no_email:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "urgent",
                            "--title", "热榜快照缺失", "--body", line], timeout=90)
        sys.exit(2)
    stale = f.get("stale") or (hours is not None and hours > 48)
    print(("STALE " if stale else "OK ") + line)
    if stale:
        if not a.no_email:
            body = (f"{line}\n超过 48 小时，市场部/新闻组/搞笑组的证据已经过期。\n"
                    f"修复：ssh pi5 后跑 pulse-scan（或等 08:00 定时），再 GET /api/pulse 确认 scanned_at")
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "urgent",
                            "--title", "热榜快照超过 48 小时", "--body", body], timeout=90)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    raise SystemExit(main())
