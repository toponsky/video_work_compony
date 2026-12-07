# 夜间批次 · 2026-11-28 23:30 · B 线备用候选 ×2

- 阶段：④素材（静帧）→ ⑤配音 → ⑥剪辑合成 → ⑦终审 → ⑧中台登记（已完成）
- 负责人：开发部（视频组）
- 上游：`company/03-sop-video.md` §3–§4 / §8、`company/11-series.md`、`company/10-h3-prompt.md`、`company/09-qc.md`、`state/next-plan.md`（11-29 计划）、Pi `/api/pulse` 2026-11-28
- 产出目录：`content/day16/`（day15 = 2026-11-28，故 day16 = 2026-11-29，沿用每晚 +1 的编号；不是 `day1129`）
- **未改队列、未发布**

## 1. 从 pulse 挑的 2 个结构

| # | 结构 | pulse 出处（2026-11-28） | 我们的改写 | spec |
|---|---|---|---|---|
| 1 | 被看轻 → 实力/身份反转 | 抖音「剧情」rank5，赞 78314：「有这样的富豪舅舅，我愿意一辈子寄人篱下」<https://www.douyin.com/video/7705368065059867877> | 婆婆数落「你家一分钱没出，还好意思」；反转：房子首付三十万是儿媳妈卖店凑的 | `content/day16/n-b11-drama.json` |
| 2 | 被冤枉 → 真相反转 | 抖音「剧情」rank2，赞 7549：「压抑的生活第一集」（家庭压抑/悬疑反转）<https://www.douyin.com/video/7668132861664955493> | 婆婆怀疑儿媳偷了床头两千；反转：钱是儿子拿的，儿媳先认下来，是怕婆婆气出病 | `content/day16/n-b12-drama.json` |

两条都按 `state/next-plan.md` 11-29 第 4 条：**冲突先出、答案留到第 3 镜**、**首帧人脸**（前 0.5 秒无遮挡、非眨眼、底部无大块纯黑）；3 镜、12–15 秒。与 11-28 已用的三个反转（护肤品送小姑子 / 拆快递骂乱花钱 / 年终奖给小叔子还债）不重复。

## 2. 规格落实（SOP §3 / §4 / §8）

- 3 镜 × 4.7–5.2 秒：b11 = 14.74 秒，b12 = 14.61 秒
- 场景一律 `assets/scenes/*-v2.png` 当 image1（b11 客厅 ×3；b12 厨房 → 客厅 ×2）；双人镜走 `--prop` 三参考，写 `two_shot` + `drive_note`（b11 婆婆闭口、b12 婆婆闭口）
- 每镜都有物理动作 + 运镜：放茶杯抬手指出 / 手扶沙发转身 / 走向茶几放下信封；镜头推、弧、横移
- 首帧人脸（`first_frame: face`），钩子大字前 1.6 秒不压五官；结尾钩子 1.3 秒
- 声音：BGM 0.50 + 压缩 3:1 + 室内底噪 0.08，淡入 1.2s / 淡出 1s；b11 用 `low strings, tense`，b12 用 `sad solo piano`
- AI 标识：左下角常驻「AI 生成」（09-qc 第 8 项），两条均已补
- 自动 QC：b11 覆盖率 96% PASS，b12 覆盖率 100% PASS

## 3. 过程中的坑

1. **配音超长会把成片顶到 16 秒+**：IndexTTS 实测 mother.wav 约 0.40 秒/字，13 字要 5.27 秒；H3 的帧数按 `max(5, round(a*24))` 向上补到 17 帧网格，5.27 秒的配音会被补成 5.875 秒镜头（3 镜 ≈ 17 秒）。对策：先跑 `scripts/night_prep_vo.py` 预生成配音，>4.8 秒的统一 atempo 回夹到 4.7 秒，再进 `h3_drama4.py`（脚本发现 vo 已存在会跳过重生成）。本次新增脚本：`scripts/night_prep_vo.py`。
2. **`upload_assets.py` 的 cover/url 回填仍 404**：`server/company.ts` 的 `patchCompany` 白名单还是缺 `cover`/`url`（11-28 夜间批次报过，未修）。文件已 scp 到 Pi（`/opt/videostats/data/assets/{videos,covers}/18,19.*`），本次照旧用 Pi 上 python sqlite 直接补这两列，与脚本想做的事一致。**建议 IT 把两列加进白名单，否则每天夜里都要手工补。**
3. **b12 第 2 镜双人镜变成侧面对峙**：prompt 写 face to face 后两人都侧身，口型可读性一般（H3 音频驱动本身没问题，ASR 100%）。仍是有效双人同框，未重出；如要转正建议重出这一镜（改成「婆婆坐着、儿媳面向镜头」的构图）。

## 4. 交付状态

| 候选 | 标题 | 时长 | 中台 | 链接 |
|---|---|---|---|---|
| b11 | 婆婆说我娘家一分钱没出 | 14.74s | id=18 · status=backup · note=夜间备用候选 | `/videos/18.mp4` → **206 video/mp4** |
| b12 | 婆婆怀疑我拿了她两千块 | 14.61s | id=19 · status=backup · note=夜间备用候选 | `/videos/19.mp4` → **206 video/mp4** |

封面 `/covers/18.jpg`、`/covers/19.jpg` 均 200 image/jpeg。`content/queue/` 未动（最新仍是 `2026-11-28.json`）。

done: 新增 `content/day16/n-b11-drama.json`、`content/day16/n-b12-drama.json`、`content/output/day16-b{11,12}-drama/final.mp4`、`scripts/night_prep_vo.py`、本文件；中台 id=18/19 status=backup；两条链接 206 + video/mp4
open: b12 第 2 镜是侧面对峙（口型可读性一般）；`upload_assets.py` 回填 cover/url 仍 404，本次手工补库
next: 07:00 批次按 `09-qc.md` 全帧复审这两条（重点 b12 第 2 镜），通过后由市场部按「择优规则」决定是否替换队列里的候选
