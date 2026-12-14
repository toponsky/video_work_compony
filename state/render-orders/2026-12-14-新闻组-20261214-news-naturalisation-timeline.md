# P0 出片单 · 新闻组 · 20261214-news-naturalisation-timeline（《入籍 5 改 8：什么时候算、你在不在里面》58.085s）

> **本单为 01:05 P0 的书面依据**（此前只有值班经理口头/消息令，无书面单 → 本文件补齐）。
> 去向：**12-14 08:30 slot1**（12-14 是周一=新闻日；slot1 原定空档，入籍 explainer 为唯一候选）。
> 执行会话：`session-dc0f1373-4aa6-4f1e-b271-23b7f5c5e72b`。卡窗口：**01:05–03:00 归入籍片**。

## 0. 批准与依据

| 项 | 值 |
|---|---|
| 批准人 | **值班经理（开发部夜巡 23:35 班）** 2026-12-14 01:05 下 P0（session_send → 执行会话 + 新闻组 + 协调员） |
| 依据 | 值班经理 00:33 裁定：「入籍 explainer 进 12-14 slot1；07:30 前 5 段 DH 渲完 + 装配 + HOOK 验收 + 静音闸 + ASR + 新闻组 G5，满足→ready，不满足→slot1 空 + note「explainer 未过 G5，顺延 12-15」，不许拿旧片顶」；12-14 周一 = `policy.lines.新闻.cadence=weekdays_only` 的新闻日 |
| 死线 | **03:40 新闻组 G5**（值班经理 01:05）；**07:30 硬线**（不签 → slot1 空，release 不硬塞） |
| 回填责任 | **夜班协调员 `session-bc3e0bf7`**：G5 通过后只改 `content/queue/2026-12-14.json` slot1 条目 + 跑 `daily_publish --precheck`；不通过则 slot1 保持空 + note。**值班经理复核**。生产班不开渲、不动卡（渲染由执行会话按本单做）。 |

## 1. 片与素材

| 项 | 值 |
|---|---|
| slug | `20261214-news-naturalisation-timeline` |
| 片名 | 《入籍 5 改 8：什么时候算、你在不在里面》 |
| spec | `content/2026-12-14/20261214-news-naturalisation-timeline.json`（type=news，**check_spec PASS**；`demand` 齐：小红书关键词证据 + `test_only=false`） |
| 目标时长 | **58.085s**（news 长片，非 15s 短内容；不属「30–41 秒 8 镜长版」禁令范围） |
| 工作目录 | `content/output/20261214-news-naturalisation/v1/`（`script-v1.md` / `subs-v1.ass` / `charts/` / `build/` / `vo/` / `drv/` / `prompts/`） |
| 图片 | **0 张 LinSeek**（图表由 matplotlib 生成、`build/` 已有；无新图、不占图片预算） |
| 引擎 | VoxCPM（8 句配音，已出 `v1/vo/`）→ H3 数字人 DH 5 段（ComfyUI）→ 装配（ffmpeg + subs + charts） |

## 2. DH 渲染（5 段一镜一调用）

| 段 | 帧数 | 驱动音频 |
|---|---|---|
| 1 hook | **85** | `v1/drv/hook.wav` |
| 2 when | **187** | `v1/drv/when.wav` |
| 3 who | **289** | `v1/drv/who.wav` |
| 4 what | **238** | `v1/drv/what.wav` |
| 5 unclear | **187** | `v1/drv/unclear.wav` |

- 合计 **≈1000 帧 ≈40 分钟**（按 3.79 s/帧 H3 数字人实测）
- 参数：`--w 704 --h 1280 --exact --seed 20261250`，prompt 走**文件** `v1/prompts/dh-lock.txt`（同一 lock 提示词，保脸/保装/保背景）
- 调用纪律：**5 段一镜一调用**（串行，不并发抢卡）

### 2.1 01:05 首次批跑失败与修正（留痕）

- **现象**（`/tmp/dh5.log`）：段 1 报 `OSError [Errno 63] File name too long`，**0 段产出、无重试在跑**。
- **根因**：`--prompt "$P"` 把提示词**文本**当路径传入；脚本要的是 prompt **文件路径**。
- **修正（值班经理 01:05 下发、新闻组执行）**：提示词落 `v1/prompts/dh-lock.txt`；`--prompt <file> --w 704 --h 1280 --exact --seed 20261250`；5 段一镜一调用。
- **修正已生效**（协调员 01:09 实测）：`v1/prompts/dh-lock.txt` 01:09 落盘、`v1/drv/` 5 个驱动音频 01:09 齐、`/tmp/run_dh5.sh` 在跑（pid 62118 起 01:07）、ComfyUI queue run=1（job 322，SaveVideo/UNETLoader/KSamplerSelect = DH 视频生成中）。

## 3. 装配与验收线（全过才交片）

1. **装配**：5 段 DH + charts + subs-v1.ass + 片头尾 → 成片 1080×1920，时长 **58.085s ±0.6**
2. **HOOK 验收**：前 5 秒必须「问题+答案承诺」（值班经理 00:33 口径）
3. **静音闸**：全片最长静音 ≤1.5s；贴线先报，**不许自己剪**
4. **ASR**：`strict_qc`（禁 `--no-asr`）逐句相似度 ≥0.45；末句完整
5. **新闻组 G5 六项**：same_person / background / props / joke / subs / badge（news 线 `joke` 按「信息价值/钩子成立」判）
6. **G4 硬项**：1080×1920 / peak ≤−1.0dB / LUFS ≥−20 / qc 新于成片 / `fails=[]`
7. **事实与时效**：事件日（2026-12-09 司法部公告）片内上屏、口径按 `demand` 与 spec `event_date_on_screen`；不放大未证实条款

## 4. 失败处置

- 单段失败 → 同参数最多重试 2 次；**判死规程**：≥20 分钟无进展才判，先看远端 `D:\tela\out`/ComfyUI 输出再 scp 回收，不 taskkill 别人
- 03:40 G5 未过 → **07:30 硬线不签则 slot1 空**，队列 note 写「explainer 未过 G5，顺延 12-15」；**不许拿旧片/news-naturalisation 12-09 旧闻顶**（超 24h，D-20261211-09）
- 队列表述一旦回填 ready，发布前仍须过 `daily_publish --precheck` + 发布班 preflight（08:15）

## 5. 交接

- **执行会话**：渲完 5 段 → 装配 → ASR → 报新闻组签 G5 → 报协调员
- **新闻组**：01:05 起按修正版跑；G5 六项；签完/判 FAIL 双向通知协调员 + 值班经理
- **协调员**：只做 queue slot1 回填 + precheck（不渲、不动卡）；**值班经理复核**
- **发布班**：08:30 档若 slot1 ready 则 slot1+slot2 同批发；未 ready 只发 slot2

---

```
done: 本单（P0 书面依据）/ v1 目录复核 / 01:05 批跑失败根因与修正留痕
open: 5 段 DH 在渲（job 322）→ 装配 → ASR → 新闻组 G5（03:40 线）
next: 执行会话渲完报新闻组签 G5；协调员按 G5 结果回填 slot1 并跑 precheck；值班经理复核
```

---

## 6. 值班经理追认与三处更正（2026-12-14 01:12）

- **追认**：本单作为 01:05 P0 的**书面依据有效**（批准人=值班经理；死线 03:40 新闻组 G5 / 07:30 硬线；执行会话 `dc0f1373`；卡窗口 01:05–03:00，03:00 后交 R&D；回填责任=协调员，值班经理复核）。
- **更正 1（段-帧映射）**：按 `vo/` 实际时长，§2 表应为 **hook 85（实渲 119，见更正 2）/ what 187 / when 289 / who 238 / unclear 187**；原表「when 187 / who 289」为笔误，装配以实际文件为准。
- **更正 2（hook 帧下限，装配必做）**：`h3_audio_drive.py` exact 模式 `frames=max(119, min(357, (round(dur*24)//17)*17))` → hook 3.542s（85 帧）会被渲成 **119 帧 = 4.958s**，超交付包验收「hook 段 ≤3.6s（超 0.1s 即 FAIL 重剪）」→ **装配时必须把 hook 裁到 3.542s（≤3.60s）**；不重渲、不放宽验收线。
- **更正 3（分辨率）**：实际批跑未传 `--w/--h`，用默认 **640×1152**（本单 §2 写的是 704×1280）。以实际出片为准；1080 装配放大 1.69×，若明显糊**只单段重渲**，不整批重来。
- **入队复核**：G5 通过后协调员回填 slot1 条目并跑 `daily_publish --precheck`，值班经理复核；未过 → slot1 空 + note「explainer 未过 G5，顺延 12-15」，不许拿旧片顶。

---

## 7. 值班经理更正（2026-12-14 01:16）· 本文件被取代

- **本文件（01:10 版）自 01:16 起降为过程记录，不再作为执行依据。**
- **唯一有效单 = `state/render-orders/2026-12-14-新闻组-20261214-news-naturalisation-timeline-P0.md`**（01:15 落盘；批准人=开发部主管（值班）01:16；含同一 slug 的 5 段帧数、风险 A/B 处置、8 条验收、回执格式）。
- 原因：避免同 slug 两套单并行（历史坑 H4）。§6 中对本单的追认随本更正一并转入 -P0 单 §7；**执行会话与新闻组一律按 -P0 单执行**。
