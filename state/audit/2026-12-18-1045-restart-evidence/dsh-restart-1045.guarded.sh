#!/bin/bash
# 2026-12-18 10:45 受控重启（CFO 授权，执行人 da742135）
# 2026-12-18 15:00 lead-28adf745: 防误重跑 guard（原文件备份 /tmp/dsh-restart-1045.sh.orig-20261218-1455）
# 事故：此脚本曾被 `launchctl submit` 交给 launchd 保活，每 ~10s 重跑一次，793 次 kickstart 打断 DSH。
set -u
LOG=/tmp/dsh-restart-1045.log
echo "=== $(date '+%F %T') restart script start ===" >> "$LOG"
TARGET=$(date -j -f "%Y-%m-%d %H:%M:%S" "$(date +%Y-%m-%d) 10:47:40" +%s)
NOW=$(date +%s)
if [ $((NOW - TARGET)) -gt 120 ] && [ "${FORCE_RESTART_1045:-0}" != "1" ]; then
  echo "=== $(date '+%F %T') REFUSE: target 10:47:40 passed $(( (NOW-TARGET)/60 ))min ago; one-shot guard (set FORCE_RESTART_1045=1 to override) ===" >> "$LOG"
  exit 0
fi
if [ "$TARGET" -gt "$NOW" ]; then sleep $((TARGET - NOW)); fi
echo "=== $(date '+%F %T') kickstart gui/$(id -u)/ai.dsh.web ===" >> "$LOG"
launchctl kickstart -k "gui/$(id -u)/ai.dsh.web" >> "$LOG" 2>&1
echo "=== $(date '+%F %T') kickstart rc=$? ===" >> "$LOG"
