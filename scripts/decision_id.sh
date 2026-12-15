#!/bin/bash
# 取下一个可用的决策编号（避免撞号）：bash scripts/decision_id.sh [YYYY-MM-DD]
D=${1:-$(TZ=Europe/Dublin date +%Y-%m-%d)}
LAST=$(grep -oE "^## D-$(printf %s "$D" | sed 's/-//g')-[0-9]+[a-z]*" state/decisions.md 2>/dev/null \
       | sed 's/.*-//' | grep -oE '^[0-9]+' | sort -n | tail -1)
# 2026-12-15：LAST 为 08/09 时 bash 把前导 0 当八进制（"08: value too great for base"）→ 误出 -00；用 10# 强制十进制
N=$(( 10#${LAST:-0} + 1 ))
printf "D-%s-%02d\n" "$(printf %s "$D" | sed 's/-//g')" "$N"
