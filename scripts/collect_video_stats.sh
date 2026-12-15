#!/usr/bin/env bash
# 视频翻拍公司 · 数据采集
#
# 通用采集器在 ~/.agents/skills/video-stats-collect/scripts/collect.sh（默认全平台）。
# 公司在跑的平台：视频号 / 小红书 / 抖音 / YouTube（D-20261202-09 恢复三平台采集）。
#
# 用法：
#   bash scripts/collect_video_stats.sh            # 全平台（每日 05:00 封账用）
#   bash scripts/collect_video_stats.sh channels   # 只刷视频号（当天白天/晚上补采用）
#
# 不要为了让某个补采任务多平台而改这里；把范围作为第一个参数传进来。
set -uo pipefail
SCOPE="${1:-channels,xhs,douyin,youtube}"
# 日报只在 05:00 全平台封账那一轮发（不带参数调用）。
# 补采（channels 等）只更新库和看板，不发邮件，避免一天收到好几封同标题日报。
PARTIAL=0
if [ "$#" -gt 0 ]; then export VIDEOSTATS_DIGEST=0; PARTIAL=1; else export VIDEOSTATS_DIGEST=1; fi
if [ "$#" -gt 0 ]; then shift; fi
export VIDEOSTATS_PLATFORMS="$SCOPE"
# 计划内登录失效窗口（D-20261214-43）：让上游 collect.sh 用公司的 login_expected.py 判窗口；
# 窗口内视频号登录失效不单独发失败告警，改为写进 05:00 日报【本次采集说明】（窗口到期自动恢复告警）。
COMPANY_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export VIDEOSTATS_LOGIN_EXPECTED="${VIDEOSTATS_LOGIN_EXPECTED:-$COMPANY_ROOT/scripts/login_expected.py}"
bash "$HOME/.agents/skills/video-stats-collect/scripts/collect.sh" "$@"
RC=$?
# 补采（只刷视频号）采完立刻把播放/完播同步进「公司发布」表（CFO 2026-12-10 批准）：
# 不跑这句，白天 /company 的播放数要等到 21:30 / 21:50 才刷新。
if [ "$PARTIAL" = "1" ] && [ "$SCOPE" = "channels" ]; then
  echo "--- sync_company（补采后同步 /company）---"
  python3 "$(cd "$(dirname "$0")" && pwd)/sync_company.py" || true
fi
exit $RC
