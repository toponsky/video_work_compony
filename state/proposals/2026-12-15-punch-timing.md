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
