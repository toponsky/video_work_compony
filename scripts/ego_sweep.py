#!/usr/bin/env python3
"""ego lite space 自动清扫（2026-12-12 CFO：发布/心跳结束必须释放，超时未释放由定时任务清）。

规则：
  - 没有正在跑的发布/采集（daily_publish / publish_platform / collect_* / preflight）才动手
  - 关掉所有 agent 创建的 space（keep:false），保留用户自己的浏览器窗口
  - 清完把结果写 state/ego-sweep.log，并打一行 SWEPT: N

用法：python3 scripts/ego_sweep.py [--force]
"""
import argparse, datetime, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "state", "ego-sweep.log")
BUSY = ("daily_publish.py", "publish_platform.py", "publish_sph_api.py", "collect_video_stats.sh",
        "collect_retry.py", "sph_stats_api.py", "preflight_sph.py", "platform_keepalive.py", "relogin_sph.py")


def busy():
    try:
        out = subprocess.run(["ps", "-ax", "-o", "command"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return []
    return [b for b in BUSY if b in out and "ego_sweep" not in out]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    now = datetime.datetime.now().isoformat(timespec="seconds")
    b = busy()
    if b and not a.force:
        print(f"SKIP_BUSY {','.join(b)}")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{now} SKIP_BUSY {','.join(b)}\n")
        return 0
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "ego_spaces.py"), "--close"],
                       capture_output=True, text=True, timeout=240)
    out = (r.stdout or "") + (r.stderr or "")
    line = next((l for l in out.splitlines() if l.startswith("CLOSED")), out.strip()[-120:])
    print(line)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{now} {line}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
