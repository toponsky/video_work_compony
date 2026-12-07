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
if [ "$#" -gt 0 ]; then export VIDEOSTATS_DIGEST=0; else export VIDEOSTATS_DIGEST=1; fi
if [ "$#" -gt 0 ]; then shift; fi
export VIDEOSTATS_PLATFORMS="$SCOPE"
exec bash "$HOME/.agents/skills/video-stats-collect/scripts/collect.sh" "$@"
