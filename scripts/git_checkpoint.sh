#!/usr/bin/env bash
# 文本资产检查点：commit + push（媒体不会进库，被 .gitignore 挡住）
# 用法：bash scripts/git_checkpoint.sh "说明"
set -euo pipefail
cd "/Users/yimingliu/视频翻拍公司"
msg="${1:-自动检查点 $(date '+%Y-%m-%d %H:%M')}"
git add -A
if git diff --cached --quiet; then
  echo "无变更，跳过"
  exit 0
fi
git commit -q -m "$msg"
GIT_SSH_COMMAND="ssh -o BatchMode=yes" git push -q origin master
echo "已提交并推送：$(git log --oneline -1)"
