#!/usr/bin/env python3
"""生成 launchd plist（把纯脚本类 target=new 的 schedule 任务搬出 DSH 会话；D-20261218-12①）。
只写文件到 `infra/launchd/`（不装）；IT 用 `launchctl bootstrap gui/$(id -u) <plist>` 装。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "infra", "launchd")
PY = "/usr/local/bin/python3"
# (label后缀, 脚本, 参数, 时间: [(hour,minute)...] 或 间隔分钟)
ITEMS = [
    ("comfy-probe", "scripts/comfy_probe.py", [], "interval", 240),
    ("ego-sweep", "scripts/ego_sweep.py", [], "times", [(10, 15), (16, 15), (20, 15), (22, 15)]),
    ("keepalive", "scripts/platform_keepalive.py", [], "times", [(8, 5), (14, 5), (20, 5)]),
    ("verify-platforms", "scripts/verify_platforms.py", ["--no-email"], "times", [(12, 40), (18, 40)]),
    ("sph-preflight-2140", "scripts/preflight_sph.py", [], "times", [(21, 40)]),
    ("sph-preflight-1730", "scripts/preflight_sph.py", [], "times", [(17, 30)]),
    ("backend-count", "scripts/audit_backend_count.py", ["--no-email"], "times", [(21, 55)]),
    ("linseek-2358", "scripts/linseek_watch.py", [], "times", [(23, 58)]),
    ("linseek-recon-0005", "scripts/linseek_recon.py", [], "times", [(0, 5)]),
    ("collect-sph-0510", "scripts/collect_retry.py", [], "times", [(5, 10)]),
    ("collect-sph-2150", "scripts/collect_retry.py", [], "times", [(21, 50)]),
    ("collect-fans-0520", "scripts/collect_platform_fans.py", [], "times", [(5, 20)]),
    ("pulse-fresh-0805", "scripts/check_pulse_fresh.py", [], "times", [(8, 5)]),
    ("gallery-0805", "scripts/daily_gallery.py", [], "times", [(8, 5)]),
    ("queue-precheck-1750", "scripts/daily_publish.py", ["--precheck"], "times", [(17, 50)]),
    ("stage-audit", "scripts/gate_audit.py", [], "times", [(10, 5)]),
]


def plist(name, script, args, kind, spec):
    label = f"ai.videofanpai.rd.{name}"
    env = ["<key>PATH</key><string>/usr/local/bin:/usr/bin:/bin</string>",
           f"<key>DSH_LAUNCHD</key><string>1</string>"]
    if kind == "interval":
        trig = f"<key>StartInterval</key><integer>{spec*60}</integer>"
    else:
        arr = []
        for h, m in spec:
            arr.append(f"<dict><key>Hour</key><integer>{h}</integer><key>Minute</key><integer>{m}</integer></dict>")
        trig = "<key>StartCalendarInterval</key><array>" + "".join(arr) + "</array>"
    args_xml = "".join(f"<string>{a}</string>" for a in [PY, os.path.join(ROOT, script)] + args)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>{label}</string>
<key>ProgramArguments</key><array>{args_xml}</array>
<key>WorkingDirectory</key><string>{ROOT}</string>
<key>EnvironmentVariables</key><dict>{''.join(env)}</dict>
{trig}
<key>RunAtLoad</key><false/>
<key>StandardOutPath</key><string>{os.path.expanduser('~')}/.dsh/logs/launchd-{name}.log</string>
<key>StandardErrorPath</key><string>{os.path.expanduser('~')}/.dsh/logs/launchd-{name}.err.log</string>
</dict></plist>
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, script, args, kind, spec in ITEMS:
        p = os.path.join(OUT, f"ai.videofanpai.rd.{name}.plist")
        open(p, "w", encoding="utf-8").write(plist(name, script, args, kind, spec))
        print("wrote", os.path.relpath(p, ROOT))
    print("TOTAL", len(ITEMS), "→ IT: launchctl bootstrap gui/$(id -u) <plist>（装前先 launchctl bootout 旧 label）")


if __name__ == "__main__":
    main()
