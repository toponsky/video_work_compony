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
