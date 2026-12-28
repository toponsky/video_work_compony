# 季可 集2《出门》备料审计 · 2026-12-27 23:30 夜班（e8f56624）

> 角色：开发部夜间生产协调员（23:30 班）｜范围：12-30 s4 备料（spec + 首帧；不占今晚卡；不渲染/不发布/不改 company/）
> 依据：`demands/2026-12-26-jike-ep2.md`（8 镜 40.0s；同 3 角色 + 1 场景；换任务=出门）、`demands/2026-12-27-tonight.md` #3（0–2 新图；12-28 夜/12-29 产 → 12-30 s4；同集1 口径）、集1 终版 `content/2026-12-28/20261228-remake-jike-ep1.json` + 集1 06-qc（审查部 4+4=8 遍裁）

## 1. 产物

| 文件 | 说明 |
|---|---|
| `content/2026-12-30/20261230-remake-jike-ep2.json` | spec（slug `20261230-remake-jike-ep2`；8 镜 40.0s） |
| `content/output/20261230-remake-jike-ep2/firstframes/s01.png` | **新出**·妈拎包站门口（`--ref R1-mom`；23:35:49；sha16 `48014f57fcef2d94`） |
| `content/output/20261230-remake-jike-ep2/firstframes/s04.png` | **新出**·季可弯腰系鞋带手停（`--ref R2-jike`；23:36:26；sha16 `197391a4c74121ec`） |
| `content/output/20261230-remake-jike-ep2/firstframes/s02/s03/s05/s06/s07/s08.png` | 复用集1 m02/m03/m05/m06/m07/m08（sha 一致：4d8de333 / 9c127f1c / dde5f1dd / 7db94057 / e5e5a360 / 56585264） |
| `content/output/20261230-remake-jike-ep2/refs/R1–R4.png` | 复用集1 refs（sha 一致：941e9a4b / 0b54a896 / 27a0a485 / 192ae673；0 新 refs） |
| `content/output/20261230-remake-jike-ep2/firstframes/_contact-ep2.png` | 8 帧拼图（4×2；1120×1048） |
| `content/output/20261230-remake-jike-ep2/README-jike-ep2.md` | 资产说明 / 映射 / 图账 / 待办 |
| `state/audit/2026-12-27-night-jike-ep2-spec.py` | spec 构建脚本（可复跑） |

## 2. 检查（实测）

- **spec**：`python3 scripts/check_spec.py content/2026-12-30/20261230-remake-jike-ep2.json` → **PASS（8 镜，37 警告）**；警告类别与集1 同型（短句/重复句/无 end_prompt/<d> 锚 1 条等），无 ERROR。
- **结构**：8 镜 5.0/3.5/4.0/4.0/6.0/3.5/8.0/6.0 = 40.0s；start/end 连续（0→5→8.5→12.5→16.5→22.5→26→34→40）；cut_map 7 切点；每镜单说话人（s1/s3 妈 mother-tight；s2/s4/s6/s8 季可 boss-tight；s5/s7 姐 mm-lively）；slow gentle push-in 8/8。
- **红线**：台词 vs 原片 ASR（`research/refs/2026-12-25-rednote-mashang.asr.txt`）LCS 最长 **2 字**（车要开/不是/原地等），0 处 ≥8；无原片画面/音轨（集1 refs + 新 2 帧；TTS 本地）；无字/无屏幕数字/无品牌（TV 空白屏；手表表盘空白）/无水印；家庭冲突仅喜剧夸张。
- **hook / 反转**：hook「季可出门」4 字 0–3.0s；reveal/end_hook「不是说即刻吗？怎么还在原地？」（s5 台词）；不互为子串；s7/s8 = 4+4=8 遍（同集1 审查部批；demand 12-26 写 8+8 → 以集1 终版为准，已报值班/审查部待确认）。
- **首帧**：864×1536；8 张 = 复用 6 + 新 2（0–2 内）；4 类核（自检）：3D 质感 ✓；0 画面字/无屏数字/无品牌 ✓；同角色（妈 卷发+紫毛衣+花色围裙；季可 灰连帽衫+大耳机；姐 马尾+牛仔外套）✓；s01 单人妈 / s02 单人季可 / s03 单人妈 / s04 单人季可 / s05 双人（姐+季可）/ s06 单人季可 / s07 单人姐 / s08 单人季可 ✓；连戏（玄关木门+鞋柜+沙发+餐桌+TV 暖光）✓。
- **图账**：LinSeek 2 张 **$0.0889**（wallet 52.9570 → 52.8681；`state/linseek-cost.json` 逐笔）；12-27 日账 $0.0889（≤$0.35）；余额 $52.87（≥$3）；渲染/TTS 本地 $0。

## 3. 待办 / 卡点

- **待裁**（已发 值班 `3f5b4323` + 审查部 `9a82955c`，queued）：① s7/s8 4+4=8 遍（vs demand 16 遍）；② s3 复用 m03 妈叉腰 + prompt 写「抬手看表+跺脚」（若须独立看表首帧 → +1 张 $0.0444，超 0–2 一张，需追认）。
- **待签**：值班 G0（首帧 `.feet-checked`；可 12-28 早）+ 审查部 复看。
- **生产**：12-28 夜 / 12-29 产（VO 8 条本地 TTS + h3_audio_drive 8 镜）→ 装/QC → 审查部签 → **12-30 s4（18:00）**；`test_only` 同集1。
- 未动：12-28 / 12-29 / 12-30 / 12-31 队列；`company/`；任何已签 qc；未发布。
