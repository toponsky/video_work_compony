# 空档/拦截报告 · 12-13 08:30 slot2（生活真相 kettle）· 2026-12-12 22:30 建队列班

> 报：开发部 · 22:30 建队列班（只建队列，不出片、不渲染、不发布）
> 结论：**slot2 留空**。`20261213-insight-kettle` 未过建队期 QC 4 项查 → 不得进 12-13 队列。
> 队列：`content/queue/2026-12-13.json`（blocked[0]、empty_slots_note["2"]）

## 1. 4 项 QC 查结果（company/23-quality-gate.md G5 口径）

| 查项 | 结果 |
|---|---|
| `content/output/20261213-insight-kettle/qc.json` 存在 | ✅ 存在（mtime 16:17） |
| `fails` 为空 | ✅ `fails=[]` |
| 有 `human_checked`（人工签核） | ❌ **缺失** |
| `qc.json` 比 `final.mp4` 新 | ✅ qc 16:17 > final 14:15 |

**发布闸门实测**（只读，未发布）：

```
$ python3 -c "import sys;sys.path.insert(0,'scripts');import daily_publish as d;d._qc_gate({'slug':'20261213-insight-kettle','file':'content/output/20261213-insight-kettle/final.mp4'})"
QC_UNSIGNED 20261213-insight-kettle：机检过了但没人眼签核（--sign + --human-ok 六项）
exit=8
```

## 2. 根因与时间线

1. **15:03:39** 生活真相组完成 G5 签核，签核记录写在当时的 `qc.json.human_checked`（证据 `content/output/20261213-insight-kettle/g5-evidence.md`，六项 + 三项实测齐全）。
2. **16:03–16:17** 执行会话为落实 `D-20261212-11`（ASR small→medium 复核）与 `D-20261212-13`（QC 单实例）**整跑一次 `strict_qc`**；该次**未带 `--sign`**，按 `strict_qc.py` 逻辑写出新 `qc.json` 时**覆盖了 15:03 的 human_checked**。
3. `qc_assembly.note` 自述「两版数值完全一致」并引用 `qc.json.bak-1503`，但**该备份文件实际不存在**（`ls` 查无）→ 签核记录无副本可恢复。
4. **22:30** 建队列班按 4 项查发现 → 拦下；`state/buffer.json`（20:03）与 `state/queue-plan-2026-12-13.md`（20:15）仍把 kettle 记为「已签 ready」，两边口径自此不一致。

## 3. 另一条连带约束：生活真相每天 ≤1 条

- `state/policy.yaml` 生活真相 `daily_max_1`；`reviews/2026-12-12-review.md` §五 与 `state/next-plan.md` 12-13 计划 #2 均指出「kettle（08:30）+ ricepot（18:00）= 同日两条说教/科普型」是双冲突。
- 本班处置：**全天只留 1 条（slot4 ricepot，已签核可发）**，kettle 不进队列 → 双发冲突消解。
- 因此 **kettle 即使补回签核记录，也只能「替换 ricepot」、不能与 ricepot 并列**。

## 4. 补签路径（不改判据，只补回被覆盖的记录）

由**生活真相组**（签核权在组）确认后：
- 把 `human_checked` 写回 `content/output/20261213-insight-kettle/qc.json`：
  `{"by":"生活真相组","at":"2026-12-12T15:03:39","items":["same_person","background","props","joke","subs","badge"]}`，并加一句 note 说明「15:03 签核被 16:17 无 --sign 整跑覆盖，按 g5-evidence.md 补回；机检数值沿用 16:17 整跑（qc_assembly 已记两版数值一致）」。
- **不是放宽判据**：fails/motion/响度/ASR 数值一律沿用 16:17 整跑结果，不重跑、不改阈值。
- 补完再跑一次 `scripts/daily_publish.py --precheck` 验证 `QC_OK`。

## 5. 08:30 保档选项（需 CFO/主管一句话，08:00 前）

| 选项 | 内容 | 结果 |
|---|---|---|
| 默认（本队列） | slot2 空、slot4 ricepot | 08:30 全空（slot1 新闻空档 + slot2 空）；12:30 c16-REDO；18:00 ricepot + v10 → 当日 3 条 / 2 批 |
| 保档（推荐给 CFO） | 把 slot4 ricepot **移到 slot2**，slot4 空、18:00 只发 v10 | 08:30 ricepot；12:30 c16-REDO；18:00 v10 → 当日 3 条 / 3 批；与 12-13 计划 #2 ①「08:30 保档、18:00 只发 v10」同向；需一句话撤 `D-20261212-14` 的 slot4 定版 |
| 补签置换 | 先补 kettle 签核，再 kettle 顶 slot2、ricepot 撤回池 | 仍用未发过的已签片，不违 daily_max_1；代价：ricepot 15:39 成片闲置、CFO 要为「哪条上」签字 |

> 本班未擅自改排期（`D-20261212-14` 由 CFO 20:15 定版），只把选项写清；队列只补不重写（坑库 H4）。

## 6. 连带影响

- `state/buffer.json` 的「kettle 已签」口径失真（20:03 扫描时 qc.json 已被覆盖）；`state/queue-plan-2026-12-13.md` 同。
- **建议（非本班职责）**：给 `strict_qc.py` 加保护——`qc.json` 已存在 human_checked 时，无 `--sign` 的重跑**保留旧签核字段并告警**，避免整跑覆盖签核记录再次发生（本次是第 1 次，但属制度性风险）。

## 7. 证据

- `content/output/20261213-insight-kettle/qc.json`（无 human_checked）｜`qc-fullrun.json`｜`g5-evidence.md`（15:03 签核证据）｜`qc.json.bak-1503`（不存在）
- `scripts/daily_publish.py` `_qc_gate()`（只认 fails / human_checked / 新旧三项）
- `company/23-quality-gate.md` §0 / §7
