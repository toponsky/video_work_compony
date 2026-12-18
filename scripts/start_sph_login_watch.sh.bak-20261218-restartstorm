#!/bin/bash
# 启动视频号扫码看守，**脱离 DSH 进程组**（2026-12-18 教训：launchctl kickstart -k ai.dsh.web 会连带杀掉
# 之前 nohup 起的 PPID=1 看守 sph_login_recover.py）。
# 用 `launchctl submit` 建独立 transient job（label ai.videostats.sph-login-watch），DSH 重启不影响。
# 用法： scripts/start_sph_login_watch.sh --deadline 2026-12-18T12:15 --publish-start 2026-12-18T08:30
set -u
PROJ=/Users/yimingliu/视频翻拍公司
PY=/Library/Frameworks/Python.framework/Versions/3.11/Resources/Python.app/Contents/MacOS/Python
LABEL=ai.videostats.sph-login-watch
launchctl remove "$LABEL" 2>/dev/null
launchctl submit -l "$LABEL" -- "$PY" "$PROJ/scripts/sph_login_recover.py" "$@"
sleep 1
launchctl list | grep -q "$LABEL" && echo "SUBMITTED $LABEL ($*)" || echo "SUBMIT_FAIL $LABEL"
