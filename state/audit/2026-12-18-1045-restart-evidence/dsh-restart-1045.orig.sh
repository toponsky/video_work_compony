#!/bin/bash
# 2026-12-18 10:45 受控重启（CFO 授权，执行人 da742135）
set -u
LOG=/tmp/dsh-restart-1045.log
echo "=== $(date '+%F %T') restart script start ===" >> "$LOG"
TARGET=$(date -j -f "%Y-%m-%d %H:%M:%S" "$(date +%Y-%m-%d) 10:47:40" +%s)
NOW=$(date +%s)
if [ "$TARGET" -gt "$NOW" ]; then sleep $((TARGET - NOW)); fi
echo "=== $(date '+%F %T') kickstart gui/$(id -u)/ai.dsh.web ===" >> "$LOG"
launchctl kickstart -k "gui/$(id -u)/ai.dsh.web" >> "$LOG" 2>&1
echo "=== $(date '+%F %T') kickstart rc=$? ===" >> "$LOG"
