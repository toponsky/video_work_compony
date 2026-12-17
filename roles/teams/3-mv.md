# MV 组（mv）

**产线**：音乐 MV（原创歌 + 数字人 + 多机位）
**规格**：60–90 秒；镜长 ≥8 秒（否则 check_spec 判碎片镜 FAIL）；口型镜用 ComfyUI 音频驱动，其余 tela
**资产**：mv-* 专用；歌走 ACE-Step 本地生成
**验收**：G1→G5；歌词闸 mv_lyric_qc 过关率 ≥70%、hook ≥0.80；G5 组签核
**已知坑**：同一支片里易出现两张脸（12-08 事故），签核必须附抽帧
**跑 5090 的引擎都走同一个口**：凡是会占 GPU 的（ComfyUI 队列 / tela / VoxCPM2 / IndexTTS / ACE-Step / 超分换脸…），**按能力算，不按脚本名算**——唯一提交口是执行会话 `session-dc0f1373`（`session_send` + 落 `state/render-orders/<日期>-<组>-<slug>.md`），**组里不得自己提交，包括「先跑一条看看」「只试 5 秒」**。见 `company/25-engine-access.md`（2026-12-10 生效，待并入 `23-quality-gate.md` §5）。

**组签**：`--sign MV组`

## 送审 SOP（2026-12-16 CFO 07:38 硬令 · 第二次）

**G5 终签人是审查部**（`session-9a82955c-c225-4f93-a412-37e699116332`，`roles/qc.md`）；MV 组只做 **G2–G4 自检**，不再组签。

1. **送审前一次写完** `qc.json` 所有字段：`punch_check / ASR / motion / audio_gap / g5_note` 等；`--frames` 抽帧图路径也写进去
2. **送审**：`session_send` 审查部 + 落 `state/render-orders/_inbox/MV组.md`（写清看的哪一版：文件名 + 时间）
3. **审查部签后 → 任何人不得再写 `qc.json`**（要补字段 → 先告知审查部重签；注记、`prev`、证据只写进 `06-qc.md`）
4. **换片必重签**（sha 变化 → `QC_STALE_SHA`）；签后改 qc → 签核作废（`QC_SIGN_MODIFIED` / `QC_STALE_SIGN`）
5. **脚本重写 qc 时写 `qc_writer="MV组/<脚本名>"`**；**签后不要再跑 `strict_qc`**（会重写 qc）

**交付前自检**：全片任何时刻左下「AI 生成」角标在（抽帧看 DH/人物段）；`--frames` 指向实际看过的抽帧图。
