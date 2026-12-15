# 长口播 12-15 · G5 待签记录（12:46）

**成片已冻结（ba709f2a）**，待产品部 G5。

| 项 | 状态 | 证据 |
|---|---|---|
| final | **ba709f2a** / 513.051s / 39,780,474B / 12:24 | `content/output/20261215-longform-01/final.mp4` |
| vo_qc | **PASS** I −16.1 LUFS / TP −1.9 / 静音 0% | 12:28 主管实跑 |
| qc.json | fails [] / lufs −16.1 / qc_assembly 在 | 12:24 |
| G0 | **产品部 12:27:12**（覆盖 12:25 stills） | `stills/.feet-checked` |
| check_spec | **PASS**（65 镜 / 509.92s / DH 18.7%） | 12:28 主管实跑 |
| gate_align --slug | **唯一 FAIL：QC_UNSIGNED（human_checked 空）** | 12:46 主管实跑 |
| 字幕遮挡 | **已修**：卡片内容 y≤1250；字幕带 1265–1560；350s 不再压图注 | 主管 12:28 抽 350s 帧 |

**过程（3 个 sha：8f32a1c2 → 78f41b87 → ba709f2a）**
- 8f32a1c2：−17.0 LUFS/TP −1.3（vo_qc FAIL）→ 重混
- 78f41b87：−16.3/TP −2.0 PASS，但**字幕压住 350s 柱底/图注**（产品部 11:47 拒签）
- ba709f2a：卡片安全区（y≤1250）+ 混音 −16.1/TP −1.9 → **PASS**（12:24 冻结）

**教训：签核前必须 freeze（成片+stills）；freeze 后任何改动都作废 G0/G5。**（本例 1 小时 3 个 sha → 产品部连签 3 次）

**owner**：产品部（G5 六项）｜**时限**：12:45（已过）→ 记「G5 待签」，**明天 09:00 前收**（YouTube 无当日硬发布；不占 12-16 队列）
**签后动作**：`human_checked` 写入 qc.json + `gate_align: GATE_ALIGN SUMMARY 1 OK / 0 FAIL` → 主管复核 → 长口播闭环
