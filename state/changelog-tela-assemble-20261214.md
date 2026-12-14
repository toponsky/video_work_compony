# 变更记录 · `scripts/tela_assemble.py`（2026-12-14 05:42，主管有条件批）

> 授权：开发部例会 2026-12-14 05:43「(a) 11:00 前改完 + c20 回归；(b) 不许改 QC 阈值；(c) 写变更记录」

## 改了两处

### ① `punch.bgm_stop` 生效（此前被静默忽略）
- **问题**：spec 写 `bgm_stop: true` 但脚本只认 `bgm_gap_at/bgm_gap_sec`（挖洞 0.02 电平）+ 侧链 ducking，
  **BGM 从不在笑点处停**。c18/c19/c20 三片都是我事后用 ffmpeg `atrim` 手工兜的（并在 qc note 里自首过）。
- **改法**：`bgm_stop=true` 且 `punchline_at>0` 时，BGM 链改为
  `aresample=48000,atrim=0:<punchline_at>,volume=<gain>,afade=out(0.05s)`，**不循环、不恢复**。
- **回归**：c20 重装后 **14.1s 窗口 −71.4dB**（13.9s 为 −17.5dB）→ **落差 54dB，硬断在 14.16s**，与手工版一致。

### ② 响度「一次到位」（取消两步法）
- **问题**：旧链 `amix → alimiter=0.95 → loudnorm=I=-15:TP=-1.5`，但因 AAC 二次编码与 limiter 位置，
  成片峰值会冲到 −0.5dB；我 12-13 夜里只能**再手工压峰**，把 LUFS 从 −15.65 压到 **−18.51**（掉 3dB）。
- **改法**：混音后 `loudnorm=I=-15:TP=-1.5:LRA=11,alimiter=limit=0.84:level=disabled`，
  中间件由 `.m4a` 改 **PCM `.wav`**（少一次 AAC 编码），最终只编码一次。
- **QC 阈值未动**：仍是 **peak ≤ −1.0dB / LUFS ≥ −20**。

## c20 回归对比（同一批 clips、同一 spec、同一 bgm）

| 项 | 旧版（12-13 签署，手工压峰） | **新版（一次到位）** | 判定 |
|---|---|---|---|
| peak | −3.2 dB | **−1.5 dB** | 都 ≤ −1.0 ✓ |
| LUFS | −18.51 | **−14.5** | 都 ≥ −20 ✓；新=目标 −15 |
| BGM 硬断 | 手工 ffmpeg atrim | **脚本内建**，14.16s / 落差 54dB | ✓ |
| ASR | 0.81 / 0.82 | **0.83 / 0.82** | ✓ |
| `strict_qc` | fails=[] | **fails=[]** | ✓ |
| 时长 | 16.333s | 16.333s | ✓ |

**结论**：新路径**一步拿到目标响度**（−14.5 LUFS / −1.5dB 峰），不再需要事后压峰，**且 BGM 硬断自动生效**。
搞笑组可以恢复使用 `bgm_stop: true`（不必再退回 `bgm_gap_at`）。

## 回滚
`/tmp/tela_assemble.py.bak`（改动前原文件）；如需回滚：`cp /tmp/tela_assemble.py.bak scripts/tela_assemble.py`

## 补充回归 ②：**无 BGM / 非搞笑片路径**（主管 05:50 要求，09:00 前）

- 样本：`20261214-insight-grease`（无 `punch`、无 BGM，`--no-bgm`），同批 clips 重装
- 目的：这次改的是**全局响度链**，要确认**非 BGM 路径**不被带偏（阈值不变）

| 项 | 旧版（12-13 签署） | **新版** | 判 |
|---|---|---|---|
| peak | −3.2 dB | **−3.2 dB**（完全一致） | ✓ 未带偏 |
| LUFS | −15.85 | **−15.82**（差 0.03） | ✓ 未带偏 |
| 时长 | 15.542s | 15.542s | ✓ |
| ASR | 0.68 / 0.68 / 0.82 | 0.68 / 0.74 / **0.87** | ✓（更好） |
| strict_qc | fails=[] | **fails=[]** | ✓ |

**结论**：非 BGM 路径**峰值/响度零漂移**（−3.2dB / −15.8x LUFS 与旧版一致），**改动只影响 BGM 与 punch 分支**。
**两条回归（c20 有 BGM + grease 无 BGM）均通过 → `bgm_stop` 正式生效，搞笑组可恢复使用。**
