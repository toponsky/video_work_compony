# YouTube 上传记录 · 20261215-longform-01（D-20261215-07）

> 规则（CFO 2026-12-15 20:32）：**任何 YouTube 上传（API 或 UI）前先跑 gate_align + vo_qc，把结果写进本记录**。
> 叫「记录」不叫「闸」：UI 路径没有拦截能力，只能留证据；**没有这段记录的上传 = 未核**。

| 字段 | 值 |
|---|---|
| slug | `20261215-longform-01` |
| 文件 | `content/output/20261215-longform-01/final.mp4` |
| **sha256** | `ba709f2a3593c951a180617d221f50b1b54d4b6c56999f29556c945f9057cda5` |
| 时长/分辨率 | 513.05s / 1080×1920 |
| **gate_align** | `GATE_ALIGN_OK` · `SUMMARY 1 OK / 0 FAIL`（2026-12-15 13:14 产品部签后复跑） |
| **vo_qc** | **PASS** · I −16.1 LUFS · TP −1.9 dBTP · 静音 0.0% |
| **G5** | 产品部 2026-12-15T13:14:39（六项） |
| **方式** | **UI**（YouTube Studio，ego 已登录会话；`sau` 仍 invalid → API 路径不可用） |
| URL | https://youtu.be/qk-PrFgFB9M |
| 标题 | AI 做短视频，一条到底花多少钱？我们 30 天的账本 |
| 上线时间 | 2026-12-15 20:17（Public / Published） |
| 上传前检查 | Studio「Checks complete. No issues found.」100% |
| 48h 判死线 | **2026-12-17 20:17**（判据 AVD：≥90s 继续 / 60–90 改 3 分钟 / <60 停） |

## 补记（诚实）
- 本次 UI 上传**未事先写入本记录**（当时未立此规）→ 20:32 按 D-20261215-07 补齐；上传前实际已确认 G5 已签 + gate_align OK + vo_qc PASS（CFO 自述），**记录缺失 ≠ 未核，但按新规算"补记"**。
- **`sau` 登录仍 invalid** → 本次靠「有人在 ego 里登录」；无人登录则无法上传。


## ⚠️ 22:10 发现：上线版（ba709f2a）**音频空洞** → 已下架 + 修复
- 事实：`ffmpeg -f concat -c copy` 拼**异构 AAC** → 段边界丢音；ep1 容器 513.05s / **解码音频 415.55s**（16 处 / 97.5–100.7s），**覆盖全部 18 段 DH 口播 → 数字人无声**。
- 处置：**CFO 22:29 已将 YouTube 改 Unlisted**；48h 判死线作废（新上传起算）。
- 修复（23:12）：WAV 源重建音频 → `-c:v copy` mux → **新 final `8938412a`（513.0s）**；`audio_gap_check` **OK（decoded 512.98 / gap 0.02）**；
  重跑 QC **ASR 从成片音轨**（DH medium min 0.582）→ fails=[] ｜−16.3 LUFS/TP −2.1｜产品部 **23:12:52** 重签（sha256_12=8938412a）→ gate_align 1 OK。
- 待办：**Owner/CFO 重传**（新片）；重传后按本记录填 URL + 新上线时刻 + 48h 新判死线。
- 新增硬闸：`strict_qc AUDIO_GAPS`（解码音频 < 容器−0.5s → FAIL）；`scripts/audio_gap_check.py`；**QC 的 ASR 一律从成片音轨**。
