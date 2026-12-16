# 12-16 建队交接单（2026-12-15 22:35 建队；12-15 23:30 值班经理/建队班 → 12-16 早班）

## 12-16 队列（`content/queue/2026-12-16.json`，已落盘）
| slot | slug | 状态 | sha | 时长 | G5 | 发次 |
|---|---|---|---|---|---|---|
| 1 | 20261216-news-sppi | **ready** | 6d059ebd | 51.375s | 新闻组 17:58:43（重签 v2） | 08:30 |
| 2 | 20261216-insight-sweater | **ready** | 51d91ab3 | 15.600s（+0.60 note） | 生活真相组 15:11:15 | 08:30 |
| 3 | 20261213-c19-deposit | **ready** | 7a59cb96 | 16.33s | 搞笑组 12-13 19:51:34（回填 sha） | 12:30 |
| 4 | 20261214-c29-onebite | **ready** | a4522807 | 16.33s | 搞笑组 02:23:46（回填 sha） | 18:00 |
| 5 | 20261216-longform-02 | **pending** | b894fdbc | 185.00s | 产品部 22:45–23:10 → 23:15 判 | 18:00 |

- 发次：**08:30 发 [1,2] / 12:30 发 [3] / 18:00 发 [4,5]**（slot5 23:15 未 ready → 只发 slot4；slot5 空 + `empty_slots:[5]` + 报备）。
- **empty_slots**：队列**未写**（slot5 有人）；23:15 判：G5 未 → 写 `[5]`。
- **校验（22:35 实跑）**：`gate_align --queue` = **4 OK / 0 FAIL**（slot1–4 OK；slot5 FAIL 属 pending 预期：QC_STALE/UNSIGNED/FAIL（旧 strict_qc 坏 qc））；`precheck` = **4 条可发 / 0 坏 / 1 条待渲（PENDING，非故障）**；`queue_audit` 12-15 5/5 已发 0 待发。
- **12-16 08:00 preflight**；08:15/12:15/17:45 留时间戳；视频号若再失效 → 降级 dy+xhs + published_partial + 飞书 + 日报（补发 owner：当班值守→建队班→08:00 preflight）。
- **12-16 晚**：23:15 判 slot5：G5 签 + qc 覆盖 + gate_align 1 OK → ready（回填 sha b894fdbc + short + qc_assembly）；否则 slot5 空 + `empty_slots:[5]` + 报备（12-16 早班 G5 18:00 前 仍可赶）。
- **12-17 备货**：c23/c24/c25/c26/c27（2 镜）+ c23/c24/c25 3shot（8 条）+ B2 c26-3shot（final 22:06 67ddbdf0；待 G4/G5 → 9）；池 21 正选 + 1 备。
- **12-15 已 5/5 三平台齐**（无待补 sph）；news-gas 中台 BACKEND_ONLY 待 PATCH（协调员/发布班/IT）；补核 12-14（sph 恢复 → 可补）。
- **ep1 longform-01 音频空洞**（513.05/415.55；gap 97.5s）：修+重签+YouTube 重传 排 A′/B2 后/夜班（不占 12-16）；12-16/12-17 全库 audio_gap_check OK。
- **12-16 例会/SOP 待议**：ASR 从成片音轨；concat 禁裸 -c copy 异构；AUDIO_GAPS/audio_gap_check；strict_qc 拒 >120s；longform 专项 QC；DH 格差（5.167/5.875/7.292）；静音闸阈值（−40dB）；签核绑 sha（f9fe120）；同 slug 拒起（ae0f9ec）；--sign-only（a8fccd5）；_gpu_busy（43a0341）；alert 超时（9cbc1c9）；check_machine；F4 in-flight；起渲回执/派单回执；重活串行/内存治理；静音/提前起渲须报备。

## 22:45 更新（主管 22:44 裁决：A′ 不降级、不抢 23:15）
- **slot5 = longform-02 仍 pending**（b894fdbc；185.00s）；**23:15 判**：若 QC+G5 齐 → ready（回填 sha/short/qc_assembly）；**否则 slot5 空 + `empty_slots:[5]` + 报备**。
- **12-16 早班 必做（若 slot5 空）**：A′ QC（DH 18 段 medium [ctranslate2 合并 94.422s → 按偏移切段；~7–10min] + 图表 8 段 small [52.576s] + 数字逐项 + E4 + 静音 −40dB + subject_ratio + loudnorm/TP）→ **整体覆盖 qc.json**（fails=[]；`qc_assembly=b894fdbc/185.00s/28,484,500B/21:53:26`；note 含 重混 −16.2/旧 −16.99 作废/185.06 +2.07%/DH 格差 18×0.21s/spec 回填 21:26:23/3.08min/静音 −40dB 1.434s（−35dB 1.505s 贴边）/引擎 ctranslate2 合并切段）→ **产品部 G5（sign-only 对 b894fdbc；note 必写）** → `gate_align --slug` 1 OK → 改 queue slot5：ready + sha + short（≤16 字）+ qc_assembly + 清 `empty_slots` → **18:00 前 ready → 18:00 发 [4,5]**；若 12:00 前 仍 未 ready → 报 主管/CFO + slot5 空 + 报备（不硬签、不降判据）。
- **今晚 白捡条件**：22:58 前 QC 自己 跑完 + 产品部 G5 → 23:15 判 ready；否则 按 空槽 走（不追）。
- B2 `67ddbdf0` → strict_qc 排 A′ 后 → G4 → 搞笑组 G5 → 12-17 第 9 条（23:15 未 完 → 12-17 白天 补）；ep1 修 → 夜班（CFO unlist 22:29）；12-16 08:00 preflight；08:30 发 [1,2]；12:30 [3]。

## 23:18 补记（22:30 建队列班 cbbba25b 复核；23:15 判已过）
- **12-16 队列 5/5 ready**（`content/queue/2026-12-16.json` 23:03:23 版；值班经理 23:15 判 slot5 ready，23:17 复核不覆盖）：slot1 `20261216-news-sppi`（6d059ebd/51.375s）、slot2 `20261216-insight-sweater`（51d91ab3/15.600s）、slot3 `20261213-c19-deposit`（7a59cb96/16.333s）、slot4 `20261214-c29-onebite`（a4522807/16.333s）、slot5 `20261216-longform-02`（b894fdbc/185.00s，short「AI写作能替人写吗」）；`empty_slots: []`。
- **校验（23:22 复跑）**：gate_align --queue **5 OK / 0 FAIL**；precheck **5 可发 / 0 坏**；buffer_scan **缓冲池 20 条 + backup-only 1 条**（B2 c26-3shot 22:59:44 G5 入池；12-17 备货 9 条）。
- **建队班修正（已落 queue）**：c19/c29 desc 改准；slot5 gate/short/qcheck/qc_assembly/empty_slots/gate_state 补全；slot2→wrapfilm、slot3/4→c28-sweater backup；12-15 4 条嵌套 backup 四查全过、0 拦下。
- **仍需 CFO/鸣总**：longform-02 185.00s 超 company/23 G4「5–120s」（长口播专项 QC 非 strict_qc；无鸣总免审）→ 书面确认口径或改 ≤120s；发布闸四查已过（18:00 发 slot5 与否由 CFO 定）。
- **待渲 backlog 可上卡 <3**（D-42）：22:02/22:18 backlog-low 已响；B3 c27-3shot 22:58 就绪、23:02 起渲（1 条）；产品/开发仍需补 0 新图候选。
- 详 `state/audit/2026-12-15-queue-2026-12-16-audit.md`。

## 02:52 夜班收尾（12-15 23:30 夜班 → 12-16 早班；协调员 session-71f4d2a3）

### 12-17 队列：**5/5 ready**（`content/queue/2026-12-17.json`；值班经理 02:42 已复核）
| slot | slug | 时长 | sha256_12 | G5 | 发次 |
|---|---|---|---|---|---|
| 1 | 20261217-news-seniorcycle | 48.21s | 4dcedb8b047a | 新闻组 00:23:46 | 08:30 |
| 2 | 20261212-insight-ricepot | 16.25s | cc84e6cbdaba | 生活真相组 12-12 16:17:19 | 08:30 |
| 3 | 20261216-c23-sausage-3shot | 29.0s | 26d24580063f | 搞笑组 12-15 15:28:14 | 12:30 |
| 4 | 20261216-c24-quilt-3shot | 29.0s | 7232abc6cde6 | 搞笑组 12-15 17:13:34 | 18:00 |
| 5 | 20261217-longform-03 | 186.58s | 6ea3c64e5218 | 产品部 02:38:58（重建版） | 18:00 |

- `gate_align --queue` = **5 OK / 0 FAIL**；`precheck` = **5 可发 / 0 坏 PRECHECK_OK**；`empty_slots=[]`；schedule `08:30:[1,2] / 12:30:[3] / 18:00:[4,5]`。备选 B1 wrapfilm / B2 c23 2镜 / B3 c24 2镜（+c25-orange）。
- 12-16 队列 5/5 ready **未动**；`gate_align --queue` 5 OK/0 FAIL。08:00 preflight、08:30 发 [1,2]、12:30 [3]、18:00 [4,5] 照旧。
- 池：`buffer_scan` 02:39:55 = **17 正选 + 1 备**（approved 67；12-17 排走 3 条后）≥ 目标 12。

### 12-16 早班待办（夜班交）
1. **07:00 / 08:00 / 08:15 preflight_sph**（sph ~24h 到期 ~07:00；失效立刻飞书鸣总 + 降级口径）；08:30 发 [1,2]。
2. **B3 `20261216-c27-dogtable-3shot` G4 FAIL 2 条**（motion 0.7：s2/s3 action 复制 s1；punch 25.4 vs 成片 25.94 差 −0.54）→ 值班裁「不追」→ **12-16 白天重做**：改 s2/s3 action（逐镜不同，参考 c27 2 镜 motion 1.4）+ punch 25.94 重装 → strict_qc → G4 → 搞笑组 G5 → 12-18 备货第 10 条；旧版留档 `final-v1-g4fail.mp4`（ee98a69e）/`qc-v1-g4fail.json`。
3. **CC《热菜别等凉》**（12-17 第 11 备货）：spec `content/2026-12-17/20261217-insight-cc-hotpot.json` 23:50 + order `state/render-orders/2026-12-15-生活真相组-20261217-insight-cc-hotpot.md` 23:51 已落（0 新图；CFO 特批 D-20261215-09 已批）；静帧 qwen_compose 待合成（12-16 白天空档，3 张 ≈$0.13）→ 起渲。
4. **待渲可上卡 0** → 产品/开发白天补 0 新图候选（B3 重做 / CC / longform-04 冷备 / downjacket 12-16 18:00 spec）。
5. **ep1 修复 `8938412a`**：待 Owner/CFO 重传 + publish-notes（旧片 qk-PrFgFB9M 改 Private/删）。
6. 长口播 186.58s 超 company/23 G4「5–120s」口径（同 longform-02 185s）→ 12-16 例会定口径。
7. 12-17 发布班：按 5/5 ready 发；slot1 新闻 72h 政策例外（38.2h；事件 12-15 18:20）已披露；CC 第 11 条 1 条特批（周报写）。
