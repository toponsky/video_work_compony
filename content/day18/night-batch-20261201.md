# 夜间批次 · 2026-12-01 03:30（北京时间 07:30 前收尾）

- 阶段：④素材 → ⑤配音 → ⑥剪辑 → ⑦终审 → ⑧中台登记（完成）；发布未执行（硬约束）
- 负责人：开发部 / 夜间批次
- 上游：`company/03-sop-video.md` §3.2 / §4 / §9、`company/11-series.md`、`company/10-h3-prompt.md`、`company/09-qc.md` §7–§11、`state/next-plan.md`（12-01）
- 选题来源：`http://192.168.178.132:8080/api/pulse`（2026-11-30）
- 产出目录：`content/day18/`（day17 = 2026-11-30，故 day18 = 2026-12-01）

## 1. 从 pulse 挑的 2 个结构

| # | 结构 | pulse 出处 | 我们的改写 | spec |
|---|---|---|---|---|
| A | 被人私自处置/看轻 → 当面翻盘 | 剧情·抖音 rank3「同学会被当成乡下养猪户 → 亮出底牌反转」（只借结构） | 婆婆把儿媳妈寄的腊肉当垃圾扔掉；儿媳把外婆的保温杯原样放回门口：你的东西我也不动 | `content/day18/n-b16-drama.json` |
| B | 长期被压制 → 一次当面对质反转 | 剧情·抖音 rank1《压抑的生活》「长期压抑 + 反转」 | 主管把错甩给下属；下属翻到签字页当面弹回去 | `content/day18/n-b17-work.json` |

两条都是 3 镜 × 5.2 秒、15.5 秒；reveal_line 都真的出现在某镜台词里（A「我妈寄的」、B「是你的签字」）。

## 2. 产物与闸门

| 片 | 标题 | 时长 | 06-qc | motion（逐镜） | 结论 |
|---|---|---|---|---|---|
| A `day18-b16-drama` | 婆婆把我妈寄的腊肉扔了 | 15.50s | `content/output/day18-b16-drama/06-qc.md` | **8.7 / 6.3 / 2.4** → 2/3 | **过审**，中台 id=26 status=backup，`/videos/26.mp4` 206 |
| B `day18-b17-work` | 主管让我替他背锅 | — | 无 | 3.1 / 6.4 / 3.5 → 1/3 | **弃用**（首镜连续 3 次 <4.0，未签核） |
| B2 `day18-w2-work` | 主管让我替他背锅（重建） | 15.50s | `content/output/day18-w2-work/06-qc.md` | **3.8 / 8.5 / 8.1** → 2/3 | **过审**，中台 id=27 status=backup，`/videos/27.mp4` 206 |

- A：qc_check PASS（ASR 91%、RMS 6380、1080×1920、无黑帧）；`check_av_len` 空转 10% PASS；尾钩 `y=0.12`、左下角「AI 生成」常驻。
- B：qc_check PASS（ASR 96%、空转 11%），但首镜动作强度 3.1，不满足 09-qc §11 G2「3 镜至少 2 镜 ≥4.0」，按「宁可少发」弃用，未登记 backup。
- A 为保质量放弃双人同框（镜3 两次双人合成分别出现「婆婆弯腰 + 儿媳站沙发」「说话人侧身」，改单人口播后过审）；转正时可补一条双人镜替换。

## 3. 今晚暴露的两个系统问题（已修）

1. **ComfyUI 输入目录同名覆盖（多会话冲突）**：`qwen_compose.py` / `h3_audio_drive.py` 上传时只发 `s01.png` 这种裸文件名且 `overwrite=true`，两个会话同时跑时会互相覆盖静帧——本批 B 的首镜先后出现「空办公室」「换成一个年轻白领」就是这个原因。
   → 已改成 `uuid前缀_原文件名` 唯一名，互不覆盖。
2. **尾钩压画面中心**：`h3_drama4.py` 把系列钩子放在 `y=0.70`，违反 09-qc §11 G5（应 `y≤0.15`）。
   → 已改 `0.12`，同时补了 09-qc 第 8 项要求的左下角「AI 生成」标识。

## 4. 队列（`content/queue/2026-12-01.json`）

- **2 条 / 3 槽**：slot 1 = A（09:00）、slot 2 = B2（12:30）；slot 3 留空（第 4 槽发布侧未用）。
- B（b17）首镜 3.1 弃用后，用同剧本、首帧换 `day18-w1-take/stills/s01.png`（同系列办公室双人镜）重建为 B2：首镜 3.8、镜2 8.5、镜3 8.1，2/3 过闸；整片 motion 7.1、ASR 96%、空转 11%，链接 206。
- 为什么不是 3 条：中台原有 5 条 backup/ready（day14-b7、day15-b10、day16-b12、day16-b13、day16-comedy-016）逐镜 motion 0.8–2.8，**全部低于 4.0**，且都没有 06-qc 签核单；按 09-qc §11.4 已改 `discarded`，不能补位。
- 未发布、未改发布窗口。

## 5. 遗留

- A 的镜3 动作强度 2.4（单人口播，靠 2/3 规则过闸）；如转正，建议加强走位后重出镜3。
- B（b17）的剧本/台词可用，但首镜 Qwen 连续丢人物；已由 B2 替代，B2 的镜1 3.8 仍偏慢（2 次重出 3.7/3.8），转正前可再加强一次位移。
- 发布窗口硬闸（next-plan 第 1 条）与 CTA 口播（第 3 条）本批未做，留给 07:00 批次。

## 6. 04:10 复核更新（lead）

B（b17）弃用后，用同一剧本把首帧换成 `content/output/day18-w1-take/stills/s01.png`（同系列办公室双人镜：老板坐桌后、小林持文件站立），重建为 **B2 `day18-w2-work`**：

- 三镜重出：镜1 老板拍桌指人（双人同框，3.8）、镜2 推镜到签字页（8.5）、镜3 横移推近（8.1）→ 2/3 达标；整片 motion **7.1**。
- `qc_check` PASS（ASR 96%、RMS 7173、1080×1920）；`check_av_len` 空转 11% PASS；尾钩 `y=0.12`、左下角「AI 生成」。
- 中台登记 id=27 `status=backup`，`/videos/27.mp4` 206 + video/mp4；签核单 `content/output/day18-w2-work/06-qc.md`。
- 队列据此改为 **2 条**：slot 1 = A（09:00）、slot 2 = B2（12:30）。
- 说明：B2 的镜1 仍 3.8（低于 4.0，按 2/3 规则过闸）；文件正文为模型小字、签名线清晰；未做 CTA 口播。
- 根因记录：本批「空办公室 / 换成年轻白领」与另一会话的 ComfyUI 同名上传互相覆盖有关；`qwen_compose.py`/`h3_audio_drive.py` 已改唯一文件名（见 §3 第 1 条），B2 因此改用已存在的双人静帧，绕开重新出图。

done: 新增 `content/day18/w2-work.json`、`content/output/day18-w2-work/final.mp4` + `06-qc.md`；队列改 2 条；中台 B2 id=27 backup；`upload_assets --day 2026-12-01` 两个链接 206
open: slot 3 仍空；B2 镜1 3.8 偏慢；CTA 口播未做
next: 07:00 批次按 `state/next-plan.md` 补第 3 条候选，并优先强化 B2 镜1 的位移

## 6. 回炉（05:50 · Owner 反馈「婆婆的脚不对」）

- 缺陷：镜1 首帧/末帧婆婆一条腿悬空（`day18-b16-drama/stills/s01.png` 就是抬腿姿态，H3 整镜继承）
- 处置：只重出镜1 → `day18-b16-drama-v4`；镜2/3 与三条音轨原样复用，字幕/BGM/版式不变
- 结果：motion 6.6 / 6.3 / 2.4 = 2/3；qc_check PASS（ASR 91%）；G0 静帧预审已过（`still_feet_sheet.png`）
- 中台：`id=26` 换 v4，`/videos/26.mp4` md5 `56c6562…`、Range 206
- 队列：`content/queue/2026-12-01.json` slot1 → `day18-b16-drama-v4`
- 新增闸门：`09-qc.md` §11.5 G0 静帧预审 + `scripts/still_gate.py`

done: 新增 `content/output/day18-b16-drama-v4/{final.mp4,06-qc.md,still_feet_sheet.png}`、`content/day18/n-b16-drama-v4.json`、`scripts/still_gate.py`；改 `company/09-qc.md`（§一#7 悬空脚、§11.1 G0、§11.5）、`company/10-h3-prompt.md`（§9.4）、`content/queue/2026-12-01.json`、`state/decisions.md`、`state/quality-score.md`；中台 id=26 换 v4
open: 镜3 motion 2.4 仍是单人口播偏慢；v3 目录保留作缺陷证据，未清理
next: 09:00/12:30 窗口已过，18:00 槽按队列 slot1 发 v4；发完按 21:30 汇报

## 7. 发布版本锁定（06:00）

- **要发布的版本 = `content/output/day18-b16-drama-v4/final.mp4`**（v3 不得再发）
- 队列 slot1 已指 v4；中台 `id=26.video_path` 已指 v4、`/videos/26.mp4` md5 `56c6562…`、封面已重出
- 中台侧改动：`company.ts` 的 PATCH 白名单加 `video_path` + `ensure_routes.py` 同步（否则 ExecStartPre 每次重启把它改回去，见 D-20261201-04）
- 审片流程落点：`09-qc.md`（G0 + §11.5 + 两段式流程）、`03-sop-video.md`（④′ 关卡与命令）、`roles/teams/2-drama.md`（三道闸）、`roles/rd-manager.md`（排产必答第 5 条）、`08-daily-ops.md`（11:00 自检项）
- 代码强制：`still_gate.py --sign <审查人>` 写 `stills/.feet-checked`；`check_spec.py` 无戳/戳旧 → 退出 1，`h3_drama4.py` 不跑

done: 改 `company/09-qc.md`（两段式审查流程 + G0）、`company/03-sop-video.md`（④′ 静帧预审关卡/阶段表/七步第2步/命令）、`roles/teams/2-drama.md`（三道闸）、`roles/rd-manager.md`（必答第5条+禁止项）、`company/08-daily-ops.md`（自检项）；改 `scripts/{check_spec.py,still_gate.py}`（G0 落进代码）；中台 `~/video_data_overview/{server/company.ts,ensure_routes.py}` + 两次部署 5/5；`state/decisions.md` D-20261201-04；`content/queue/2026-12-01.json` slot1、`content/output/day18-b16-drama-v4/06-qc.md`、中台记录 id=26（video_path/variant/封面）
open: 镜3 motion 2.4 未重出；v3 目录留作缺陷证据；G0 的「看脚」仍是人眼判（VLM 不可信）
next: 18:00 槽 `python3 scripts/daily_publish.py --slot 1` 发 v4；发完核对 `state/publish-channels.log` 与中台 `id=26.status`
