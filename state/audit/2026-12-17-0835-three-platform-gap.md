# 2026-12-17 08:35「三平台未齐」告警处置（lead，本会话 session-480d3929）

> 告警邮件：`Subject: 【视频翻拍公司】三平台未齐 2026-12-17`（08:35 左右入站）
> 条目：`20261213-insight-wrapfilm` 缺 视频号、`20261217-news-rppi` 缺 视频号
> 本会话 = 该告警唤起的 IM 会话（标题「三平台未齐监控提醒」）；与并行告警轮 `session-d2215158`（08:46 已 ACK）、`session-f32a4ab7`、`session-1e1de7c5` 同事件。
> 本会话只做**只读独立核验 + 留痕**；未重载登录页、未另出码、未手动发布、未改队列/中台/ledger/看守/定时任务。

## 1. 结论

1. **告警属实，不是误报、不是中台回写空窗**：两条均为 `published_partial`，**只缺视频号**；抖音、小红书已成功（ledger 4 行 success）；视频号因登录态 **300342** 失效从未提交（ledger 无 12-17 `channels` key）。
2. **根因 = 同一场视频号登录失效（300342）**：12-16 19:17 起；12-17 07:00 / 08:00 / 08:15 preflight 连续失败，08:15 硬线判定未恢复 → 08:30 批降级 `dy+xhs`，故 08:30 降级后这封「三平台未齐」是**预期告警**，不是新增故障。
3. **它是 08:30 批的正常告警节奏**：08:35 `verify_platforms` 实测 `PARTIAL 2 条 / 已发布 2 条，三平台未齐 2 条 / GAP 缺 视频号 / EXIT 2`；08:40 定时核对、12:40、18:40 若仍未恢复还会再报。
4. **补发链路已就绪**：扫码看守 **pid 93944** 存活（06:55:45 起；`--deadline 2026-12-17T09:00 --publish-start 2026-12-17T08:30`）；扫码恢复后自动对 slot1+slot2 执行 `publish_all --slot N --platforms sph --day 2026-12-17` → 队列 `published`、ledger `channels`、中台 `platforms=[sph,douyin,xhs]`+`published`；**只补 sph，不重复 dy/xhs**（先查 ledger / 中台防重）。
5. **09:00 看守到期**：若 09:00 仍未扫码，看守退出、无自动补发；其后需新看守/人工补（`python3 scripts/publish_all.py --slot N --platforms sph --day 2026-12-17`，先查 ledger）。12:30 slot3（c23）、18:00 slot4（c24）如届时未恢复将按同法降级为第 3/4 条 partial。**09:00 起至 12:15 的续码兜底**：登录页 space 仍在、owner 锁到期；由协调员/保活心跳/值班续出码并投递（本会话在 08:53 已提示）；扫到即自动补（若看守已退则手动）。
6. **当前活码**（08:52:58 只读复核 LIVE）：`~/.dsh/im/sph-qr-085258.png` = `content/sph-qr.png`（567×567，71,019B，sha256 `6a6eda41b03f35af…`，QR_SRC `connect/qrcode/031ZxlJq1wEmll2i`，08:52:20 出，08:53 飞书直投+IM 已投，约 5 分钟有效至 ~08:57）。**以 031ZxlJq1wEmll2i / 085258 为准，084524 及更早全部作废**（084524 于 08:50–08:51 实查 `mask=block` 已过期）；登录页约每 2–5 分钟轮换，过期回「重发」。

## 2. 逐条事实（08:44–08:47 快照）

| 项 | `20261217-news-rppi`（slot1） | `20261213-insight-wrapfilm`（slot2） |
|---|---|---|
| 队列 `content/queue/2026-12-17.json` | `published_partial`，published_at 08:31:58 | `published_partial`，published_at 08:34:00 |
| 抖音（ledger） | success 08:31:22 | success 08:33:23 |
| 小红书（ledger） | success 08:31:57 | success 08:33:59 |
| 视频号（ledger） | **无 records（无 channels key）** | **无 records（无 channels key）** |
| 中台 `/api/company` | id **97**，`published_partial`，platforms `[douyin,xhs]`，updated 08:31:59Z | id **98**，`published_partial`，platforms `[douyin,xhs]`，updated 08:34:00Z |
| 标题 | 爱尔兰房价一年涨 4.4%：中位价 40.3 万欧元，都柏林 50 万 | 保鲜膜别直接盖热菜 |
| 发布侧证据 | `logs/publish-20261217-0830-slots12.log`：`SPH_SKIPPED AUTH_FAIL 降级发 dy+xhs`、`PARTIAL` | 同左 |

- 08:47:40 `python3 scripts/preflight_sph.py` = `ERROR 自检接口返回 300342`（exit 1）。
- 08:47 `python3 scripts/verify_platforms.py --day 2026-12-17 --no-email` = `PARTIAL 2 条…` / `GAP 20261213-insight-wrapfilm: 缺 视频号` / `GAP 20261217-news-rppi: 缺 视频号` / **EXIT 2**，与邮件正文逐字一致。
- `audit_backend_count --day 2026-12-17 --no-email`（08:35）= **BACKEND_UNAVAILABLE（NO_SESSION）** → 12-17 后台条数暂未核；补发后必须重跑。
- 同批 12-17 队列 slot3 `20261216-c23-sausage-3shot`（12:30）、slot4 `20261216-c24-quilt-3shot`（18:00）ready，slot5 `20261217-longform-03` deferred；12-17 应发 4 条、已发 2 条、缺视频号 2 条。

## 3. 现场与活码时间线

- **看守**：`scripts/sph_login_recover.py` pid **93944** 存活（06:55:45 起；deadline 09:00 / publish-start 08:30）；`state/sph-login-recover.log` 持续记录 `preflight rc=1 ERROR 300342 url=login`。
- **owner 锁**：`state/locks/sph-login-owner.lock` owner=协调员 `session-bc3e0bf7`，expires **2026-12-17T09:00:00+00:00**；登录页 space `sph-login-qr` 保持打开（Profile 2）。
- **08:30 批**：`daily_publish --slots 1,2` 降级执行；dy/xhs 4/4 成功，sph 跳过。协调员后核见 `state/audit/2026-12-17-0830-degrade-postcheck.md`。
- **今晨活码轮换（节选）**：083214（08:32:14）→ 083615（08:35:48 页面自动轮换）→ 084139（08:41:39 重载）→ 084524（08:44:22 重载）→ **031ZxlJq1wEmll2i / 085258（08:52:20 重载，当前 LIVE）**；每张均飞书+IM 投递，均未扫。并行告警轮多次重载是今晨主要噪声；08:51:53 实查 084524 已 `mask=block`，本会话于 08:52:02 重载取新码（与 1e1de7c5 / 7e7ac84e 并发重载得**同一** QR_SRC `031ZxlJq1wEmll2i`，无冲突）。
- **08:47:40 只读复核（084524）**：ego 读 iframe → QR src `connect/qrcode/051HcVuK2dDu1w33`（470×470，无过期遮罩）；sha256 `33bd34f6410dc778…`、纯黑 0.3265、`read_image` 清晰；`content/sph-qr.png` 与 `~/.dsh/im/sph-qr-084524.png` 同 sha。
- **08:52:58 只读复核（085258）**：QR src `connect/qrcode/031ZxlJq1wEmll2i`（470×470）；sha256 `6a6eda41b03f35afe8e4259a351f21229f35a18f99f6e23c76e8eabee51e327e`、71,019B、纯黑 0.3255、`read_image` 清晰；`content/sph-qr.png` 与 `~/.dsh/im/sph-qr-085258.png` 同 sha。

## 4. 12:30 / 18:00 暴露面与时间线

| 时刻 | 事项 | 未恢复时 |
|---|---|---|
| 09:00 | 看守 93944 到点退出、owner lock 到期 | 无自动补发；需新看守/人工；登录页仍在，但没人兜底 |
| 12:00 | slot3 前 preflight 判点（12:15 硬线） | 12:30 c23 降级 dy+xhs → 第 3 条 partial |
| 12:40 | 定时 `verify_platforms` | 报 3 条缺视频号 |
| 17:45 | slot4 前 preflight 判点 | 18:00 c24 降级 dy+xhs → 第 4 条 partial |
| 18:15 | 若新看守到点 | 之后无自动补发；18:40 报 4 条 |
| 20:35 | 12h 数据判点 | 未恢复写「未核」，不写 0 播放 |

## 5. 扫码恢复后的核验清单（发布班/看守，按序）

1. 看守自动：`publish_all --slot 1/2 --platforms sph --day 2026-12-17` + `finalize_pi`；确认 ledger 新增两条 `|channels=success`（含 clipKey）。
2. `GET /api/company`：两行 `status=published`、`platforms=['sph','douyin','xhs']`（**merge 不覆盖**）。
3. `python3 scripts/verify_platforms.py --day 2026-12-17` → **ALL_OK 三平台齐 / EXIT 0**。
4. `python3 scripts/audit_backend_count.py --day 2026-12-17` → 后台 2 / 中台 2 / 重复 0（08:35 为 BACKEND_UNAVAILABLE，必须重跑）；注意 slot1 标题与 short 前 10 字一致性，防同片双条（12-15 教训）。
5. 更新 `state/sph-missing.md`：两行从「待补」移到「已补」，写补发时间/sha/复核；队列 slot1/2 → `published`。
6. 若看守漏补/失败：先查 ledger 与中台防重，再手动 `python3 scripts/publish_all.py --slot N --platforms sph --day 2026-12-17`；**不要与看守并发**（slot flock 会放弃/可能双发）。
7. 09:00 后若由人工补：同样走 1–6，并补 `state/login-health.log` / `state/alerts.log`。

## 6. 本会话边界与留痕

- 只读命令：`verify_platforms --no-email`、`preflight_sph`、读 queue/ledger/Pi/`content/sph-qr.png`、ego iframe 只读检查；**未手动发布**、未改 queue/中台/ledger/脚本/定时任务；未改 owner。
- 出码/投递：08:51:53 实查 084524 过期（`mask=block`）后，08:52:02 `caffeinate -u` + `scripts/sph_qr_extract.py` 重载一次 → 085258（sha `6a6eda41…`）；08:53 `scripts/feishu_qr_send.py` 飞书直投（图 `om_x100b7d0e6196a8a0c43e7a9b8f` / 文 `om_x100b7d0e61bfecacdc015097f4`）+ `dsh_im_return_file` 登记 IM；在 `state/login-health.log`、`state/locks/sph-login-owner.lock` 追加续码留痕（未改 lock 字段与 owner）。
- 关联：`state/sph-missing.md`、`state/audit/2026-12-17-0830-degrade-postcheck.md`、`state/incidents/2026-12-17-sph-outage-13h.md`、`state/locks/sph-login-owner.lock`、`state/login-health.log`、`state/alerts.log`。
- 并行同事件会话：`session-d2215158`（08:46 ACK）、`session-f32a4ab7`、`session-1e1de7c5`、`session-7e7ac84e`（084524 出码者）、`session-395cfdb1`、`session-91f9b688`、`session-1a8f18c9`、协调员 `session-bc3e0bf7`。

## 7. 独立复核（同事件会话 `session-f32a4ab7`，08:47–08:54）

- **独立只读核验**（本会话 + 子代理 `verifier` 08:47:42–08:48:24 各跑一遍）：`verify_platforms --day 2026-12-17 --no-email` → `PARTIAL 2` / `已发布 2 条，三平台未齐 2 条` / `2 GAP 缺 视频号` / **EXIT 2**；ledger 12-17 仅 4 行（rppi dy 08:31:22 / xhs 08:31:57；wrapfilm dy 08:33:23 / xhs 08:33:59），**无 `channels` key**；Pi id 97/98 均 `published_partial` `[douyin,xhs]`；queue slot1/2 partial、slot3 c23 / slot4 c24 ready、slot5 deferred；`preflight_sph` 08:48 / 08:53 仍 `ERROR 300342`；看守 93944 存活；lock owner=协调员 `bc3e0bf7`、expires 09:00；`audit_backend_count` 仍 `BACKEND_UNAVAILABLE`（NO_SESSION，08:34:43）。**结论与主报告一致：告警属实，根因=视频号登录 300342（keepalive 12-16 19:40:25 首次检出；既有口径记 19:17 起）；08:30 降级为既定分支，非漏发、非误报、非中台回写空窗。**
- **补充证据（08:30 发布日志）**：`logs/publish-20261217-0830-slots12.log` 的 sph 失败链是 `PUBLISH_API → API_FAIL → 回退浏览器 → SESSION_FAIL ego's nodejs process exited with code 1 → PREFLIGHT_FAIL ERROR 无法判断登录态 → NO_LOGIN`——当时是 **300342 + ego nodejs 抖动叠加**，不是 300342 单信号直出。**补 sph 前先复检 `preflight_sph` 与 ego 健康**（或扫后走 `publish_sph_api` 直发），不要只看一个信号；08:31:26 的 nodejs exit 1 也是同批次偶发。
- **活码**：084524（`051HcVuK2dDu1w33` / sha `33bd34f6…`）在 08:45:45 / 08:47:30 / 08:48:05 / 08:49:38 四次 `--no-reload` 实查均 LIVE；**08:52:02 实查页面已自动轮换 → 新活码 `031ZxlJq1wEmll2i` / `content/sph-qr.png` sha256 `6a6eda41b03f35afe8e4259a351f21229f35a18f99f6e23c76e8eabee51e327e` / 71,019B / 08:52:23**；同码副本 `~/.dsh/im/sph-qr-085217.png`（7e7ac84e 08:53 飞书+IM 投）、`085223.png`（1e1de7c5）、`085258.png`（本会话 IM 投）。**以 085258 / QR_SRC `031ZxlJq1wEmll2i` / sha `6a6eda41…` 为准，084524 及更早全部作废**（约 5 分钟有效至 ~08:57:20；过期回「重发」由值守/告警轮现出）。本会话未重载、未另出码。
- **重复告警（新发现，建议例会）**：同一状态今晨共发 **4 封**《三平台未齐 2026-12-17》邮件（08:34:38 / 08:35:33 / 08:36:10 / 08:42:17）→ 唤起 4 个并行 IM 会话（480d3929 / d2215158 / f32a4ab7 / 1e1de7c5）+ 多轮续码互废（083214→083615→084139→084524→085258，仅 08:44–08:53 就换 3 张）。`verify_platforms.py` 目前**无告警冷却/状态去重**（每次 GAP 都发信）；建议加「同日同缺口集合 N 分钟内只发 1 封」的状态去重，并约定**单一 owner 出码**、其余告警轮只读复核。
- **本会话边界**：未发布、未写 lock/queue/ledger/中台/脚本/定时任务；仅只读核验 + 本审计追加 + `state/alerts.log` / `state/login-health.log` 留痕 + IM 交付 085258。09:00 看守退出后的补发 owner 仍按既定口径=发布班/值守（先查 ledger，只补 sph，不重发 dy/xhs）；12:30 c23 / 18:00 c24 未恢复同法降级 partial；21:30 汇报写「缺视频号 2 条」不写「三平台齐」。
