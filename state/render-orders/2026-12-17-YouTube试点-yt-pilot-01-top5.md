# 渲染单 · YouTube 新类型试点 01（类型 3 榜单 Top5）· yt-pilot-01-top5

- 提出：R&D（2026-12-16 12:xx）｜依据：D-20261216-13（CFO 2026-12-16 20:37：c 先起类型 3）
- slug：`yt-pilot-01-top5`｜只发 YouTube，不进五档、不进 12-17 队列
- spec：`content/yt-pilot-01-top5.json`（**26 镜**：s0 + 18 DH + 6 chart + s9；**167.81s = 2:48**；DH 75.3s/44.9%；check_spec **PASS** 34 警告）
- 声音：**A 修 doc**（ref=`research/rd/youtube-longform-01/audio/online/ref-doc-12s.wav`，seed 20261216，VoxCPM clone）
- 新图：**0 张**（8 张 matplotlib/PIL 卡片 `cards/`；DH 首帧复用 `assets/characters/anchor-news-f.png`）
- VO：`vo/dh01..dh18.wav`、`vo/ch01..ch06.wav`（已生成）
- drv：`drv/dh01..dh18.wav`（按 H3 `--exact` 规则：frames=17k+5）
- 卡片：`cards/s0-title c1-top5 c2-slop c3-money c4-fiveways c5-moat c6-us s9-end .png`
- 字幕：`build/pilot.ass`（`make_subs.py`）
- BGM：`build/bed.wav`（复用现有 BGM bed）

## 执行（脚本已备好，按序）
```bash
cd /Users/yimingliu/视频翻拍公司
python3 content/output/yt-pilot-01-top5/build/build_spec.py   # 已跑（spec 已生成）
python3 content/output/yt-pilot-01-top5/build/drv_prep.py     # 已跑（drv 已生成）
python3 content/output/yt-pilot-01-top5/build/make_subs.py    # 已跑（pilot.ass）
python3 content/output/yt-pilot-01-top5/build/cards_render.py # 卡片→ clips/chXX.mp4, s0/s9（CPU）
bash content/output/yt-pilot-01-top5/build/dh_render.sh       # 18 段 DH（GPU，h3_audio_drive；约 1h）
# 超分（按 lf03 的 upscale.sh 同法）：clips/dhXX.mp4 → clips_hd/dhXX.mp4
bash content/output/yt-pilot-01-top5/build/assemble.sh        # concat + 字幕 + 角标 + BGM + loudnorm → final.mp4
```
## 验收（R&D 出片后做，交 CFO 审）
- 三项硬指标（`scripts/vo_qc.py`）：响度 -16±0.5 / TP ≤-1.5；成片静音 ≤10% 且无 >1.5s；ASR：段首 0 错字 + WER ≤5%（贴原文）
- 漂移：DH 18 段 F0 极差 / 音色 sim（A 修标准：极差 ≤60Hz、sim ≥0.95）
- 上传：ego 手动（Unlisted 自检 → Public），见 `UPLOAD.md`；Shorts 切片 1 条导流
- 判死线（首轮相对基线）：12h≥30 且 48h AVD≥60s → 续第 2 条；否则停

## 状态
- [x] spec（PASS）/ VO（24 wav）/ drv / cards PNG / subs（24 句）/ 渲染脚本
- [x] 卡片 clips（8 个：s0/s9/ch01-06，已渲）
- [ ] DH 渲染（18 段，**1807 帧 ≈50 分钟**）— **等值班/执行会话排卡**（当前卡被 20261217-longform-04 DH 占）
- [ ] 超分（`build/upscale.sh`）+ 装配（`build/assemble.sh`）+ QC + 上传
