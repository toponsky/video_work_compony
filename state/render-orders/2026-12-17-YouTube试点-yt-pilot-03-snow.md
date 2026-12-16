# 渲染单 · YouTube 新类型试点 03（类型 2 无脸故事）· yt-pilot-03-snow

- 提出：R&D 2026-12-16 12:57｜依据：D-20261216-13 + CFO 20:37 裁（类型 2 第三；$0.09 新图已批）
- slug：`yt-pilot-03-snow`｜只发 YouTube，不进五档
- spec：`content/yt-pilot-03-snow.json`（**37 镜 / 157.99s = 2:38**；DH 18 段 56.2s/35.6%；check_spec **PASS** 48 警告）
- 形式：数字人旁白（A 修 doc，ref+seed 20261216）+ 原片抽帧（c21 3 帧）+ 2 张新图（LinSeek $0.0888）+ 文字卡
- 新图：**2 张**（`cards/snow-box.png` 泡沫箱里的雪；`cards/snow-village.png` 老家雪景；$0.0444×2=$0.0888，R&D 研究预算）
- 原片复用：`20261214-c21-snow/final.mp4` 抽帧 t=2/8/12s（0 新渲染）；原片数据 15s / 12h 26,718 播 / 58.3% 完播（12-15）
- 产物：`content/output/yt-pilot-03-snow/`（cards/vo/drv/clips/subs/脚本齐）；`sources.md`、`UPLOAD.md` 已写
- GPU：DH 18 段 **1348 帧 ≈37 分钟**（`build/dh_render.sh`）→ 超分 `build/upscale.sh` → 装配 `build/assemble.sh`
- 验收：vo_qc 三项 + ASR 原文 + 漂移 → CFO 审 → ego 上传（Unlisted→Public）+ Shorts 切片
- 状态：[x] spec/VO/drv/cards/subs/卡片 clips；[ ] DH 渲染（等卡窗）；[ ] 超分+装配+QC+上传
