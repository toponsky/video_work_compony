#!/bin/bash
# 启动视频号扫码看守，**脱离 DSH 进程组**（2026-12-18 教训：launchctl kickstart -k ai.dsh.web 会连带杀掉
# 之前 nohup 起的 PPID=1 看守 sph_login_recover.py）。
# 用 `launchctl submit` 建独立 transient job（label ai.videostats.sph-login-watch），DSH 重启不影响。
#
# ⚠️ 2026-12-18 10:50 重启风暴教训：`launchctl submit` 建的是 **KeepAlive** job（进程退出后 launchd 每 ~10s
# 重跑；实测 12s 内 runs=2）。守护进程到点（--deadline）或恢复后正常退出会被无限重启 → 必须自我移除。
# 这里用 wrapper：看守退出后立刻 `launchctl remove "$LABEL"`；已实测 16s 内只跑 1 次且 job 消失。
# 一次性脚本（重启/核对/告警）**禁止**用 `launchctl submit`；用 `launchctl kickstart -k` 或 KeepAlive=false 的 plist。
# 用法： scripts/start_sph_login_watch.sh --deadline 2026-12-18T12:15 --publish-start 2026-12-18T08:30
set -u
PROJ=/Users/yimingliu/视频翻拍公司
PY=/Library/Frameworks/Python.framework/Versions/3.11/Resources/Python.app/Contents/MacOS/Python
LABEL=ai.videostats.sph-login-watch
launchctl remove "$LABEL" 2>/dev/null
ARGS=""
for a in "$@"; do ARGS+=$(printf ' %q' "$a"); done
# $ARGS 已按 shell 规则转义，交给 /bin/bash -c 重新解析；看守退出后 wrapper 自删 job，避免 KeepAlive 每 10s 重跑。
CMD="\"$PY\" \"$PROJ/scripts/sph_login_recover.py\"$ARGS; launchctl remove \"$LABEL\" >/dev/null 2>&1; true"
launchctl submit -l "$LABEL" -- /bin/bash -c "$CMD"
sleep 1
launchctl list | grep -q "$LABEL" && echo "SUBMITTED $LABEL ($*)" || echo "SUBMIT_FAIL $LABEL"
