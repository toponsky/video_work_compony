#!/usr/bin/env python3
"""IT launchd plist 生成器（D-20261218-12 迁 launchd；以 IT 28 项为准，开发部 infra/launchd 16 个不装）。
写 infra/launchd-it/ai.videostats.job.<name>.plist；用 scripts/install_it_launchd.sh 装。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "infra", "launchd-it")
PY = "/usr/local/bin/python3"
# name: ("interval", minutes) or ("times", [(h,m),...])
# 第一批（今晚 20:30）：探活/保活/清扫/齐发/两个 preflight；其余 12-19 12:00 前（含第二批 backup/watchdog）
JOBS = {
    "comfy-probe": ("interval", 240),
    "keepalive": ("interval", 240),
    "ego-sweep": ("times", [(10, 15), (16, 15), (20, 15), (22, 15)]),
    "verify-platforms": ("times", [(12, 40), (18, 40)]),
    "preflight-1730": ("times", [(17, 30)]),
    "preflight-2140": ("times", [(21, 40)]),
    "backend-2155": ("times", [(21, 55)]),
    "backend-0525": ("times", [(5, 25)]),
    "preflight-0800": ("times", [(8, 0)]),
    "preflight-2300": ("times", [(23, 0)]),
    "preflight-1400": ("times", [(14, 0)]),
    "preflight-1200": ("times", [(12, 0)]),
    "gpu-handover": ("times", [(5, 0), (5, 10), (5, 30)]),
    "collect-sph-1530": ("times", [(15, 30)]),
    "gallery-archive-1630": ("times", [(16, 30)]),
    "budget-deepseek": ("times", [(12, 0), (20, 0), (21, 0)]),
    "linseek-2355": ("times", [(23, 55)]),
    "linseek-2358": ("times", [(23, 58)]),
    "linseek-0002": ("times", [(0, 2)]),
    "linseek-0005": ("times", [(0, 5)]),
    "collect-0500": ("times", [(5, 0)]),
    "collect-0510": ("times", [(5, 10)]),
    "collect-2150": ("times", [(21, 50)]),
    "fans-0520": ("times", [(5, 20)]),
    "pulse-0805": ("times", [(8, 5)]),
    "gallery-0805": ("times", [(8, 5)]),
    "queue-precheck-1750": ("times", [(17, 50)]),
    "backup-2300": ("times", [(23, 0)]),
    "watchdog-1005": ("times", [(10, 5)]),
    "stuck-turns": ("interval", 10),
}
BATCH1 = ["comfy-probe", "keepalive", "ego-sweep", "verify-platforms", "preflight-1730", "preflight-2140"]
BATCH2_AM = ["collect-0500", "collect-0510", "fans-0520", "backend-0525", "preflight-0800", "pulse-0805", "gallery-0805", "watchdog-1005"]


def plist(name, kind, spec):
    label = f"ai.videostats.job.{name}"
    if kind == "interval":
        trig = f"<key>StartInterval</key><integer>{spec*60}</integer>"
    else:
        arr = "".join(f"<dict><key>Hour</key><integer>{h}</integer><key>Minute</key><integer>{m}</integer></dict>"
                      for h, m in spec)
        trig = f"<key>StartCalendarInterval</key><array>{arr}</array>"
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>{label}</string>
<key>ProgramArguments</key><array>
<string>{PY}</string>
<string>{os.path.join(ROOT, 'scripts/launchd_job.py')}</string>
<string>{name}</string>
</array>
<key>WorkingDirectory</key><string>{ROOT}</string>
<key>EnvironmentVariables</key><dict>
<key>PATH</key><string>/Users/yimingliu/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
<key>HOME</key><string>{os.path.expanduser('~')}</string>
<key>LANG</key><string>en_US.UTF-8</string>
</dict>
{trig}
<key>RunAtLoad</key><false/>
<key>StandardOutPath</key><string>{os.path.expanduser('~')}/.dsh/logs/launchd-it-{name}.log</string>
<key>StandardErrorPath</key><string>{os.path.expanduser('~')}/.dsh/logs/launchd-it-{name}.err.log</string>
</dict></plist>
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, (kind, spec) in JOBS.items():
        p = os.path.join(OUT, f"ai.videostats.job.{name}.plist")
        open(p, "w", encoding="utf-8").write(plist(name, kind, spec))
    print("wrote", len(JOBS), "plists to infra/launchd-it/ ; BATCH1:", " ".join(BATCH1))


if __name__ == "__main__":
    main()
