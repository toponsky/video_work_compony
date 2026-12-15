# 提案：搞笑线 punch 时点「按成片实测建/校」（2026-12-15）

> 提案人：开发部主管（05:40 例会前）｜**未改 `company/`**，等 CFO/Owner 批

## 起因：三次错位（同一病）
| 片 | spec punch 时点 | 实测 | 症状 |
|---|---|---|---|
| c22-scale88 | 13.0 | 13.4 | BGM 早断 0.4s |
| c29-onebite | 13.2 → 改 14.24 | 14.24 | BGM 早断 0.54s（重装 B） |
| c28-sweater | 13.2 → 改 13.76 | 13.76 | BGM 断 13.2 vs 末句 13.76（早 0.56s）；freeze 15.1 < 末句 15.40 |

**共同点：`punch.bgm_stop_at/freeze_start` 是按稿子字数估的，不是按成片实测的。**
**三次都靠 G5 note 事后修 → 说明"建 spec 时没有实测锚"。**

## 已定口径（c20/c29/c28 三次实证）
```
① BGM 硬断 = **笑点句开口**（不是句尾、不是 punchline_at 的估值）
② freeze_start ≥ **末句结束 + 0.05s**（否则定格压末句尾）
③ 词级对齐用 **whisper medium**（D-20261214-19：判定一律 medium，small 只粗筛）
```

## 修法（三条，建议按此批）
```
1 建单/装配前：先跑一次 whisper medium 词级对齐（assemble 后、G4 前），把末句结束、笑点句开口写进 spec
2 check_spec 加**提示**（不改判据）：freeze_start < 镜头总长 → warn（已做，2026-12-15 01:20）
3 装配脚本：punch.bgm_stop_at 缺省 = 笑点句开口（未实测时不许留空）
```
**不改任何 G4/G5 判据**；不动 company/ 的既有条文，等批后再把上述 ①②③ 写进 `company/23-quality-gate.md` 附则。

## 回归（批后）
- c22 / c29 / c28 重跑：punch 时点应落「实测值 ±0.05」；
- 若某片无笑点句 → 不设 bgm_stop（保持现状）；**不自动生成 punch 时点**。


---

## 2026-12-15 03:42 · 追加（值班经理 03:18 裁定后定案）：**实际定格起点 = `_joined` 时长；`freeze_start` 字段不生效**

- **实证（我核脚本 + 文件）**：`scripts/tela_assemble.py` L238–244 定格=`tpad=stop_mode=clone` 加在 `_joined` 末尾；`freeze_start` 仅作 `laugh.at` 默认 fallback（L135），**不移动定格起点**。
- **c28 v3**：`_joined`=15.3333s、`_video`=16.2917s → 实际定格 **15.33 起**；末句 13.76–15.40 → 压 **0.067s ≈ 1.6 帧**（`punch_measured.freeze.start=15.46` 为 **nominal**，非实际）。
- **对照**：c20/c22/c29 的 `_joined` 均为 **15.375** → 实际定格 15.375（c22 末句 15.28 未压；c29 末句 15.36 → +0.015 未压）；**c28 v3 是今晚唯一实际压帧（1.6 帧）**。
- **裁定**：接受 c28 v3 收片（1.6 帧边缘、不因 1.6 帧废片；不重装/不重渲/不改已签 qc）；**留痕更正**：`punch_measured.freeze.start` 记 nominal，实际按 joined。
- **建单/校验新规**：**Σshots（含引擎垫帧 → joined 实测）≥ 末句结束 + 0.05**；**punch 时点判据按 joined 实测复核**（c20/c22/c28/c29 复盘口径）；建议开发部**实现真实 freeze_start 或删除该字段**；`check_spec` 加提示。

## 追加（2026-12-15 03:20，值班核出「定格起点模型」）

**旧实现真相**：`tela_assemble.py` 只用 `freeze_sec`（tpad clone 加在 joined 末尾）；
**`punch.freeze_start` 不生效**（仅作 laugh.at 缺省值）。所以「定格起点 = joined 时长」。
- c28 v3：shots 8.0+7.1=15.1 → joined **15.333**；末句 15.40 → 实际压 0.067s（≈1.6 帧）
- c22（末句 15.28）/c29（15.36）实际未压；c20 判 B 主因 BGM 早断 1.16s 仍成立

**已修**（2026-12-15 03:25）：
1. `tela_assemble.py`：**freeze_start 若 ≤ joined−0.02 → 先 trim 到该点再定格**（真正生效）；
   freeze_start > joined → 打印 WARN，定格落片尾
2. `check_spec.py`：`freeze_start > Σshots + 0.2` → warn「定格实际不生效」
3. **建单校验新规（值班定）**：`Σshots（实际 joined，含引擎垫帧）≥ 末句结束 + 0.05`

**测试**：c28 clips 重装（`--no-bgm --no-upscale`）：
- freeze_start=15.46 > joined 15.333 → WARN、16.29s（与已签版一致，**未改已签 qc**）
- 改 freeze_start=14.0 → trim 生效、15.0s ✓

## 追加（2026-12-15 03:28，值班定稿口径 + 装配后抽帧验证清单）

**建单口径（硬件条件）**
```
freeze_start = 末句结束 + 0.05
且 joined（Σshots 含引擎垫帧）≥ freeze_start + 0.02
即：Σshots ≥ 末句结束 + 0.07
末句结束必须 whisper 词级实测（medium）；check_spec 只能核 freeze_start vs Σshots
```

**装配后抽帧验证清单（punch 四项 + 两项）**
| # | 项 | 做法 | 通过 |
|---|---|---|---|
| 1 | BGM 断 | 抽帧/波形看断点 | 断点 = 笑点句开口（±0.05s） |
| 2 | 定格起 | 逐帧差（freeze_start−1 帧 vs +1 帧） | 起于 freeze_start（±0.05）；末句完整 |
| 3 | 笑声 | 听/波形 | 落点 = laugh.at，不压末句 |
| 4 | 末句完整 | whisper medium 末句 | 逐字完整（D-19） |
| 5 | qca sha | human 签核后 qc 的 assembly sha | = final sha |
| 6 | E4 | strict_qc 帧差 | 0 命中 |

**已签留档**：c28（e2baf51c）不重装、不改 spec/qc；check_spec 报 warn 是预期；**将来复用该 spec 须先改 freeze_start**。
