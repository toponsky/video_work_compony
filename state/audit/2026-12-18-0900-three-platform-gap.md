# 2026-12-18 08:40「三平台未齐」告警处置（lead，本会话 session-c8eef9c8）

> 告警邮件：`Subject: 【视频翻拍公司】三平台未齐 2026-12-18`（08:40 定时三平台核对触发；本会话 = 该告警唤起的 IM 会话「三平台未齐条目提醒」）。
> 邮件正文：`2026-12-18 有三平台未齐的条目：- 20261217-insight-cc-hotpot: 缺 视频号；- 20261217-news-seniorcycle: 缺 视频号`。
> 并行同事件会话：slot1 `d9f5cae4`、slot2 `ac32c7ab`、08:00 自检/续码 `bc9c0c37`、IM/飞书 `9d95e6d2`、协调员 `bc3e0bf7`（lock owner，09:00 续至 12:15）、发布班 `8ae86b4b`、`f23e1710`、`87f7406b`、`98dd2604` 等。
> **本会话边界**：只读独立核验 + 审计 + 留痕 + 投递当前活码；**未重载登录页、未另出码（08:58 自动轮换码用 `--no-reload` 只读抽取，与单点 `bc9c0c37` 同码）、未发布、未改队列/中台/ledger/脚本/定时任务**。

## 1. 结论（截至 09:02 UTC）

1. **告警属实，不是误报、不是中台回写空窗**：两条均 `published_partial`，**只缺视频号**；抖音、小红书均已成功（ledger 4 行 success，**无 channels 行 → 视频号从未提交，属首发未发，不是重复**）。
2. **根因 = 视频号登录态真失效 `300333 / LOGIN_REQUIRED`（07:11:56 起；非 ego 误判）**。08:30 批按既定 `degrade_on_sph_fail` 降级 `dy+xhs`，故 08:30 后的「缺视频号 / 三平台未齐」是**预期告警**，不是新增漏发。
3. **08:35 扫码未落住**：鸣总 08:35 扫 08:30:35 出的 `0016npSm0V1dml2j`（接近 5 分钟有效期尾端）→ 看守 08:35:13 见页面跳 `platform/statistic/post`，但 preflight 08:35:20 / 08:35:28 仍 `rc=2 LOGIN_REQUIRED`，页面随后退回 `login.html`；08:37:08 页面又被并发会话重载。**判断：扫到有效期尾端/确认期间码过期 + 并发重载**（非账号问题；12-17 同时段同账号扫码成功）。此后 08:38:39 / 08:41:50 / 08:45:00 / 08:48:11 / 08:51:23 / 08:54:35 / 08:57:46 / 08:59:20 复检均 `rc=2`。
4. **09:00 看守到期**：pid **25853** 于 **09:00:09** 退出（`WATCH_RESULT=still_auth_fail`、`LOCK expired`），未补发；已排 **09:03 起新看守（`--deadline 2026-12-18T12:15 --publish-start 08:30`）**，lock 已续至 **12:15**；`9d95e6d2` 兜底 ~09:04 最后一张码；QR 单点 `bc9c0c37` 已于 08:59 投完最后一张并停码。
5. **当前活码**（09:01:33 只读复核 `mask=none` LIVE）：`031Cj1xn4HEGll2U` / `content/sph-qr.png` 08:59:33 / 71,993B / sha256 `5430e3d6a5aaef91…` = `~/.dsh/im/sph-qr-085849.png`（08:58:49 出，约 09:04 到期；08:59 已飞书直投鸣总 图 `om_x100b7d7b114504ecdee7618b33` / 文 `om_x100b7d7b11503c80c3c97dcdc6`）。**以 `031Cj1x` / `085849` 为准**；`08:49:02 031aN3j`、`08:54:31 001YOBQ` 均已过期作废。
6. **12:30 / 18:00 暴露面**：12:30 slot3 `20261216-c27-dogtable-3shot`（`703a37cb`）、18:00 slot4 `20261216-c25-orange-3shot`（`8a635a28`）+ slot5 `20261218-dance-rabbit-mei-v15`（`78ec6d1e8b`）均 ready；**12:00–12:15 再出码，12:15 未恢复 → 12:30 B3 按同法降级 `dy+xhs+partial`**；18:00 同法。

## 2. 逐条事实（09:00 快照）

| 项 | `20261217-news-seniorcycle`（slot1） | `20261217-insight-cc-hotpot`（slot2） |
|---|---|---|
| 队列 `content/queue/2026-12-18.json` | `published_partial`，published_at 08:31:59 | `published_partial`，published_at 08:33:32 |
| 抖音（ledger） | success **08:31:20** | success **08:34:17**（首试 08:33:05 ego `Task space does not exist` 失败 → 重试一次成功） |
| 小红书（ledger） | success **08:31:59** | success **08:33:31** |
| 视频号（ledger） | **无 channels 行**（未提交） | **无 channels 行**（未提交） |
| 中台 `/api/company` | id **101**，`published_partial`，platforms `['douyin','xhs']`，published_at 08:31:59.534 | id **102**，`published_partial`，platforms `['xhs','douyin']`，published_at 08:33:32.017 |
| 标题 | 爱尔兰高考改革放慢：数学、爱尔兰语、家政新考纲给更多时间，高阶数学加分要复审 | 热菜别等凉 |
| 成片 | `content/output/20261217-news-seniorcycle/final.mp4`（48.21s） | `content/output/20261217-insight-cc-hotpot/final.mp4`（15.54s） |

- 09:00 `python3 scripts/verify_platforms.py --day 2026-12-18 --no-email` → `PARTIAL 2 条` / `已发布 2 条，三平台未齐 2 条` / `GAP … 缺 视频号` ×2 / **EXIT 2**（与邮件正文逐字一致）。
- 09:00 `python3 scripts/audit_backend_count.py --day 2026-12-18 --no-email` → **BACKEND_UNAVAILABLE（NO_SESSION：落在登录页）** → 12-18 后台条数未核，恢复/补发后必须重跑。
- 证据：`logs/publish-20261218-0830-slots12.log`（slot1/slot2 `PUBLISH_API sph` → `AUTH_FAIL 300333` → 回退浏览器 `LOGIN_REQUIRED` → `NO_LOGIN` → `SPH_SKIPPED` → `PARTIAL`）；`state/publish-channels.log`（12-18 5 行：dy/xhs success + CC dy 首试 failed EXCEPTION + 重试 success）；`state/incidents/2026-12-18-0830-degrade-300333.md`。
- 告警文案偏差：自动「缺视频号」邮件/队列 note 硬写 `300342`，实际 **300333**（已报开发部；队列 note 已人工更正；08:50:32 已发更正告警说明 CC 抖音已重试成功、当前只缺视频号、无重复）。

## 3. 现场 / 码轮换（07:11–09:02）

| 时刻 | 事项 |
|---|---|
| 07:11:56 | 值班确认 sph 真失效（300333）；首码投递；看守 **25853** 起（deadline 09:00 / publish-start 08:30） |
| 07:11–08:49 | 出码多张：07:11 / 07:19 / 07:31 / 08:05:59 / 08:08:44 / 08:11:43 / 08:17:46 / 08:18:17 / 08:23:59 / 08:30:35 / 08:37:26 / 08:44:16 / 08:49:02，均未落住 |
| 08:30:42 / 08:32:42 | 2 封「视频号登录失效，发布无法进行」 |
| 08:31:20–08:34:17 | dy+xhs 发布：SC dy 08:31:20 / xhs 08:31:59；CC xhs 08:33:31 / dy 08:34:17（重试成功） |
| 08:31:59 / 08:33:32 | 2 封「缺视频号」告警（降级完成） |
| 08:33:05 | 1 封「dy 发布失败」告警（08:50:32 已发更正：CC 抖音重试成功） |
| 08:35:13 | 鸣总扫 08:30:35 码 → 页面跳 `platform/statistic/post`，preflight 08:35:20/28 仍 LOGIN_REQUIRED → 未落住，页面退回 login |
| 08:40 | 定时三平台核对 → 本封「三平台未齐」邮件（本会话触发） |
| 08:44:16 → 08:48:10 | 码 `011Myoyn`（084426）LIVE → 过期 |
| 08:49:02 → 08:54:31 | 码 `031aN3j`（084902）LIVE → 过期 |
| 08:54:31 → 08:58:28 | 码 `001YOBQ`（085456）LIVE → 过期（自动轮换） |
| 08:58:49 → ~09:04 | **当前码 `031Cj1x`（085849）LIVE**；08:59 飞书已投；09:01:33 复核 mask=none |
| 09:00:09 | 看守 25853 到点退出（still_auth_fail）；09:00:09 发「视频号仍未扫码登录」告警（文案仍硬写 300342） |
| 09:00 后 | lock 续至 12:15；**09:03 起新看守（deadline 12:15）**；`9d95e6d2` 兜底 ~09:04 出最后一张；`bc9c0c37` 单点续码停 |

## 4. 扫码恢复后的核验清单（发布班/看守，按序）

1. 看守自动：`publish_all --slot 1 --platforms sph --day 2026-12-18`、`--slot 2`（先查 ledger：`<slug>|2026-12-18|channels` 不存在才发；**只补 sph，不重发 dy/xhs**；勿与看守并发，slot flock 会放弃）→ `finalize_pi` 置 `published`、`['sph','douyin','xhs']`。若看守已退/漏补：手动同命令。
2. 队列：slot1/slot2 `published_partial` → `published`；note 追加 sph 补发时间 + 三平台时间线。
3. 中台：id101/id102 → `status=published`、platforms 三平台齐；**`published_at` 恢复首发时刻**（SC `08:31:59`、CC `08:33:32`；`publish_sph_api`/finalize 会改成补发时刻 → 不改会让 20:31 / 20:33 的 12h 判点漏选）；note 更正 300342→300333 + 时间线。
4. `verify_platforms --day 2026-12-18 --no-email` → 期望 **ALL_OK**；`audit_backend_count --day 2026-12-18 --no-email` 重跑（08:30/09:00 均 BACKEND_UNAVAILABLE）；collect 补采视频号（12-17 四片 12h 重判 + 12-18 12h 首采）。
5. `state/sph-missing.md`：slot1/slot2 两行移「已补」，写补发时间/sha/复核；合计 2→0。
6. 12h 判点：SC **20:31** / CC **20:33**（dy/xhs 起算；sph 补后另记）；12:30 B3 → 00:30（12-19）；18:00 c25/v15 → 06:00（12-19）。
7. 21:30 汇报：按实际写（补齐则三平台齐；未补齐写「缺视频号 2 条」，不写三平台齐）。

## 5. 观察 / 建议（不属本会话改动范围）

- **同一缺口今天重复告警**：08:30–08:50 同事件唤起多个并行会话（slot1/slot2/三平台未齐/自检/重发/飞书/后台/抖音…），码轮换 07:11→08:58 共 13+ 张；12-17 已建议 `verify_platforms`/缺视频号告警加**同日同缺口集合冷却/去重**，今天仍复现（另 09:00 看守到点告警仍硬写 300342）。
- **扫码窗口与码有效期竞速**：现场码有效期约 4–5 分钟，且页面会自动轮换。建议投递文案固定带「本码 HH:MM 出，约 HH:MM 到期，**请 2 分钟内扫、扫完立即在手机点确认**」；出码即投、避免过期旧码混淆。
- **08:35 未落住排查建议**：扫最新鲜的码 → 手机确认后如页面跳 `platform` 但随即回 `login`，回一句「跳回」；值班核查是否有并发 reload / 多设备登录踢出；必要时重启 ego Profile 2 重登（避免多会话同时重载）。

## 6. 本会话动作 / 证据

- **只读**：`verify_platforms --day 2026-12-18 --no-email`、`audit_backend_count --day 2026-12-18 --no-email`、`preflight_sph.py`、读 queue/ledger/Pi/`content/sph-qr.png`、ego iframe 只读（`/tmp/qr_mask_check.js`）、`sph-watch-2026-12-18.out` / `sph-login-recover.log` / `login-health.log`。
- **出码**：仅 **08:58:33 实查页面已自动轮换**（`001YOBQ` 过期）后，08:59:26 用 `sph_qr_extract.py --no-reload` 只读抽取当前活码 `031Cj1x`（与 `bc9c0c37` 08:58:49 出的 `085849` 同 sha `5430e3d6…`），**未 reload、未另出新码、未改单点**。
- **写**：本审计；`state/login-health.log`、`state/alerts.log`、`state/sph-missing.md` 状态追加；IM 投递 `~/.dsh/im/sph-qr-085849.png`。
- **未做**：未手动 `publish_all`（300333 真失效，按分工扫后由看守/发布班补）；未改队列/中台/ledger/脚本/定时任务/看守；未重发 dy/xhs。
- **证据**：`state/audit/2026-12-18-0852-slot2-hotpot-sph-pending.md`、`state/audit/2026-12-18-0830-degrade-postcheck.md`、`state/incidents/2026-12-18-0830-degrade-300333.md`、`logs/publish-20261218-0830-slots12.log`、`state/publish-channels.log`、`state/publish-ledger.json`、`state/sph-missing.md`、`state/sph-watch-2026-12-18.out`、`state/sph-login-recover.log`、`state/locks/sph-login-owner.lock`。

done: 核 12-18 两条 `published_partial` 只缺视频号（dy+xhs 成功、ledger 无 channels、Pi 101/102、verify PARTIAL 2）；确认真因 300333 真失效 + 08:35 扫码未落住；核看守 25853 09:00:09 退出/续 12:15 与 09:03 新看守；抽+投当前活码 031Cj1x；写本审计 + login-health/alerts/sph-missing 留痕。
open: **slot1/slot2 视频号待扫码补发**；当前活码 `031Cj1xn4HEGll2U` / `~/.dsh/im/sph-qr-085849.png`（08:58:49 出，~09:04 到期；过期回「重发」）；补后需恢复 Pi 101/102 `published_at`、verify/audit 重跑、sph-missing 移「已补」、collect 与 12h 重判。
next: 鸣总扫最新码（或回「重发」）→ 新看守（09:03 起，deadline 12:15）/ 发布班补 slot1+slot2 sph → 按 §4 复核；12:15 未恢复 → 12:30 B3 降级 partial。
