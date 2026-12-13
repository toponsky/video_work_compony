#!/bin/bash
# 取下一个可用的决策编号（避免撞号）：bash scripts/decision_id.sh [YYYY-MM-DD]
D=${1:-$(TZ=Europe/Dublin date +%Y-%m-%d)}
LAST=$(grep -oE "^## D-$(printf %s "$D" | sed 's/-//g')-[0-9]+[a-z]*" state/decisions.md 2>/dev/null \
       | sed 's/.*-//' | grep -oE '^[0-9]+' | sort -n | tail -1)
N=$(( ${LAST:-0} + 1 ))
printf "D-%s-%02d\n" "$(printf %s "$D" | sed 's/-//g')" "$N"
