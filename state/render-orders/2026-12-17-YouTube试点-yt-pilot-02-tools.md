# 渲染单 · YouTube 新类型试点 02（类型 1 工具实测·实录替代）· yt-pilot-02-tools

- 提出：R&D 2026-12-16 12:43｜依据：D-20261216-13 + CFO 20:37 裁（a 实录替代；**标题/描述不写"录屏"，写"实测"**）
- slug：`yt-pilot-02-tools`｜只发 YouTube，不进五档
- spec：`content/yt-pilot-02-tools.json`（**28 镜**：s0 + 18 DH + 6 chart + 2 实录终端 + s9；**173.01s = 2:53**；DH 73.2s/42.3%；check_spec **PASS**）
- 声音：A 修 doc（ref+seed 20261216）；**0 新图**（8 张数据卡 + 2 张终端实录卡，全 PIL/matplotlib；DH 首帧 anchor-news-f.png）
- 实录替代说明：`t1-term.png`/`t2-term.png` = 真实运行日志（VoxCPM 17.76s / F0 158.5→48.9 / WER 4.5→4.0 / c23 0.14→0.939），**非录屏**；标题《AI 视频工具实测：5 个工具，只有 1 个能天天用》
- 产物：`content/output/yt-pilot-02-tools/`（VO/drv/cards/clips(卡片 10 个已渲)/subs/脚本齐）
- GPU：DH 18 段 **frames≈1796 ≈ 49 分钟**（h3_audio_drive；`build/dh_render.sh`）→ 超分 `build/upscale.sh` → 装配 `build/assemble.sh`
- 验收：vo_qc 三项 + ASR 原文 + 漂移（F0 极差≤60Hz / sim≥0.95）→ CFO 审 → ego 上传（Unlisted→Public）+ Shorts 切片
- 状态：[x] spec/VO/drv/cards/subs/卡片 clips；[ ] DH 渲染（等卡窗）；[ ] 超分+装配+QC+上传
