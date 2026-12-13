#!/bin/bash
# 追加一条决策，时间戳由系统生成（禁止手写时间）
# 用法：bash scripts/decide.sh "标题" "正文（可含换行）"
set -e
cd "$(dirname "$0")/.."
ID=$(bash scripts/decision_id.sh)
NOW=$(TZ=Europe/Dublin date "+%Y-%m-%d %H:%M")
TITLE="$1"; BODY="$2"
{
  echo
  echo "## ${ID} · ${TITLE}"
  echo "- 时间：${NOW}（脚本生成）"
  echo "${BODY}"
} >> state/decisions.md
echo "已追加 ${ID} @ ${NOW}"
