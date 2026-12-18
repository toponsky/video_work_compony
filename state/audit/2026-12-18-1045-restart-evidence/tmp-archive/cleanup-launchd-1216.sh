#!/bin/bash
# 12:16:30 清理：unload 12:15 deadline 已结束的看守 + postrestart-check，删两个 plist，留痕。
set -u
PROJ="/Users/yimingliu/视频翻拍公司"
cd "$PROJ" || exit 1
LOG="$PROJ/state/login-health.log"
JL=/tmp/cleanup-launchd-1216.log
TARGET=$(date -j -f "%Y-%m-%d %H:%M:%S" "$(date +%Y-%m-%d) 12:16:30" +%s)
NOW=$(date +%s)
[ "$TARGET" -gt "$NOW" ] && sleep $((TARGET - NOW))
UID_NUM=$(id -u)
echo "=== $(date '+%F %T') cleanup start ===" >> "$JL"
for L in ai.videofanpai.sph-login-recover ai.videofanpai.postrestart-check; do
  launchctl bootout "gui/$UID_NUM/$L" >> "$JL" 2>&1
  rm -f "$HOME/Library/LaunchAgents/$L.plist"
  echo "$(date '+%H:%M:%S') bootout+rm $L" >> "$JL"
done
# 记录残留看守/进程
PG=$(pgrep -fl 'sph_login_recover|sph-last-code' 2>/dev/null | head -3 | tr '\n' ';' || true)
printf '%s\tLAUNCHD_CLEANUP lead(session-9d95e6d2)：12:16:30 已 bootout 并删 plist `ai.videofanpai.sph-login-recover` 与 `ai.videofanpai.postrestart-check`（12:15 deadline 后防下次登录误跑）；残留进程=[%s]；如 12:15 未恢复：12:30 降级 dy+xhs+partial，扫后补 sph。\n' "$(date -u '+%Y-%m-%dT%H:%M:%S+00:00')" "${PG:-none}" >> "$LOG"
echo "DONE" >> "$JL"
# 自 bootout
launchctl bootout "gui/$UID_NUM/ai.videofanpai.cleanup-1215" >> "$JL" 2>&1
exit 0
