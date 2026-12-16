# 搞笑组 · G5 送审 SOP（2026-12-17 起施行，CFO 07:38 硬 SOP）

> G5 终签人 = **审查部**（`session-9a82955c-c225-4f93-a412-37e699116332`，独立、报 CFO）。
> 我组只做 **G2–G4 自检**；G5 由审查部签。**签后任何人不得写 `qc.json`**。

## 一、送审前 checklist（**必须一次写完再送**）
- [ ] final.mp4 已定（sha256_12 记下）
- [ ] `qc.json` 里 **fails=[]**（strict_qc 已跑完）
- [ ] `punch_check`（punch 三件：BGM 拍点 / 定格 / 笑声；phrase、last_end、eff、Δ）
- [ ] `punch_measured`（BGM 断点 / 末句 / freeze / laugh）
- [ ] `asr`（逐镜/逐段；口播 ≥0.45；禁 `--no-asr`）
- [ ] `motion`（≥1.0；逐镜也要看）
- [ ] `e4`（镜内 scdet <0.35；镜间切点排除）
- [ ] `audio_gap_check`（gap）
- [ ] `badge_check`（BADGE_OK；左下「AI 生成」全片常驻）
- [ ] `qc_assembly.final`（sha256_12 = 当前 final / size / mtime）
- [ ] `note` / `g5_note` 写清返工链、变量、口径
- [ ] **`human_checked` 留空**（由审查部写；不自签）
- [ ] 全覆盖拼图（0–2s + 每镜 + punchline + 定格 + 结尾；`state/qc-evidence/_make_sheet.py`）
- [ ] `gate_align --slug <slug>` 输出（应只剩 `QC_UNSIGNED`）
- [ ] `qc_writer` 字段（谁/哪个脚本写的 qc）
- [ ] 字节/时间：**qc.json mtime > final mtime**

## 二、送审
1. `session_send` → 审查部 `session-9a82955c-c225-4f93-a412-37e699116332`
2. 双写 `state/render-orders/_inbox/审查部.md`（格式：时间 | 类型 | slug | sha256_12 | 时长 | final | qc | spec | 帧图 | 申请方 | 截止）
3. 抄值班经理 / 协调员（三件套：消息 + 值班 + inbox）

## 三、审查部签后（**红线**）
- **任何人不得再写 `qc.json`**（含 `strict_qc` 重跑、补 `punch_check`、改 note）→ 违者签核作废（gate：`QC_SIGN_MODIFIED` / `QC_STALE_SIGN` / `QC_STALE_SHA`）
- 要补字段：**先告知审查部重签**；注记 / prev / 证据只写 `06-qc.md`
- **换片必重签**（sha 变即 `QC_STALE_SHA`）
- 旧片不追溯（12-16 前已签；12-17 起发布日按审查部终签/重签）

## 四、如果非要用脚本重写 qc
- 写 **`qc_writer="组名/脚本"`** 便于追责
- **别在签后跑 `strict_qc` 重写**；送审前一次写完
