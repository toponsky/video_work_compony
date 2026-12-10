# MV 组（mv）

**产线**：音乐 MV（原创歌 + 数字人 + 多机位）
**规格**：60–90 秒；镜长 ≥8 秒（否则 check_spec 判碎片镜 FAIL）；口型镜用 ComfyUI 音频驱动，其余 tela
**资产**：mv-* 专用；歌走 ACE-Step 本地生成
**验收**：G1→G5；歌词闸 mv_lyric_qc 过关率 ≥70%、hook ≥0.80；G5 组签核
**已知坑**：同一支片里易出现两张脸（12-08 事故），签核必须附抽帧
**跑 5090 的引擎都走同一个口**：凡是会占 GPU 的（ComfyUI 队列 / tela / VoxCPM2 / IndexTTS / ACE-Step / 超分换脸…），**按能力算，不按脚本名算**——唯一提交口是执行会话 `session-dc0f1373`（`session_send` + 落 `state/render-orders/<日期>-<组>-<slug>.md`），**组里不得自己提交，包括「先跑一条看看」「只试 5 秒」**。见 `company/25-engine-access.md`（2026-12-10 生效，待并入 `23-quality-gate.md` §5）。

**组签**：`--sign MV组`
