# 夜间批次 · 2026-12-02（23:30 起跑，04:00 收尾）

- 阶段：④素材 → ⑤配音 → ⑥剪辑 → ⑦终审 → ⑧中台登记（完成）；发布未执行（硬约束）
- 负责人：开发部 / 夜间批次
- 上游：`company/03-sop-video.md` §7 / §9、`company/11-series.md`、`company/10-h3-prompt.md`、`company/09-qc.md` §7–§11、`state/next-plan.md`（12-02）
- 选题来源：`http://192.168.178.132:8080/api/pulse`（2026-12-01）
- 产出目录：`content/day19/`（day19 = 2026-12-02）

## 1. 从 pulse 挑的 2 个结构

| # | 结构 | pulse 出处 | 我们的改写 | spec |
|---|---|---|---|---|
| A | 家人越界处置你的私人物品 → 当面把证据摆回去 | 剧情·TikTok rank2「What's one thing you will NEVER tolerate from family」（只借结构） | 婆婆把儿媳婚纱照摘了、墙面留给小叔子；儿媳翻过相框，背后写着结婚日期 | `content/day19/n-b19-drama.json` |
| B | 当面质疑 → 对方拿「流程」推回去 → 拿记录当场打脸 | 剧情·TikTok rank1「How would you handle it if someone went to your house」（只借结构） | 主管扣周六加班费，说流程没走完；小林亮审批单上的签名 | `content/day19/n-w19-work.json` |

两条都按 12-02 计划 §3 硬闸写：首镜主角正面 + 问句 + 手上有具体物；`reveal_line` ≥6 字且非 hook 子串；`end_hook` 与 `cta_line` 都写进台词并配音；`last_shot_type` = 揭底。

## 2. 产物与闸门

| 片 | 标题 | 时长 | 逐镜 motion | G1 QC | 空转 | 结论 |
|---|---|---|---|---|---|---|
| A `day19-b19-drama` | 婆婆把我婚纱照摘了 | 14.13s | **4.5 / 1.8 / 8.8** → 2/3 | PASS（ASR 95%、RMS 8682） | 7% | **过审**，中台 id=32 `backup`，`/videos/32.mp4` 206 |
| B `day19-w19-work` | 主管扣了我加班费 | 14.00s | **8.0 / 2.0 / 8.4** → 2/3 | PASS（ASR 98%、RMS 7995） | 7% | **过审**，中台 id=33 `backup`，`/videos/33.mp4` 206 |

- 签核单：`content/output/day19-b19-drama/06-qc.md`、`content/output/day19-w19-work/06-qc.md`
- 发布副本：`content/output/pub/day19-b19-drama.mp4`、`content/output/pub/day19-w19-work.mp4`（工作目录会被别的会话重跑覆盖，发布只认 pub/）
- G5：尾钩 `y=0.12` 顶部、左下角常驻「AI 生成」、字幕与钩子不同排。

## 3. 队列（`content/queue/2026-12-02.json`）

- **2 条**：slot 1 = A（09:00）、slot 2 = B（12:30）；slot 3/4 留空。
- 为什么不是 3 条：12-01 队列 3 条全部 published，没有 backup/ready 候选；中台 31 条里 published 21 / discarded 9 / deleted 1，也没有可用 backup（旧的 day14-b7 / day15-b10 / day16-b12 / day16-b13 / day16-comedy-016 早在 12-01 按 09-qc §11.4 改 discarded）。
- 07:30 生产任务会按 12-02 计划出 A/B/C 三条短版并重写本队列（slot 1/2/3），届时以它写的为准；本文件是「至少能发 2 条」的兜底。

## 4. 本晚踩到的三个坑

1. **`h3_drama4.person_present` 阈值误杀（系统问题，建议修）**：函数拿静帧与原场景做像素差，阈值 25%。实测两张合格静帧只差 **17.7% / 6.4%**（客厅/办公室本来就亮、构图差得少），被判「空镜」删除并换 seed 重出，白白烧了 6 张 Qwen。今晚的处置是：绕过脚本、直接 `qwen_compose.py` 出静帧并人工逐张看。建议把判据改成「画面中是否检出人脸/人体」或把阈值降到 0.10 并加白名单，不要再单靠像素差。
2. **libass 对纯中文长句不换行**：第 3 镜 29 字台词顶出画面左右、首字被切。`h3_drama4` 的 ASS 头没有 `WrapStyle`，实测补 `WrapStyle: 0` 也不换；最终改成按标点在 16 字处插 `\N` 手动分行（`scripts/render_subs_fix.py`，从 `withaudio.mp4` 重烧字幕 + 钩子 + AI 标识，不动配音）。
3. **多会话并发重跑同一条 spec**：今晚至少 3 个会话在跑 `content/day19/n-*.json`（夜间批次 + 07:30 生产 + 别的产线），同一份 `final.mp4` 被反复 archive/重写，出现过 1.96s 的截断成片和两次重复超分。建议：spec 增加 `owner` 字段，组装前 `flock` 或 `.lock` 文件互斥；发布只认 `content/output/pub/`。

## 5. 遗留

- 两片的镜 2 动作强度只有 1.8 / 2.0（第 1 版推镜版 9.7/3.4 但把说话人头顶切掉，按 G4① 弃用；第 2 版改稳定 truck 后画面干净但几乎不动）。两片都是靠 2/3 规则过闸，转正前建议给镜 2 加「转身出画 / 拍桌」这类大位移重出。
- `day19-b19-drama` 镜 2 末段脚踝贴底边（膝盖以下可见，未违反 §九，但不算好看）。
- `day19-w19-work` 的审批单上有 Qwen 自造英文抬头「APPROVAL」。
- 成本：按 0.37 元/条口径，本批 2 条 ≈ 0.74 元；不重复写 `/api/cost`（12-02 的 daily_cost / llm_cost 会按产出条数与会话统计自动记）。

done: 新增 `content/day19/n-b19-drama.json`、`content/day19/n-w19-work.json`、两片 final 与 `06-qc.md`、`content/output/pub/day19-*.mp4`、`content/queue/2026-12-02.json`、`scripts/render_subs_fix.py`、`scripts/night_drive_one.py`；中台 id=32/33 status=backup；`upload_assets --day 2026-12-02` 两条 206
open: 两片镜 2 动作强度 1.8/2.0；`person_present` 阈值误杀未修；多会话重跑同 spec 无互斥
next: 09:00/12:30 按队列 slot 1/2 发；07:30 批次出 A/B/C 后重写队列；IT 部修 `person_present` 判据 + spec 加 owner 互斥
