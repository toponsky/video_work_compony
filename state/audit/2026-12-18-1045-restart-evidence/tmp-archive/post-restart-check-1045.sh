#!/bin/bash
# 10:45–11:00 IT 受控重启 DSH 后自动复核：LaunchAgent 看守是否存活 / space / 登录页 / lock / preflight；
# 被波及则 kickstart 重起并 alert；结果写 login-health + /tmp 日志。
# EVENT CLOSED 2026-12-18T15:00Z：10:45 重启事故已收口（见 state/audit/2026-12-18-1045-restart-postmortem.md）。
# 本脚本由 launchctl submit 触发过保活重跑；禁止再次被定时器/launchd 误跑。确需复跑：FORCE_EVENT_1045=1。
if [ "${FORCE_EVENT_1045:-0}" != "1" ]; then echo "EVENT_CLOSED 10:45 restart event finished; refusing to run (set FORCE_EVENT_1045=1 to override)"; exit 0; fi
set -u
export PATH="/Users/yimingliu/bin:/usr/local/bin:/opt/homebrew/bin:/Users/yimingliu/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
PROJ="/Users/yimingliu/视频翻拍公司"
cd "$PROJ" || exit 1
LOG="$PROJ/state/login-health.log"
JL=/tmp/post-restart-check-1045.log
OLD_DSH="61906"
echo "=== $(date '+%F %T') start old_dsh=$OLD_DSH ===" >> "$JL"
TARGET=$(date -j -f "%Y-%m-%d %H:%M:%S" "$(date +%Y-%m-%d) 10:45:30" +%s)
NOW=$(date +%s)
[ "$TARGET" -gt "$NOW" ] && sleep $((TARGET - NOW))
echo "$(date '+%H:%M:%S') armed, waiting for dsh restart" >> "$JL"
DEADLINE=$(( $(date +%s) + 1300 ))
NEW=""
CHANGED=0
while [ "$(date +%s)" -lt "$DEADLINE" ]; do
  NEW=$(ps -Ao pid,command | grep 'dsh --profile' | grep -v grep | awk '{print $1}' | head -1)
  if [ -n "$NEW" ] && [ "$NEW" != "$OLD_DSH" ]; then
    echo "$(date '+%H:%M:%S') dsh restarted old=$OLD_DSH new=$NEW" >> "$JL"; CHANGED=1; break
  fi
  sleep 5
done
if [ "$CHANGED" -eq 0 ]; then echo "$(date '+%H:%M:%S') no restart detected by deadline" >> "$JL"; fi
sleep 10
STAMP=$(date -u '+%Y-%m-%dT%H:%M:%S+00:00')
# 1) watcher
WDEAD=0
if pgrep -f 'sph_login_recover.py' >/dev/null; then
  WPID=$(pgrep -f 'sph_login_recover.py' | head -1)
  WSTATE="alive(pid=$WPID)"
else
  WDEAD=1; WSTATE="dead->kickstart"
  launchctl kickstart -k "gui/$(id -u)/ai.videofanpai.sph-login-recover" >> "$JL" 2>&1
  sleep 6
  if pgrep -f 'sph_login_recover.py' >/dev/null; then WSTATE="restarted(pid=$(pgrep -f 'sph_login_recover.py' | head -1))"; else WSTATE="restart_FAILED"; fi
fi
echo "$(date '+%H:%M:%S') watcher: $WSTATE" >> "$JL"
# 2) space + page url
SP=$(python3 scripts/ego_spaces.py 2>&1 | grep -c 'sph-login-qr' || true)
PURL=$(python3 - <<'PY' 2>/dev/null
import subprocess
JS = '''(async () => { try { const list = await listTaskSpaces(); const arr = Array.isArray(list) ? list : (list?.spaces ?? []); const s = arr.find(x => x.name === "sph-login-qr"); if (!s) { console.log("NOSPACE"); return; } const t = await taskSpace(s.id ?? s.taskId); const ps = await t.pages(); console.log("URL:" + (ps[0] ? await ps[0].url() : "NOPAGE")); } catch(e) { console.log("ERR:" + String(e).slice(0,80)); } })();'''
r = subprocess.run(["ego-browser","nodejs"], input=JS, capture_output=True, text=True, timeout=60)
out=(r.stdout or "")+(r.stderr or "")
for l in out.splitlines():
    if l.startswith("URL:") or l.startswith("NOSPACE") or l.startswith("NOPAGE") or l.startswith("ERR:"):
        print(l[:130]); break
PY
)
echo "$(date '+%H:%M:%S') space_count=$SP page_url=$PURL" >> "$JL"
# 3) lock + preflight
LOCKEXP=$(grep '^expires=' state/locks/sph-login-owner.lock | tail -1)
PF=$(python3 scripts/preflight_sph.py 2>&1 | tail -1)
echo "$(date '+%H:%M:%S') lock=$LOCKEXP preflight=$PF" >> "$JL"
# 4) log + optional alert
printf '%s\tPOSTRESTART_CHECK lead(LaunchAgent postrestart-check)：dsh old=%s new=%s changed=%s；watcher=%s；space_count=%s page=%s；lock末条=%s；preflight=%s。\n' "$STAMP" "$OLD_DSH" "${NEW:-?}" "$CHANGED" "$WSTATE" "$SP" "$PURL" "$LOCKEXP" "$PF" >> "$LOG"
if [ "$WDEAD" -eq 1 ] || [ "$SP" = "0" ]; then
  python3 scripts/alert.py --level urgent --title "10:45 重启后复核：看守/登录页异常" --body "POSTRESTART_CHECK：watcher=$WSTATE；space_count=$SP；page=$PURL；lock=$LOCKEXP；preflight=$PF（详见 /tmp/post-restart-check-1045.log 与 login-health）" >> "$JL" 2>&1
fi
echo "DONE $(date '+%H:%M:%S')" >> "$JL"
