#!/usr/bin/env bash
# NAS 空间清理（CFO 2026-12-08 规则，转达自 Owner）
#
# 允许清理：
#   · content/output/_scrapped/                —— 全部
#   · projects/*/clips/                        —— 只删 7 天以上的文件
#   · projects/*/*-frames/、research/refs/*-frames/ —— 只删 7 天以上的帧
#   · content/output/<slug>/final*.mp4         —— 90 天以上的成片（只留 qc.json + 封面）
# 禁止清理：近 7 天成片、assets/、projects/*/qc.json、任何 .db
#
# 用法：
#   bash scripts/nas_cleanup.sh            # dry-run：只统计 + 打印，写日志
#   bash scripts/nas_cleanup.sh --apply    # 真删（先跑过 dry-run 再用）
set -uo pipefail

NAS="toponsky@192.168.178.20"
MODE="${1:-}"
APPLY=0
[ "$MODE" = "--apply" ] && APPLY=1

LOG_DIR="$(cd "$(dirname "$0")/.." && pwd)/state"
LOG="$LOG_DIR/nas-cleanup.log"
mkdir -p "$LOG_DIR"

REMOTE=$(cat <<'REMOTE_EOF'
ROOT="$HOME/视频翻拍公司"
APPLY="__APPLY__"
gb() { awk '{s+=$1; n++} END {printf "%.2f GB / %d 个文件", s/1073741824, n}'; }
run() {   # $1=描述, 其余=find 参数
  local desc="$1"; shift
  local list
  list=$(find "$@" -type f 2>/dev/null)
  local n; n=$(printf '%s' "$list" | grep -c . || true)
  local size; size=$(printf '%s\n' "$list" | grep . | xargs -r stat -c '%s' 2>/dev/null | gb)
  echo "## $desc：$n 个文件，$size"
  if [ "$APPLY" = "1" ] && [ "$n" -gt 0 ]; then
    printf '%s\n' "$list" | while read -r f; do [ -n "$f" ] && rm -f -- "$f"; done
    echo "   已删除"
  fi
}

echo "## 规则 1：content/output/_scrapped/（全部）"
run "scrapped" "$ROOT/content/output/_scrapped"

echo "## 规则 2：projects/*/clips/ 里 7 天以上的"
run "clips>7d" "$ROOT" -path "*/projects/*/clips/*" -mtime +7

echo "## 规则 3：帧序列 7 天以上的"
run "frames>7d" "$ROOT" \( -path "*/projects/*/*-frames/*" -o -path "*/research/refs/*-frames/*" \) -mtime +7

echo "## 规则 4：90 天以上的成片（qc.json / 封面保留）"
run "finals>90d" "$ROOT/content/output" -maxdepth 2 -name 'final*.mp4' -mtime +90

echo "## 保护项自检（这些不该出现在上面任何一条里）"
for p in "$ROOT/assets" "$ROOT/content/output"; do
  echo "   $p 存在=$([ -d "$p" ] && echo yes || echo no)"
done
REMOTE_EOF
)

echo "== NAS 清理 $([ $APPLY -eq 1 ] && echo '【真删】' || echo '【dry-run】') $(date '+%F %T') ==" | tee -a "$LOG"
OUT=$(ssh -o BatchMode=yes -o ConnectTimeout=10 "$NAS" "APPLY=$APPLY; $(printf '%s' "$REMOTE" | sed "s/__APPLY__/$APPLY/")" 2>&1)
printf '%s\n' "$OUT" | tee -a "$LOG"
echo "== 结束 $(date '+%F %T') ==" | tee -a "$LOG"
