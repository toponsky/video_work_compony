# 12-18 / 12-19 建队 precheck 数据包（生产班 80e3cbce · 2026-12-16 21:55 实测；供 22:30 建队班/值班 取值）

> 只钉数据；`content/queue/2026-12-18.json`（16:21:36Z 值班骨架）与 `content/queue/2026-12-19.json`（待建）由 22:30 建队班/值班写。

## A. 12-18 队列（骨架已有 s1/s2；s3–s5 待 22:30 写入）

| slot | 时点 | slug | 时长 | 审查部终签 | final（sha / size） | 门禁 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | 08:30 | `20261217-news-seniorcycle` | 48.21s | 19:41:49 ✓ | **9a6d58d1b471** | gate 1 OK | **ready（已在队列）** |
| 2 | 08:30 | `20261217-insight-cc-hotpot`（CC《热菜别等凉》） | 15.54s | 20:32:18 ✓ | **3b53be62** | gate 1 OK | **ready（已在队列）** |
| 3 | 12:30 | `20261216-c27-dogtable`（2 镜） | 25.5s | **20:46:46 ✓** | `7d9fdde4` / 16,993,163B | **gate 1 OK（21:49 实跑）** | 待写入 → ready |
| 4 | 18:00 | `20261216-c25-orange-3shot`（3 镜） | 29.0s | **20:32:18 ✓** | `8a635a28` / 21,684,274B | **gate 1 OK（21:49 实跑）** | 待写入 → ready |
| 5 | 18:00 | v15（候选） | — | — | **未见目录/final**（`20261215-dance-rabbit-mei-v15` 不存在；最新 v14 12-15） | — | **若 22:30 前未成 → s5 空 + empty_slots [5] + 报备（4/5）**；若成 → 补（需 gate 1 OK + 审查部签） |

- 建队后应：`gate_align --queue 2026-12-18` = **4 OK（s1–s4）/ 0 FAIL**（若 v15 成 → 5 OK）；`precheck` = **4 可发/0 坏**（或 5）；`empty_slots [5]`（若 v15 未成）；发次 08:30 [1,2] / 12:30 [3] / 18:00 [4,5]。
- **未入 12-18**（打回/返工）：B3 `20261216-c27-dogtable-3shot` 7267e19b（审查部 21:06 打回：开头 props 穿越 0.0–0.4 狗在桌上→0.5s 跳回扛箱→2.8s 才开箱 → shot1 重渲 → 12-19）；c26-3shot（打回待定 → 12-19 待定）；pilot02（G4 齐 20:40 → 送审查部）；pilot03（DH 18/18 21:08 → 超分 → 夜班装/QC/G4/送审 ~23:00）；lf04（送审中）。

## B. 12-19 队列（**未建**；夜巡 5780 口径：s2 羽绒服 pending / s4 c28-sweater / s3 c26 待定 / s1+s5 空报备）

| slot | slug | 现状（21:55 实核） | 建队写法 |
|---|---|---|---|
| 1 | — | 空（报备） | 空 + `empty_slots` 含 1 |
| 2 | `20261219-insight-down`（羽绒服《羽绒服别干洗》） | spec `content/2026-12-19/20261219-insight-down.json` 21:26（3×5.0s；check_spec PASS 3 warn 无-end）；G0 21:25:17；stills 3 新（返工 2：s01 同款绗缝左塌右蓬 / s03 背景件浅米白；ratio 15.37/16.0/15.09）；**渲染 21:49 起**（t01 21:52；tela 34330 → 3 镜 ×~2.5min → clips ~22:00）；**无 final** | **s2 = `20261219-insight-down` pending**（审查部口径 slug）；渲完 → 复测+拼图+badge_check+ASR medium → 送审查部 → 签后 生活真相组回填 ready |
| 3 | `20261216-c26-parcel`（c26，待定） | 待定（c26 shot3 重渲 → 12-19 待定；未起动） | 待值班/产品裁：成 → 写入；否则空/不列 |
| 4 | `20261214-c28-sweater` | final `20261214-c28-sweater/final.mp4` 03:08 / **e2baf51c** / 16.29s；qc 21:40 **fails=[]**（−15.61 LUFS；ASR 0.83/0.931；qca=e2baf51c）；`06-qc.md` 21:01；**human None（待审查部签）**；`gate_align --slug` = 仅 QC_UNSIGNED | s4 = c28-sweater **pending**（待审查部签 → ready；签前 gate 仅 QC_UNSIGNED） |
| 5 | — | 空（报备） | 空 + `empty_slots` 含 5 |

- 12-19 候选补充：B3 `20261216-c27-dogtable-3shot`（shot1 重渲后 → 12-19 候选）、pilot03 `yt-pilot-03-snow`（DH 18/18 21:08 → 超分 → 夜班 QC/送审 ~23:00）、lf04 `20261217-longform-04`（送审中）——是否入 12-19 五档由 值班/产品 22:30 裁；**未签不顶**。
- 建队后应：`gate_align --queue 2026-12-19` 按实际；`precheck` 应 0 坏（pending 待渲/待签 非故障）；`empty_slots` 写清（1、5 或按裁）。

## C. 21:55 快照
- 12-18 现：2 ready（s1/s2）+ s3/s4 可写（gate OK）+ s5 未见 v15 → 预期 **4/5**（或 5/5 若 v15）。
- 12-19 现：s2 渲中（clips ~22:00）/ s4 待签 / s3 待定 / s1+s5 空 → 预期 **2–3 条**（s2 羽绒服、s4 c28-sweater，+ s3 若 c26 成）。
- 12-16 4/5（slot5 lf02 deferred；D-20261217-03）；12-17 4 可发（RPPI c48487d1e5a7 / wrapfilm 8b0dfca2 / c23 26d24580 / c24 7232abc6 + slot5 空）。
