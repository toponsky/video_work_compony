#!/usr/bin/env bash
# 媒体（视频/音频/图片）备份到 NAS；不进 Git。
# NAS: toponsky@192.168.178.20:~/视频翻拍公司
# 用法：bash scripts/media_backup_nas.sh [--dry]
set -euo pipefail
SRC="/Users/yimingliu/视频翻拍公司"
DST="toponsky@192.168.178.20:~/视频翻拍公司/"
OPTS=(-az --delete --info=stats2 --exclude '*.json' --exclude '*.md' --exclude '*.py')
if [[ "${1:-}" == "--dry" ]]; then OPTS+=(-n); fi
for d in content/output assets projects; do
  echo "→ $d"
  rsync "${OPTS[@]}" "$SRC/$d/" "$DST$d/"
done
echo "完成：$(date '+%F %T')"
