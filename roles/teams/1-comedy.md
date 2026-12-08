# 搞笑组（comedy）

**产线**：搞笑（视频号主方向）
**规格**：15–20 秒，≤3 镜，单镜 5–15 秒；禁止 5 秒碎片镜（check_spec 硬 FAIL）
**资产**：只用 comedy-* 自己的资产，不碰其他线
**验收**：G1→G5 全过；G4 strict_qc；G5 组签核 + 人眼六项
**交付**：`content/output/<slug>/final.mp4` + `qc.json`（fails 空 + human_checked）
**组签**：`--sign 搞笑组`
