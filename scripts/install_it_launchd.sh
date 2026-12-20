#!/bin/bash
# 安装 IT launchd plists（infra/launchd-it/ai.videostats.job.<name>.plist）
# 用法：bash scripts/install_it_launchd.sh [name ...]   # 不给 name = 全装
# 规则：先 bootout 同名旧 job，再 bootstrap；装完用 launchctl list 验证。
# 注意：装完【必须】pause 对应 DSH schedule（防双跑）；唯一执行人=IT。
set -u
ROOT=/Users/yimingliu/视频翻拍公司
DIR="$ROOT/infra/launchd-it"
UID_N=$(id -u)
names=("$@")
if [ ${#names[@]} -eq 0 ]; then
  names=()
  for f in "$DIR"/*.plist; do
    b=$(basename "$f" .plist); names+=("${b#ai.videostats.job.}")
  done
fi
for n in "${names[@]}"; do
  pl="$DIR/ai.videostats.job.$n.plist"
  lbl="ai.videostats.job.$n"
  [ -f "$pl" ] || { echo "MISSING $pl"; continue; }
  cp "$pl" "$HOME/Library/LaunchAgents/" 2>/dev/null || true   # 2026-12-20：落 LaunchAgents，重启不丢 job
  launchctl bootout "gui/$UID_N/$lbl" 2>/dev/null
  launchctl bootstrap "gui/$UID_N" "$pl" 2>/dev/null || launchctl load -w "$pl" 2>/dev/null
  if launchctl list | grep -q "$lbl"; then echo "INSTALLED $lbl"; else echo "FAIL $lbl"; fi
done
