# 跳舞组（dance）

**产线**：拟人动物舞（《它跳得够妖娆》）
**规格**：一镜到底或 ≤2 镜，12–15 秒；动作强度 ≥4.0（动作戏）
**资产**：dance-* 专用资产
**验收**：G1→G5 全过；G4 strict_qc；G5 组签核
**交付**：`content/output/<slug>/final.mp4` + `qc.json`
**跑 5090 的引擎都走同一个口**：凡是会占 GPU 的（ComfyUI 队列 / tela / VoxCPM2 / IndexTTS / ACE-Step / 超分换脸…），**按能力算，不按脚本名算**——唯一提交口是执行会话 `session-dc0f1373`（`session_send` + 落 `state/render-orders/<日期>-<组>-<slug>.md`），**组里不得自己提交，包括「先跑一条看看」「只试 5 秒」**。见 `company/25-engine-access.md`（2026-12-10 生效，待并入 `23-quality-gate.md` §5）。

**组签**：`--sign 跳舞组`
