# 事故 · 长口播成片音频空洞（concat -c copy 异构 AAC）· 2026-12-15 22:00

> 记录：协调员 lead｜发现：22:00（ep2 音频排障时顺查 ep1）｜状态：ep1 未上线（YouTube invalid）→ 可修；ep2 已用 WAV 源重建

## 1. 事实
| 片 | 成片 | 音频包 gap>0.1s | 解码样本时长 / 容器时长 | 结论 |
|---|---|---|---|---|
| **ep1** `20261215-longform-01` | final **ba709f2a**（G5 产品部 13:14:39 / 8.5min / YouTube 版） | **16 处 / 合计 100.68s**（每个 gap 覆盖 dh01–dh18） | **415.55s / 513.05s** | **DH 18 段口播全哑**（仅图表旁白/BGM 有声）；未上线 |
| ep1 `build/raw.mp4` | concat 中间件 | 16 处 / 98.64s | — | 病灶在 concat |
| ep2 `20261216-longform-02` 旧 final | 02495d2a / 40806cf0 | 音频在 ~103s 后不可解 | 100.45s / 185.06s | 作废留档 |
| **ep2 新 final** | **b894fdbc**（21:53） | **0 处** | **184.991s / 185.0s** | 用 WAV 源重建 ✓ |

## 2. 根因
- `concat -c copy` 拼接**异构 AAC**（DH clips = ComfyUI 输出 vs 图表/卡片 clips）在段边界产生不可解/丢失帧 → 音频时间戳空洞（DH 段整段丢音）。
- ep1 QC 漏过原因：**ASR 采的是源 wav（drv/vo），不是成片音轨**；静音闸被 BGM bed 掩盖（bed 填满空洞）。

## 3. 处置
- **ep2**：已用 WAV 源（drv/*.wav + vo/*.wav + 首尾静音 + bed）重建 184.991s 音频 → `-c:v copy` → b894fdbc；DH medium 从成片音轨重跑 → 专项 QC → G4 → G5。
- **ep1**：同法重建 513.05s 音频 → `-c:v copy` → 新 sha → **从成片音轨**重跑 ASR/静音/vo_qc/E4/ratio → 产品部 sign-only 重签 → gate_align → 更新 `state/longform-verdict.md`。未上线，无对外影响。
- **根治（开发部）**：assemble 的 `-c copy` concat 异构音频 → `-c:a aac` 重编码 或 视频 concat + WAV 混音。
- **新增 QC 硬闸（待开发部落）**：① 音频 packet gap>0.2s 数 == 0；② 解码样本时长 ≈ 容器时长（±0.5s）；③ ASR/静音闸**必须采自成片音轨**（禁 drv/vo 源）；④ longform 专项 QC 固化为脚本。
