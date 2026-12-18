# 跳舞线 · 送审 SOP（2026-12-17 起，按 CFO 07:38 硬 SOP）

> 适用范围：跳舞组（开发部）所有送审片。**公司规章以 `company/` 为准，本文件只约束本组操作。**

## 送审前（G4 过 → 请求审查部 G5 之前，一次写完）

- 跑 `check_spec`（含 `demand` 需求闸）→ PASS
- G0 已签（`still_gate --local-only --sign 跳舞组`，含 subject_ratio）
- 执行会话渲染 + 装配后，`strict_qc --min-motion 4.0` **一次跑完**，**把要写的字段一次写齐**：
  `punch_check`（dance 无 → 跳过）/ ASR（dance `line=''` → 无）/ `motion` / `audio_gap` / `subs_residual` / `g5_note` / `qc_writer="跳舞组/交接单"` 等
- **脚本重写 qc 时写 `qc_writer`**；不要多次覆盖同一 qc 字段

## 审查部签后（任何人不得再写 qc.json）

- **审查部签完 = qc.json 冻结**。我组只读，**不再 `strict_qc` 重写、不再补字段**
- 要补字段/改注记 → 先告知审查部**重签**；注记、prev、证据 → **只写 `06-qc.md`**
- 换片（sha 变）→ **必须重签**（否则 `QC_STALE_SHA`）
- 签后改 qc → 签核作废（`QC_SIGN_MODIFIED` / `QC_STALE_SIGN`：列出 changed 字段 + 时间 + `_qc_writer`）

## 送审请求（G4 过 → 审查部）

`session_send` 审查部 `session-9a82955c-c225-4f93-a412-37e699116332` + 值班 `session-db051b1d-3fc0-48bc-af81-b05f728e57a5` + 写 `state/render-orders/_inbox/跳舞组.md`
内容：slug / final 路径 / qc 路径 / G4 读数（motion、时长、LUFS、耳顶、subject_ratio）/ 抽帧证据 / 交接单路径 / 请求 G5。

## 自检清单（送审前逐条打勾）

- [ ] `check_spec` PASS（demand 非空）
- [ ] G0 已签（耳顶 y、画幅、脚落地、subject_ratio）
- [ ] `strict_qc --min-motion 4.0` 一次跑完、fails=[]、字段一次写齐、`qc_writer` 已写
- [ ] `subs_residual` 通过（底部无残留字幕）
- [ ] 抽帧：0.5/6/12s + 左下角标在 + 文案窗口 0–5.0s + 耳顶不裁
- [ ] 交接单完整、inbox 已记、三件套已发（审查部+值班+inbox）


## 追加（2026-12-17，v16 之后；审查部 21:40 要求）

1. **spec `hook` / `hook_sec` 送审前必须非空**（v15/v16 曾空，执行会话补填）——出 spec 时一次写满，G2 检查。
2. **qc 必须含 `asr`**：全片 medium + 0–5s 原文 **+ 参考音对照判定**（同参考音单跑 → 同幻听句 = 无人声/歌词/口播）。v16 送审漏跑，靠 06-qc 补记；**下条起送审前跑**。
3. **`subs_residual` 必须为结构** `{checked, detected, pass}`，不是字符串（v16 落成 "none（…）"）。
4. **签后补证据只写 `06-qc.md` / 证据目录**，不写 qc.json（同 07:38 SOP）。
