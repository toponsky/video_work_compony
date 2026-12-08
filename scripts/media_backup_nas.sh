#!/usr/bin/env bash
# 媒体（视频/音频/图片/成片）备份到 NAS。不进 Git。
# NAS: toponsky@192.168.178.20:~/视频翻拍公司   （Synology SuperSyno）
#
# 为什么用 tar 不用 rsync：NAS 的 rsync 在 4000+ 文件时会 io_read 报错（RC=11），
# 单文件和 tar 流都正常；这里走 tar 流，稳定。
#
# 用法：
#   bash scripts/media_backup_nas.sh            # 全量（约 11GB / 15-25 分钟）
#   bash scripts/media_backup_nas.sh assets     # 只备份某个目录
#   bash scripts/media_backup_nas.sh --cleanup  # 备份前先按 CFO 2026-12-08 规则清 NAS（先 dry-run 再删，日志 state/nas-cleanup.log）
set -euo pipefail
SRC="/Users/yimingliu/视频翻拍公司"
NAS="toponsky@192.168.178.20"
DST='~/视频翻拍公司'
CLEANUP=0
ARGS=()
for a in "$@"; do
  case "$a" in
    --cleanup) CLEANUP=1 ;;
    *) ARGS+=("$a") ;;
  esac
done
DIRS=("${ARGS[@]+"${ARGS[@]}"}"); [ ${#DIRS[@]} -eq 0 ] && DIRS=(content/output assets projects)

# NAS 空间清理（CFO 2026-12-08 规则）：先 dry-run 写日志，再按需真删
echo "→ 清理预检（dry-run） $(date '+%H:%M:%S')"
bash "$SRC/scripts/nas_cleanup.sh" || true
if [ "$CLEANUP" = "1" ]; then
  echo "→ 清理执行（--apply） $(date '+%H:%M:%S')"
  bash "$SRC/scripts/nas_cleanup.sh" --apply || true
fi

ssh -o BatchMode=yes "$NAS" "mkdir -p $DST"
for d in "${DIRS[@]}"; do
  echo "→ $d  $(date '+%H:%M:%S')"
  tar cf - -C "$SRC" "$d" | ssh -o BatchMode=yes "$NAS" "mkdir -p $DST && tar xf - -C $DST"
  echo "  done $(date '+%H:%M:%S')"
done
echo "完成 $(date '+%F %T')"
