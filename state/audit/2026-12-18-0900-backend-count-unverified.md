# 2026-12-18 08:35「平台后台条数未核（取不到后台）」告警处置（lead，session-98dd2604）

> 告警：`2026-12-18T08:35:48+00:00 normal 平台后台条数未核（取不到后台）`
> 正文：`后台拉取失败 rc=1：NO_SESSION: 落在登录页，需要扫码重新登录 https://channels.weixin.qq.com/login.html`
> 本会话 = 该告警唤起的 IM 会话「后台拉取失败需重新登录」（`session-98dd2604-ef9c-4af9-9679-7f467632d52a`）。同事件并行会话：协调员 `bc3e0bf7`（lock owner，expires 12:15）、`bc9c0c37`（08:00 自检轮，08:35 起单点续码至 09:00 停）、`9d95e6d2`（飞书直聊/鸣总侧双路验收 + 09:05:23 兜底最后一张）、`d9f5cae4`（slot1 告警轮）、`ac32c7ab`（slot2 告警轮）、发布班 `8ae86b4b`（08:30 批降级执行）。
> 本会话只做：只读核验 + 无人接时兜底抽码/投递（`--no-reload`，不重载、不废码）+ 留痕；**未发布、未改队列/中台/ledger/看守/定时任务，未改锁 owner/expires**。

## 1. 结论

1. **告警属实，但不是独立故障**：`state/audits/2026-12-18-backend-count.json` = `status: unavailable`（08:35:48 首次；**08:58:43 复跑仍 unavailable**；error=NO_SESSION 登录页）→ **12-18 后台条数未核**。根因 = 同一场视频号登录失效（`300333 / LOGIN_REQUIRED`；12-17 21:40 双检检出、12-18 07:10 复核确认、07:11:56 值班首码起；**是真失效，非 ego 误判**）。
2. **为什么取不到后台**：`audit_backend_count.py` 先调 `sph_stats_api.py`（视频号后台会话，Profile 2）；落在登录页 → rc=1 `NO_SESSION` → 写 unavailable 并发本告警。它和 08:30 批「缺视频号」是同一根因的两个表现（后台读不到 + 发布写不进）。
3. **12-18 现状**：08:30 批 slot1 `20261217-news-seniorcycle`（dy 08:31:20 / xhs 08:31:59）、slot2 `20261217-insight-cc-hotpot`（xhs 08:33:31 / dy 08:34:17）均 `published_partial`，**只缺视频号**；Pi 行 101/102 `platforms=[douyin,xhs]`；`verify_platforms` = PARTIAL 2。**后台条数未核前，21:30 汇报不得写「后台条数已核/一致」**，应写「后台未核（视频号登录失效）」。
4. **当前活码 = `021SPpFo4kX8ll2L`**（09:05:23 出，~09:10 到期；`content/sph-qr.png` 72,091B / sha256 `a9f128f5f82b62527429c4f8391ca501878dc51dde16ee0a4fae46b959e279aa`；`~/.dsh/im/sph-qr-090523.png`；`9d95e6d2` 按 CFO 裁定出的「09:00 后最后一张」，09:05 飞书直投已发；本会话 09:06:49 只读复核同码 mask=none **LIVE**）。**以 021SPpFo / 090523 为准**；08:37 021CNWG、08:44 011Myoyn、08:49 031aN3jn、08:54 001YOBQ、08:58 031Cj1xn 及更早全部作废。09:05 后不再自动续码；09:20 看守接扫成补发。
5. **扫后闭环（本告警解除条件）**：看守 25853 / 发布班补 slot1+slot2 的 sph（先查 ledger；`publish_all --slot N --platforms sph --day 2026-12-18`）→ `verify_platforms --day 2026-12-18 --no-email`（期望 2 已发 / 未齐 0）→ **`audit_backend_count.py --day 2026-12-18` 重跑**（期望 后台 2 = 中台 2 / 配对 2 / 重复 0 → equal=true，覆盖 unavailable 记录）→ `collect_video_stats.sh channels` 补采 → 中台 platforms 补 `sph` → 回填 `state/sph-missing.md`。

## 2. 现场（08:35–09:00 快照）

| 项 | 事实 |
|---|---|
| 告警/审计 | `state/audits/2026-12-18-backend-count.json`：day 2026-12-18 / unavailable / equal=null / checked_at 08:35:48 / error NO_SESSION 登录页 |
| 登录 | `preflight_sph.py` 08:35:20、08:35:28、08:38:39、08:41:50、08:45:00、08:48:11、08:51:23、08:54:35、08:57:46 均 `LOGIN_REQUIRED`（rc=2）；API 路径 07:11 已确认 `AUTH_FAIL 300333` |
| 扫码尝试 | 08:35:13 看守见页面跳离登录页到 `platform/statistic/post`（疑鸣总扫 08:30:35 的 `0016npS`）→ 08:35:20/08:35:28 preflight 仍 LOGIN_REQUIRED → **登录态未落住**，08:36 页面退回 `login.html`；**08:07 也出现同型「已登录但未生效」**（扫 08:05 码） |
| 看守 | pid **25853**（07:12:19 起；`--deadline 2026-12-18T09:00 --publish-start 2026-12-18T08:30`）→ **09:00:09 到点退出**（`WATCH_RESULT=still_auth_fail`；`LOCK expired`）；登录页保持打开；09:00 后由 `9d95e6d2` 兜底最后一张（~09:04），看守/补发由值班/发布班接手（协调员称续至 12:15） |
| 锁 | `state/locks/sph-login-owner.lock`：owner=协调员 `bc3e0bf7`、**expires 12:15**（09:00 前续；9d95e6d2 09:09 ACK 确认「lock 更正 owner=协调员/expires=12:15」）；本会话未改 owner/expires |
| 08:30 批 | slot1 SC：dy 08:31:20 / xhs 08:31:59；slot2 CC：xhs 08:33:31 / dy 首试 ego 失败→08:34:17 重试成功；两条 `published_partial`、只缺 sph；`state/incidents/2026-12-18-0830-degrade-300333.md`、`state/audit/2026-12-18-0830-degrade-postcheck.md` |
| 12:30 / 18:00 | slot3 `20261216-c27-dogtable-3shot`（B3 3镜 703a37cb）、slot4 `20261216-c25-orange-3shot`、slot5 `20261218-dance-rabbit-mei-v15` 均 ready；未恢复则同法降级 partial |

## 3. 08:35–09:00 码轮换与投递（本会话 + 其他会话）

| 时间 | QR_SRC | sha256 | 投递/说明 |
|---|---|---|---|
| 08:30:35 | `0016npSm0V1dml2j` | `afac4901…` | bc9c0c37 出；鸣总 08:35 扫后**未落住**→作废 |
| 08:37:26 | `021CNWGP1Q8UGa1n` | `7d5b6fde…` | bc9c0c37 出；08:38 飞书+IM（083726）；~08:42 过期 |
| ~08:44 | `011Myoyn4Jaqol2B` | `86e42428…` | 页面自动轮换；**本会话 08:44 `--no-reload` 抽出**（71,948B）→ 08:44 飞书直投（图 `om_x100b7d7b69f4e8b0dd07716bff` / 文 `om_x100b7d7b699d0cb0dd4b09d823`）+ IM `~/.dsh/im/sph-qr-084426.png`；~08:48 过期 |
| 08:49:02 | `031aN3jn13RUGa1y` | `9b391e05…` | bc9c0c37 08:48:41 重载出、08:50 飞书；本会话 08:50:45 抽同码；**首次飞书发送 08:51 遇 SSL handshake timeout → 08:53:59 重试成功（已临期）**；IM `085045`；~08:54 过期 |
| 08:54:00 | `001YOBQc3F16Ga1M` | `11b2b550…` | 页面自动轮换；content 仍旧图 → **本会话 08:54:56 `--no-reload` 抽出**（72,935B）→ 08:56:15 飞书（图 `om_x100b7d7b1c2f0888c2c2fd926e` / 文 `om_x100b7d7b1c3588b8c42a4ba7a2`）+ IM `085456`；~08:59 过期 |
| **08:58:49** | **`031Cj1xn4HEGll2U`** | **`5430e3d6…`** | **bc9c0c37 09:00 前最后一张**（重载）；08:59 飞书（图 `om_x100b7d7b114504ecdee7618b33` / 文 `om_x100b7d7b11503c80c3c97dcdc6`）+ IM `085849`；**当前活码，~09:04 到期**；本会话 09:00 只读复核 LIVE |
| 09:00:09 | — | — | 看守 25853 到点退出（`WATCH_RESULT=still_auth_fail`；`LOCK expired`）；页面保持打开；新看守 52375（09:03 起，deadline 12:15）、53697（09:05 起，deadline 09:20） |
| **09:05:23** | **`021SPpFo4kX8ll2L`** | **`a9f128f5…`** | **`9d95e6d2` 最后一张**（CFO 裁定 09:00 后兜底；重载 09:05:11）；09:05 飞书直投；副本 `~/.dsh/im/sph-qr-090523.png`；**当前活码，~09:10 到期**；本会话 09:06:49 只读复核 LIVE；**此后不再自动续码**，09:20 看守接扫成补发 |

- 本会话对以上轮换**只做 `--no-reload` 只读抽码与投递**，未重载登录页、未废任何人的码；与 `bc9c0c37`（08:00 自检轮，单点续码）、`9d95e6d2`（09:04 兜底）已 session_send 对齐。
- 风险点：登录页二维码约每 5 分钟自动轮换；本会话一次飞书发送遇 SSL handshake timeout（08:51），延迟约 2 分钟后才投出，出现「投出即临期」。建议开发部/IT 给 `feishu_qr_send.py` 加短超时重试，或避免在码窗后半段才发送（交开发部评估，不阻塞）。

## 4. 未做 / 交回 / open

- **未做**：未重载登录页、未另出码（仅 `--no-reload` 抽现有活码）、未发布、未改队列/中台/ledger/看守/定时任务/锁 owner。
- **交回**：扫码窗口/兜底码 = `bc9c0c37`（至 09:00 已停）→ 09:00 起 QR 单点=协调员 `bc3e0bf7`；`9d95e6d2` 09:05:23 按 CFO 裁定出最后一张 `021SPpFo / 090523`，此后不再自动续码；下一次码窗 **12:00–12:15**（12:15 未恢复 → 12:30 [B3] 降级 partial）；鸣总 IM 侧「扫了/跳回/收到」由 `9d95e6d2` 做双路验收（只认 `preflight rc=0` **且** `sph_api_precheck.py` API_OK）并报 CFO/值班/发布班；补发唯一 owner = 发布班/看守（先查 ledger，只补 sph）；**09:20 看守接扫成补发**。
- **open**：等鸣总扫 `021SPpFo4kX8ll2L`（~09:10 到期；09:10:20 仍未扫、看守仍 LOGIN_REQUIRED；过期回「重发」→ 协调员/值班现出一张；下一码窗 12:00–12:15）；**12-18 后台条数未核**，需恢复后重跑 `audit_backend_count --day 2026-12-18` 并用真实结果覆盖 `state/audits/2026-12-18-backend-count.json`。
- **next**：恢复轮会话（或发布班）按 §1.5 顺序跑：补 sph → verify → **audit_backend_count --day 2026-12-18** → collect → sph-missing/中台 platforms；若 09:10 后仍无码/未扫 → 12:30 B3 / 18:00 c25+v15 同法降级 partial；21:30 汇报写「缺视频号 / 后台未核」。
