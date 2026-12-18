#!/bin/bash
# 10:45 受控重启后核对：new pid/4096/restart.log/RSS/看守/lock/armed/dsh_watch；写 audit + login-health
# EVENT CLOSED 2026-12-18T15:00Z：10:45 重启事故已收口（见 state/audit/2026-12-18-1045-restart-postmortem.md）。
# 本脚本由 launchctl submit 触发过保活重跑；禁止再次被定时器/launchd 误跑。确需复跑：FORCE_EVENT_1045=1。
if [ "${FORCE_EVENT_1045:-0}" != "1" ]; then echo "EVENT_CLOSED 10:45 restart event finished; refusing to run (set FORCE_EVENT_1045=1 to override)"; exit 0; fi
set -u
PROJ=/Users/yimingliu/视频翻拍公司
cd "$PROJ" || exit 1
OLD=61906
LOG=/tmp/dsh-postrestart-1045.log
echo "=== $(date '+%F %T') postcheck start old=$OLD ===" >> "$LOG"
NEW=""
for i in $(seq 1 75); do
  NEW=$(ps -Ao pid,command | grep 'dsh --profile web' | grep -v grep | awk '{print $1}' | head -1)
  if [ -n "$NEW" ] && [ "$NEW" != "$OLD" ]; then break; fi
  sleep 2
done
sleep 10
STAMP=$(date -u '+%Y-%m-%dT%H:%M:%S+00:00')
if [ -n "$NEW" ] && [ "$NEW" != "$OLD" ]; then
  CMD=$(ps -o command= -p "$NEW" | head -1)
  RSSKB=$(ps -o rss= -p "$NEW" | tr -d ' ')
  RSSMB=$(( ${RSSKB:-0} / 1024 ))
  ET=$(ps -o etime= -p "$NEW" | tr -d ' ')
  HEAP=$(printf '%s' "$CMD" | grep -o -- '--max-old-space-size=[0-9]*' | head -1)
  RL=$(tail -n 20 ~/.dsh/restart.log 2>/dev/null | grep -c 'start-dsh.sh (launchd) start')
  W=$(pgrep -f 'sph_login_recover.py' | head -1)
  LOCK=$(grep '^expires=' state/locks/sph-login-owner.lock | tail -1)
  ARMED=$(python3 - <<'PY' 2>/dev/null
import json,os
d=json.load(open(os.path.expanduser('~/.dsh/storages/schedule.json')))
tasks=list(d['tables']['tasks'].values())
future=[v for v in tasks if ((v.get('record') or {}).get('scheduledAt') or '')>'2026-12-18T10:45:00.000Z']
s1230=any(((v.get('record') or {}).get('scheduledAt') or '')=='2026-12-18T12:30:00.000Z' for v in tasks)
s1800=any(((v.get('record') or {}).get('scheduledAt') or '')=='2026-12-18T18:00:00.000Z' for v in tasks)
print(f'future={len(future)} 12:30={s1230} 18:00={s1800}')
PY
)
  STATE=$(tail -1 state/audit/dsh-watch.log 2>/dev/null)
  RESULT=OK
  [ -z "$HEAP" ] && RESULT=FAIL_NO_4096
  [ -z "$W" ] && RESULT=FAIL_WATCHER_DEAD
else
  RESULT=FAIL_NO_RESTART; CMD=""; RSSMB="?"; ET="?"; HEAP=""; RL=0; W=""; LOCK=""; ARMED=""; STATE=""; NEW="?"
fi
printf '%s\tPOSTRESTART_EXECUTOR da742135：old=61906 new=%s %s；heap=%s；RSS=%sMB etime=%s；restart.log新start=%s；看守69065=%s；lock=%s；armed=%s；dsh_watch末行=%s\n' "$STAMP" "$NEW" "$RESULT" "${HEAP:-none}" "${RSSMB:-?}" "${ET:-?}" "${RL:-0}" "${W:-DEAD}" "${LOCK:-?}" "${ARMED:-?}" "${STATE:-?}" >> state/login-health.log
{
  echo ""
  echo "## 8. 重启后自动核对（POSTRESTART_EXECUTOR，$STAMP）"
  echo "- old pid=61906 → new pid=${NEW:-?}；结果=${RESULT}"
  echo "- heap=${HEAP:-none}；RSS=${RSSMB:-?}MB；etime=${ET:-?}"
  echo "- restart.log 最近 20 行 start 行数=${RL:-0}；看守 69065=${W:-DEAD}"
  echo "- lock 末条=${LOCK:-?}；armed=${ARMED:-?}"
  echo "- dsh_watch 末行=${STATE:-?}"
  echo ""
} >> state/audit/2026-12-18-1045-restart.md
echo "$(date '+%H:%M:%S') done new=$NEW result=$RESULT" >> "$LOG"
if [ "$RESULT" != "OK" ]; then
  python3 scripts/alert.py --level urgent --title "10:45 重启后核对异常" --body "POSTRESTART_EXECUTOR：result=$RESULT；new=$NEW；heap=${HEAP:-none}；RSS=${RSSMB:-?}MB；watcher=${W:-DEAD}；详见 state/audit/2026-12-18-1045-restart.md 与 /tmp/dsh-postrestart-1045.log" >> "$LOG" 2>&1
fi
