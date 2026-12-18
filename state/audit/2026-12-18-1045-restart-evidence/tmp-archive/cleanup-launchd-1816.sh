#!/bin/bash
set -u
PROJ="/Users/yimingliu/视频翻拍公司"
cd "$PROJ" || exit 1
LOG="$PROJ/state/login-health.log"
TARGET=$(date -j -f "%Y-%m-%d %H:%M:%S" "$(date +%Y-%m-%d) 18:16:30" +%s)
NOW=$(date +%s); [ "$TARGET" -gt "$NOW" ] && sleep $((TARGET - NOW))
UID_NUM=$(id -u)
launchctl bootout "gui/$UID_NUM/ai.videofanpai.sph-login-recover" 2>/dev/null
rm -f "$HOME/Library/LaunchAgents/ai.videofanpai.sph-login-recover.plist" "$HOME/Library/LaunchAgents/ai.videofanpai.cleanup-1816.plist"
printf '%s\tLAUNCHD_CLEANUP lead(9d95e6d2)：18:16:30 自动 bootout 并删 plist `ai.videofanpai.sph-login-recover`（18:15 deadline 后防下次登录误跑）。\n' "$(date -u '+%Y-%m-%dT%H:%M:%S+00:00')" >> "$LOG"
launchctl bootout "gui/$UID_NUM/ai.videofanpai.cleanup-1816" 2>/dev/null
exit 0
