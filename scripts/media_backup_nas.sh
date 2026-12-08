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
set -euo pipefail
SRC="/Users/yimingliu/视频翻拍公司"
NAS="toponsky@192.168.178.20"
DST='~/视频翻拍公司'
DIRS=("$@"); [ ${#DIRS[@]} -eq 0 ] && DIRS=(content/output assets projects)

ssh -o BatchMode=yes "$NAS" "mkdir -p $DST"
for d in "${DIRS[@]}"; do
  echo "→ $d  $(date '+%H:%M:%S')"
  tar cf - -C "$SRC" "$d" | ssh -o BatchMode=yes "$NAS" "mkdir -p $DST && tar xf - -C $DST"
  echo "  done $(date '+%H:%M:%S')"
done
echo "完成 $(date '+%F %T')"
