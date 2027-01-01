#!/bin/bash
# 2026-12-18 22:05 DSH 受控重启（CFO D-20261218-08：22:00–22:20 低峰一次；避开 22:30 建队 / 23:30 夜班 / 00:35 快照）
# 由正式 LaunchAgent `ai.videostats.dsh-restart-2205` 一次性触发（StartCalendarInterval 12-18 22:04）。
# 规则：只用 `launchctl kickstart -k gui/502/ai.dsh.web`（restart-dsh.sh 统一入口，含 90s 节流）；绝不用 launchctl submit。
# 检查顺序：风暴旗标/近 10 分钟重启 ≥2 → SKIP_STORM；在飞进程 → SKIP_BUSY；持锁 → SKIP_BUSY；
# 通过 → 飞书 normal 预告 → sleep LEAD(默认300s) → restart-dsh.sh → 核 4096/restart.log/armed/preflight → 回报 → 自卸 job。
# 2027-01-01：加发布/起渲保护窗（命中即跳过）；预告默认提前 5min；新槽建议 11:30 / 20:45–21:30（避 20:30–20:40 快照）。
set -u
PROJ=/Users/yimingliu/视频翻拍公司
UID_N=502
LOG="$PROJ/state/audit/2026-12-18-2205-restart.log"
RESTARTLOG="$HOME/.dsh/restart.log"
CHECK_ONLY=0
[ "${1:-}" = "--check" ] && CHECK_ONLY=1

log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*"; }
[ "$CHECK_ONLY" = "1" ] && { LOG=/dev/stdout; }
exec >>"$LOG" 2>&1
log "=== dsh_restart_2205 start (check_only=$CHECK_ONLY) ==="
if [ "$CHECK_ONLY" != "1" ] && [ -f "$PROJ/state/locks/dsh-restart-2205.done" ]; then log "DONE already (skip)"; exit 0; fi
# 2026-12-18 CFO：21:00 值班单点 kickstart 成功后，22:04–22:19 槽自动停（不重跑）
if [ "$CHECK_ONLY" != "1" ] && grep -qE "^=== 2026-12-18T(21|22|23):[0-9]{2}:[0-9]{2}Z start-dsh\.sh \(launchd\) start ===" "$RESTARTLOG" 2>/dev/null; then
  log "SKIP: restart already happened after 21:00 ($(grep -E '^=== 2026-12-18T(21|22|23):' "$RESTARTLOG" | tail -1))"
  for L in ai.videostats.dsh-restart-2059 ai.videostats.dsh-restart-2205 ai.videostats.dsh-restart-2343 ai.videostats.dsh-restart-2008 ai.videostats.dsh-restart-2410 ai.videostats.dsh-restart-1024 ai.videostats.dsh-restart-2508 ai.videostats.dsh-restart-2019 ai.videostats.dsh-restart-2015 ai.videostats.dsh-restart-2815 ai.videostats.dsh-restart-2915 ai.videostats.dsh-restart-3015 ai.videostats.dsh-restart-3005 ai.videostats.dsh-restart-3115 ai.videostats.dsh-restart-1130; do launchctl bootout "gui/$UID_N/$L" 2>/dev/null || true; done
  exit 0
fi

# 0) 发布/起渲保护窗（2027-01-01 CFO/值班令）：12:20–12:30、17:50–18:00、19:45–20:15、22:20–23:00
#    命中 → 跳过（等下一个安全槽，建议 11:30 或 20:45–21:30）；DSH_RESTART_FORCE=1 可强制（>3.5 紧急且已通知值班+夜班）
WIN=$(python3 - "$PROJ" <<'PY'
import datetime
hm = datetime.datetime.now().strftime('%H:%M')
for a, b in (('12:20', '12:30'), ('17:50', '18:00'), ('19:45', '20:15'), ('22:20', '23:00')):
    if a <= hm <= b:
        print(a + '-' + b); break
PY
)
if [ -n "$WIN" ] && [ "${DSH_RESTART_FORCE:-0}" != "1" ] && [ "$CHECK_ONLY" != "1" ]; then
  log "SKIP_WINDOW $WIN（发布/起渲保护窗；等下一安全槽；紧急强制 DSH_RESTART_FORCE=1）"
  python3 "$PROJ/scripts/alert.py" --level normal --title "DSH 重启跳过（保护窗）" \
    --body "当前 $WIN 为发布/起渲保护窗（12:20–12:30 / 17:50–18:00 / 19:45–20:15 / 22:20–23:00）；已跳过，等下一安全槽（建议 11:30 或 20:45–21:30）。" >/dev/null 2>&1 || true
  exit 0
fi

# 1) 风暴旗标 / 最近 10 分钟 start-dsh 次数 ≥2
if [ -f "$PROJ/state/locks/dsh-restart-storm.flag" ]; then log "SKIP_STORM flag exists"; exit 9; fi
N10=$(python3 - <<'PY'
import datetime, re, os
p = os.path.expanduser("~/.dsh/restart.log")
now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
cut = now - datetime.timedelta(minutes=10)
n = 0
try:
    for ln in open(p, encoding="utf-8", errors="ignore"):
        m = re.match(r"^=== (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z start-dsh\.sh \(launchd\) start ===", ln)
        if m:
            try:
                t = datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S")
                if t >= cut: n += 1
            except Exception: pass
except Exception: pass
print(n)
PY
)
log "restarts_last_10min=$N10"
[ "${N10:-0}" -ge 2 ] && { log "SKIP_STORM restarts_last_10min=$N10"; exit 9; }

# 2) 在飞进程（清单 A）
BUSY=$(python3 "$PROJ/scripts/dsh_inflight.py" 2>/dev/null | head -3)   # 2026-12-22：只认真 python/ffmpeg（bash -c 延时常带脚本名文本 → 误判 SKIP_BUSY）
if [ -n "$BUSY" ]; then log "SKIP_BUSY proc=$BUSY"; exit 8; fi

# 3) 持锁（清单 B）：publish locks / decisions.lock / linseek lock 被进程打开
HELD=$(lsof -nP 2>/dev/null | grep -E "$PROJ/state/locks/(publish-$(date +%F)-|decisions\.lock|linseek)|$PROJ/state/linseek-cost.json" | head -2)
if [ -n "$HELD" ]; then log "SKIP_BUSY lock=$HELD"; exit 8; fi

# 4) GPU gate（若存在且 held=true → busy）
if [ -f "$PROJ/state/gpu-gate.json" ] && grep -q '"held"[[:space:]]*:[[:space:]]*true' "$PROJ/state/gpu-gate.json" 2>/dev/null; then
  log "SKIP_BUSY gpu_gate held"; exit 8; fi

log "CHECKS_OK (no busy) — proceeding"
if [ "$CHECK_ONLY" = "1" ]; then
  log "CHECK_ONLY done (no notify/restart)"; exit 0
fi

RSS=$(ps -Ao rss=,command= | grep "dsh --profile web" | grep -v grep | awk '{printf "%.0f", $1/1024}' | head -1)
log "pre-restart RSS=${RSS}MB"

# 5) 预告（飞书 normal；默认提前 300s=5 分钟，2027-01-01 值班/夜班要求先通知；DSH_RESTART_LEAD 可调）
LEAD=${DSH_RESTART_LEAD:-300}
case "$LEAD" in ''|*[!0-9]*) LEAD=300;; esac
log "PRE-NOTIFY lead=${LEAD}s（飞书 normal；值班/夜班需在此时段收尾 timer/链）"
python3 "$PROJ/scripts/alert.py" --level normal --title "DSH 受控重启（自动）" \
  --body "在飞检查通过；RSS=${RSS}MB；约 ${LEAD}s 后 kickstart -k gui/$UID_N/ai.dsh.web（预计 20s 中断，会话可恢复；会话内 timer/链会被打断，渲染链 ppid=1/LaunchAgent 不受影响）。值班/夜班请收尾；已避保护窗 12:20–12:30/17:50–18:00/19:45–20:15/22:20–23:00。" >/dev/null 2>&1 || true
sleep "$LEAD"

# 6) 重启（统一入口，含 90s 节流 + 新 pid/API 验证）
OUT=$(bash "$HOME/dsh-gateway/scripts/restart-dsh.sh" 2>&1)
RC=$?
log "restart-dsh rc=$RC output=$(echo "$OUT" | tr '\n' ' ' | cut -c1-300)"

# 7) 重启后核对
sleep 3
PID=$(ps -Ao pid=,command= | grep "dsh --profile web" | grep -v grep | awk '{print $1}' | head -1)
CMDLINE=$(ps -Ao pid=,command= | grep "dsh --profile web" | grep -v grep | head -1)
HAS4096=no; echo "$CMDLINE" | grep -q -- "--max-old-space-size=4096" && HAS4096=yes
RESTART_LINE=$(grep "start-dsh.sh (launchd) start" "$RESTARTLOG" | tail -1)
ARMED=$(cd "$PROJ" && python3 - <<'PY'
import json, os
d = json.load(open(os.path.expanduser("~/.dsh/storages/schedule.json")))
need = ["今晚生产单", "20:35", "每日经营汇报", "建队列", "日终入账", "LinSeek 日边界快照（00:02", "LinSeek 对账", "视频数据采集（05:00", "12h 播放快照（06:10", "发布前登录自检（08:00", "每日发布-08:30"]
found = {}
for k, v in d["tables"]["tasks"].items():
    r = v.get("record") or {}
    t = r.get("title", "")
    for key in need:
        if key in t:
            found.setdefault(key, r.get("scheduledAt"))
print(" ".join(f"{k}={v}" for k, v in found.items()) or "NONE")
PY
)
PRE=$(cd "$PROJ" && python3 scripts/preflight_sph.py 2>&1 | tail -1)
WATCH=$(pgrep -fl sph_login_recover | head -1 || true)
LOCK=$(ls "$PROJ/state/locks/sph-login-owner.lock" 2>/dev/null && grep -h expires "$PROJ/state/locks/sph-login-owner.lock" | tail -1)
RSS2=$(ps -Ao rss=,command= | grep "dsh --profile web" | grep -v grep | awk '{printf "%.0f", $1/1024}' | head -1)
log "POST pid=$PID has4096=$HAS4096 rss=${RSS2}MB restart_line=[$RESTART_LINE] watch=[$WATCH] lock=[$LOCK]"
log "POST preflight=$PRE"
log "POST armed=$ARMED"
if [ "$HAS4096" = "yes" ] && [ -n "$PID" ]; then
  python3 "$PROJ/scripts/alert.py" --level normal --title "DSH 受控重启完成" \
    --body "新 pid=$PID（4096 ✓）RSS=${RSS2}MB；restart.log=$RESTART_LINE；preflight=${PRE}；watch=$WATCH" >/dev/null 2>&1 || true
  log "RESULT OK"
  touch "$PROJ/state/locks/dsh-restart-2205.done"
else
  python3 "$PROJ/scripts/alert.py" --level urgent --title "DSH 受控重启异常" \
    --body "有 4096=$HAS4096 pid=$PID；看 $LOG 与 ~/dsh-gateway/web-3080.log" >/dev/null 2>&1 || true
  log "RESULT FAIL"
fi
# 8) 自卸：一次性 job 跑完即卸（20:59 提前槽 与 22:05 槽共用本脚本；两个 label 都卸，避免明天/今晚再触发）
for L in ai.videostats.dsh-restart-2059 ai.videostats.dsh-restart-2205 ai.videostats.dsh-restart-2343 ai.videostats.dsh-restart-2008 ai.videostats.dsh-restart-2410 ai.videostats.dsh-restart-1024 ai.videostats.dsh-restart-2508 ai.videostats.dsh-restart-2019 ai.videostats.dsh-restart-2015 ai.videostats.dsh-restart-2815 ai.videostats.dsh-restart-2915 ai.videostats.dsh-restart-3015 ai.videostats.dsh-restart-3005 ai.videostats.dsh-restart-3115 ai.videostats.dsh-restart-1130; do
  launchctl bootout "gui/$UID_N/$L" 2>/dev/null || true
done
log "=== dsh_restart_2205 done ==="
