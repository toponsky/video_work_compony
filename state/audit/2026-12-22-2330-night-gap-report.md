# 23:30 夜班补位 · 现场核验与缺口单 · 2026-12-22

> 角色：开发部 · 夜间生产协调员（23:30 班，lead / `session-3995c6cc-4d1c-424d-b221-807444a73170`）
> 时间：2026-12-22 23:30–23:5x GMT（设备时间）
> 依据：`state/production-started-2026-12-22.flag`（20:04 预备段建）→ **补位口径**；`demands/2026-12-22-tonight.md`（20:00 定档 + CFO 20:05 追认：**今晚 23:30 夜班 = 空/报备**）；`company/23-quality-gate.md`；`state/production.yaml` night；`state/policy.yaml` providers / assets_replacement
> 监管：开发部 `session-9bed8730-c7c9-4a4e-b62e-9bf62c9476ef`（23:35 开工确认：**补位口径认；今晚不临时派单**；缺口已派）。
> 范围：只核验/报缺口/落盘；**不渲染、不发布、不改片、不改队列、不代签、不 kill、不抢卡**。

## 0. 结论（一句）

**今晚 23:30 班 = 空/报备**（生产单必做 0 条；不硬凑、不重开）；本班 **0 片 / 0 图 / 0 GPU / 0 砍**。今晚唯一在册产出 handwarmer（20:00 预备段提前批）已由审查部 20:59:52 签 `343698a822c5`（15.083s，fails=[]）→ **12-27 s2 ready**；**12-23 = 4/4 ready + empty[5]**（gate 4 OK/0 FAIL；precheck 4 可发/0 坏）已独立复核。**缺口 7 项 + 2 minor + 1 环境** 已报开发部，主管 23:35 已派单；**截至 23:40 值班已落 4 项**（gpu-plan-12-23 / growup+相亲 两条 render-order / 猫 spec / 08:15 旧 slug 修正）；growup「20 vs 26 镜」已由 23:37 spec 澄清（**s21–26 `render=false/card_only`，只渲 s1–20 = 20 镜**，总账 6 镜号只作叠卡时间轴位）；**仍开** = 相亲 A 大修 spec v? + 执行两单 ack + sph + G5 可用 2 + DSH RSS；**本班无 >45min 卡点**。

## 1. 今晚现场（独立复核）

| 项 | 实核（时间 = GMT） |
|---|---|
| flag | `state/production-started-2026-12-22.flag` 在（20:04 预备段建）→ 本班不重新开工，只补位 |
| 生产单 | `demands/2026-12-22-tonight.md`：12-22 夜 23:30 = 空/报备（相亲 A 17:00 已提前渲；无在册可上卡任务；不硬凑）；12-23 白天 = growup 修（D+B）+ 相亲 A 大修 + 新闻首期 08:30 |
| **handwarmer**（12-27 s2） | final `343698a822c5` / **15.083s** / 362 帧 / 9,136,167B / 20:57:30；`qc.json` **fails=[]**、`human_checked` 审查部 `2026-12-22T20:59:52`（六项齐；qc_sha12 `3e709426c745`；sha 对账一致）；`06-qc.md` 在（12-27 s2，条件注记）；`gate_align` 1 OK；**queue 12-27 s2 = ready**（21:01 回填） |
| 12-27 queue | s2 handwarmer ready + s4 猫 remake pending + empty[1,3,5]；gate 1 OK/1 FAIL（s4 pending 预期）；precheck 1 可发 / 0 坏 / 1 待渲 |
| 12-23 queue | s1 新闻首期 `20261223-news-inbound-tourism` `73bae4cecb96` 55.29s（审查部 17:12:59 重签；`sources.md` 在）/ s2 加湿器 `78003edb8e7b` 15.54s / s3 c30 `f0672db48d50` 14.92s / s4 lovevs `2c0131d33978` 36.96s + **empty[5]**；**gate 4 OK/0 FAIL**；**precheck 4 可发/0 坏** |
| 12-24..28 骨架 | 12-24：c31 相册 ready + s4 growup pending + empty[1,2,5]；12-25：围巾/v12 ready + s4 相亲 pending（gate：QC_FAIL E4 44.667 + 未签）+ empty[1,3]；12-26：washveg/gudou ready + empty[1,3,5]；12-28：s4 growup 顺延 pending + empty[1,2,3,5]；均与 demand 一致 |
| GPU | `/queue` `run 0 / pend 0`；无 `state/gpu.lock`；无 tela/comfy/ffmpeg 渲染进程；`comfy-liveness` fail=0（23:23:04）；heartbeat 22:37/22:52/23:07/23:22 均「GPU idle（无渲染进程）」 |
| sph | 23:33:55 `preflight_sph` rc=2 `LOGIN_REQUIRED`；看守 **77677**（deadline 12-23 09:00；publish-start 08:00）在跑；**23:33:22 REOPEN 出新码 sha `b7392942d2e4364d`（`content/sph-qr.png` 71,216B）→ 23:33:28 AUTO_SEND ok=True 投鸣总**（IM 最新码 = 23:33:28） |
| 池 / 备选 | `state/buffer.json` 23:22:52 = **12 正选 + 1 备**（approved_total 91）；目标 12 → 达标未变；**G5 可用 2**（c25-orange `ea066afba18f` / c26-parcel 2 镜 `d8ab27cdce88`）< 3 WARN；B3 c28-sweater `e2baf51cfcba` 兜底 |
| DeepSeek | 21:00 budget_guard：今日 **¥16.10 / ¥30**（正常）；本班 0 pro、未新增文本生产 |
| 环境 | DSH web RSS ≈ 3.1GB / `--max-old-space-size=4096`（22:55 urgent「OOM 前兆」告警）；本班不重启，值班/IT 关注（影响 00:35/06:10 快照与 08:00 任务） |
| 12-22 发布线（非本班） | `queue_audit 2026-12-22` = 4 条 `published_partial`（s2 语音/s3 条1/s4 适老化/s5 v16；均 dy+xhs 已发、**缺视频号 300342**）；s1 空报备；恢复后只补 sph 4 条（flock+ledger 查重） |

## 2. 补位① 未认领任务核对（`demands/2026-12-22-tonight.md` + `state/render-orders/`）

- **今晚必做 0 条**：生产单明写 12-22 夜 23:30 = 空/报备（CFO 20:00 追认：不硬凑、不写豁免、空转如实记账）；12-23 白天两项为明日任务，不在本班执行范围。
- **render-orders 最近单**：
  - `2026-12-22-预备段-20261227-insight-handwarmer-3镜.md` + `2026-12-22-生活真相组-20261227-insight-handwarmer.md`：**已闭环**（20:59:52 签 → 12-27 s2 ready），无未认领。
  - `2026-12-22-growup-ledger-cards.md`：12-22 第 4 轮已按此执行，未过 → 改 D+B；无未认领。
  - `2026-12-24-搞笑组-20261224-remake-growup.md`（26 镜 79.5s，12-21 20:16）：**已被 D+B 取代**；spec `content/2026-12-24/20261224-remake-growup.json` 13:57 改（check_spec **PASS** 26 镜 86 warn；s1–20 ≤5 字、s21–26 ④ `silent/card`、duration_target 仍 81.208 旧值而 shots 合计 79.5）→ **待 12-23 08:00 前落新渲染单**。
- **结论**：今晚无未认领交接单；**初核时明日两条（growup D+B 08:00–10:00、相亲 A 大修 10:00–14:00）无 render-order / 无定时触发 / 执行未在案 ack**（已报）。**23:34 值班已落两条 render-order**（`2026-12-23-值班-growup-DB-20镜.md`、`…xiangqin-A-大修.md`，均注「07:00 前 待补正式细节 / 执行 ack」）；**执行会话仍未在案 ack**（exec inbox 止 10:43）。

## 3. 补位② GPU 空闲核查（>30min 阈值）

- **空闲起点**：相亲 A 起渲 16:56–17:43；之后只有装/QC（CPU）；18:00 起 GPU 空。`gpu-plan-2026-12-22` 18 时后 expected=0 → heartbeat 判**计划性空窗**（非事故）；23:22:52 仍「GPU idle（无渲染进程）」。
- **23:32 实核**：`/queue` 0/0、无 `gpu.lock`、无渲染进程 → **空闲 ≈5h40m**（> 30min）。
- **是否催执行**：**不催**。生产单必做 0 条（今晚=空/报备）+ 主管 23:35 裁「今晚不临时派单」；下一卡 = **12-23 08:00 growup D+B**（待 07:00 前落 render-order）。
- **机会项（已报，未擅自动）**：猫 remake **refs 9 张 + 脚本已齐**（G0 10:45:59），**spec 未落**（搞笑组 ETA 12-22 16:00）→ 主管裁：**今晚不派**；搞笑组 **12-23 12:00 前落 spec** → 12-26 白天产 → 12-27 s4。

## 4. 补位③ 缺口清单（已报开发部 23:35/23:37；主管已派单；23:38 复核进展）

| # | 缺口 | 证据 | 处置 / owner（23:37 状态） |
|---|---|---|---|
| 1 | **12-23 08:00–10:00 growup D+B、10:00–14:00 相亲 A 大修：无 render-order、无定时触发、执行未在案 ack** | render-orders 最新 = 12-22 handwarmer；active schedule 无 08:00/10:00 生产项；执行 inbox 止 10:52；growup spec 13:57 PASS（26 镜）/ 相亲 spec 18:02（含 no real police insignia、派出所虚构/画外音、s3/s16 禁字）；**口径需明确**：demand 写「20 镜」、D-20261222-04 写「17 镜」、spec 实为 **26 镜**（s1–20 短句 + s21–26 ④ 无口播） | **值班 23:34 已落两单**（`2026-12-23-值班-growup-DB-20镜.md` / `…xiangqin-A-大修.md`）；**20 vs 26 已闭**：23:37 growup spec 补 `render=false/card_only`（s1–20 渲 20 镜；s21–26 总账 6 镜号只作叠卡时间轴位，不渲）+ 搞笑组 inbox 口径确认；**仍开**：相亲 A 大修 spec v? + 执行两单 ack（exec inbox 止 10:43） |
| 2 | 12-23 16:00–18:00 growup 送审 / 20:00–22:00 相亲 A 送审：无定时触发 | active schedule 无对应任务 | 两单 render-order 已含送审时点（16:00–18:00 / 20:00–22:00）；仍无独立定时触发 → 值班/审查部 随 ① 手动盯（07:00 正式单补） |
| 3 | **猫 remake `20261227-remake-cat` spec 未落**（原 ETA 12-22 16:00；`content/2026-12-27/` 现只有 handwarmer；refs 9 张 + G0 10:45:59 齐） | `ls content/2026-12-27`；搞笑组 inbox 止 14:16 | **已闭：23:34:53 搞笑组落 `content/2026-12-27/20261227-remake-cat.json`（5 镜 72.0s；check_spec **PASS** 8 warn；s4/s5 台词已缩）→ 12-26 白天产 → 12-27 s4；今晚不派（主管裁）** |
| 4 | **sph 300342 仍 `LOGIN_REQUIRED`** | 23:33:55 preflight rc=2；看守 77677；23:33:28 新码已投鸣总 | 08:10 复检 → 08:15 预核 → 08:30 首期未恢复 → 降级 dy/xhs + partial + 报备；恢复后只补 sph（12-22 4 条 + 12-23 缺的） |
| 5 | **池 G5 可用 2 < 3**（c25-orange / c26-parcel，两条均留 s4 兜底） | 22:30 审计 `g5_available=2` WARN | 记；补池 owner 产品部+开发部：12-23 送审查部重签池内旧签（目标 ≥3） |
| 6 | **`gpu-plan-2026-12-23` 未落**（`state/` 只有 12-22） | `ls state/gpu-plan-2026-12-2[34].json` | **已闭：值班 23:34 落 `state/gpu-plan-2026-12-23.json`**（[8..9]=90 / [10..13]=90 / [16..17]=50 / [20..21]=50；note 含猫 spec 12-23 12:00 前） |
| 7 | **12-23 08:15 预核任务 prompt 旧 slug** `20261223-news-weekly`（实际 `20261223-news-inbound-tourism`） | `schedule-f07c05a7…` prompt | **已闭：23:34:45 值班已改**（slug 改 `20261223-news-inbound-tourism` 55.29s / `73bae4cecb96`；旧 slug 标已作废） |
| 8 | minor：growup spec `duration_target=81.208` 仍为 12-21 21:09 refit 旧值（shots 合计 79.5；脚本不读该字段，不阻断） | spec 实读 | 建议搞笑组落单前对齐 |
| 9 | minor：12-24/25 queue note 仍写旧起渲时点（22:30 审计 NOTE-3） | 22:30 审计 | 12-23 22:30 建队班核 |
| 10 | 环境：DSH RSS ≈3.1GB（22:55 urgent，OOM 前兆） | `alerts.log` / `ps` | 值班/IT 关注；本班不重启 |

- **>45min 卡点：无**（本班不起渲、无 FAIL 待处置、无阻塞等待）→ 不触发升级。
- 主管 23:35/23:37 回执：①–⑦ 全派单；**猫 remake 今晚不派**；**今晚不临时派单**；缺口 04:00 前报（本单 23:4x 已交，早于硬线）。

## 5. 图片成本（钱包差额为准）

| 项 | 张数 | USD | 说明 |
|---|---|---|---|
| **本班（23:30 后）** | **0** | **$0** | 零出图；23:33 实查 `/v1/billing` = **$58.245958**，与 20:00 快照同值 |
| 今晚（20:00 后） | 0 | $0 | 生产单「今晚 0 张 / $0」→ 一致 |
| **今日 12-22 全天** | **10** | **$0.4445** | 10:32–10:42；钱包 58.690408 → 58.245958（差 $0.44445）；`linseek-daily.csv` 行 0.4445；含猫 refs 8 张（$0.3556）+ 暖手宝 s03 重出 1 张 + 1 张重试；中台 23:55 日终入账 |
| 余额 | — | **$58.245958** | 23:33 实查；> 阈值 $3；发布线 $1.5/天、全公司硬顶 $2.5/天 内 |
| 12-26 猫 remake 预算 | 0（未用） | $0 | ≤10 张 / $0.31–0.44 已批；12-26 白天用 |

- 对照：生产单「今晚 0 张/$0」= 本班 0 ✓；本班未为 any 线出图；未用 pro。

## 6. 池子 / 备选 / 收工理据 / 交接

- **池子**：`state/buffer.json` 23:22:52 = **12 正选 + 1 备 = 13**（approved_total 91），目标 12 → 达标、本班未变；本班无多余产物 → **未追加 `state/buffer-pool.md`**。
- **备选**：B1 `20261216-c25-orange` `ea066afba18f`（12-24 s4 兜底）｜B2 `20261216-c26-parcel` 2 镜 `d8ab27cdce88`（12-24/25 s4 第二兜底；12-27 s4 猫未成兜底）｜B3 `20261214-c28-sweater` `e2baf51cfcba`（12-27 s4 兜底）；G5 可用 2。
- **生产单剩余**：必做 **0 条**；剩余至 06:30 ≈ 6.7h；备选剩余 **3 条**（B1–B3，均不占今晚卡）。
- **停机理据**：条件①「生产单必做完成」+ 无在册可上卡任务 + 主管 23:35 裁「今晚不临时派单」；flag 补位口径；与 12-20/12-21 夜班同类先例；06:30 硬停不适用。
- **纪律**：未发布 / 未改片 / 未改队列 / 未改 demands / 未改 render-orders / 未代签 / 未改 company / 未用 pro / 未抢卡 / 未 kill；只读调 `list_sessions`、`schedule_list`、`gate_align`、`precheck`、`queue_audit`、`preflight_sph`、`check_spec`；**唯一写盘** = 本文件 + `state/night-watch.md`。
- **交接**：
  - 12-23：4/4 + empty[5]（08:30 s1 新闻首期 + s2 加湿器；12:30 s3 c30；18:00 s4 love-vs）；08:10 复检 → 08:15 预核 → 08:30 首期（sph 未恢复 → 降级 dy/xhs + partial + 报备）。
  - **08:00 growup D+B**（值班 23:34 已落 `render-orders/2026-12-23-值班-growup-DB-20镜.md`；**20 镜口径已明确**：23:37 spec 补 `render=false/card_only` → 只渲 s1–20，s21–26 只作叠卡时间轴位；**07:00 前须补**：正式单 + 执行 ack）→ 逐帧核 0.6/1.5/2.4 无画面字 → **16:00–18:00 送审** → 审查部 ≤40min → ready ≤12-23 22:30 → 12-24 s4；未全清 → 12-24 s4 空 + 报备（c25 兜底）+ 顺延 12-28 s4。
  - **10:00 相亲 A 大修**（值班 23:34 已落 `render-orders/2026-12-23-值班-xiangqin-A-大修.md`；**07:00 前须收口**：大修 spec v? 落定 + 执行 ack）→ 27 镜去画面字、s17 E4、1852 帧/77.17s/24 CFR → **20:00–22:00 送审 或 12-24 上午** → 12-24 22:30 ready → 12-25 s4；未清 → 12-25 s4 空 + 报备（c25 兜底）。
  - 猫 remake：**spec 已落**（23:34:53 `content/2026-12-27/20261227-remake-cat.json`；5 镜 72.0s；PASS 8 warn）→ 12-26 白天产（先试渲 1 镜 14s）→ 12-26 18:00 前送审 → 12-27 s4；今晚不派（主管裁）。
  - 12-23 12:00 前：12-24 12:00 猫 脚本预看（产品部→审查部 12:00–12:30）；12-23 22:30 建 12-24；00:35 快照（条1 12h 未核）；06:10 快照（c23+纯日子 未核）。

```
done: 独立核 handwarmer 签/回填/12-27 s2、12-23 4/4（gate 4 OK/precheck 4 可发）、12-24..28 骨架、GPU 空转、sph 看守、池/G5、DeepSeek、图账（本班 0 张/$0；余额 $58.245958）；核 demands+render-orders 未认领；写本 audit + state/night-watch.md；已报开发部 计划（23:35）/缺口（23:37）/收工；23:40 复核：值班 23:34 已落 gpu-plan-12-23、growup+相亲 两条 render-order、猫 spec、08:15 slug 修正；growup 20 镜口径 23:37 已澄清（s21–26 render=false/card_only）
open: 相亲 A 大修 spec v? 待落（现 18:02 版含无警服/画外音/禁字）+ 执行两单 ack（exec inbox 止 10:43）；12-23 16:00/20:00 送审无独立定时触发（随单手动盯）；sph 300342（23:33:28 新码已投，待扫）；池 G5 可用 2<3；DSH RSS 3.1GB；minor：growup spec duration_target=81.208 旧值 / 12-24/25 note 旧时点
next: 值班/早班 07:00 前补正式单 + 执行 ack + 相亲 大修 spec v?；08:10 sph 复检 → 08:15 预核 → 08:30 首期（sph 未恢复 → 降级 dy/xhs+partial+报备）；08:00 growup 起渲（20 镜）、10:00 相亲 A 起渲；12-23 16:00–18:00 growup 送审 / 20:00–22:00 相亲 A 送审；猫 12-26 白天产 → 12-27 s4
```
