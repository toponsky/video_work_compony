# 视频号缺档账 · 单页（CFO 2026-12-13 20:16 要求：一页能答「还缺几条」）

> 口径：只记「已发 dy/xhs 但缺视频号」的条目。**每条补上后划掉并写时间戳。**
> 原因码：`300342` = 视频号登录失效（扫码可恢复）；2026-12-18 实际为 `300333 / AUTH_FAIL`（真失效，同样扫码恢复）。

## 待补（未补）

| 日期 | 队列槽 | slug | 标题 | 已发平台 | 缺 | 原因码 | 记录时间 |
|---|---|---|---|---|---|---|---|
| — | — | （无） | — | — | — | — | — |

**合计待补：0 条**（2026-12-18 两条 SC/CC 已于 13:38:32 / 13:39:58 视频号补发成功、移入「已补」；2026-12-17 两条 10:57/10:58 补发；c23 12:57:13 / c24 18:05:55 补发；2026-12-13 两条已补）

> 2026-12-17 09:43 状态：视频号登录 300342 仍未恢复；**看守 pid 21499**（09:13:43 起；deadline 12:15 / publish-start 09:00）在跑；当前活码 `~/.dsh/im/sph-qr-094231.png` = `content/sph-qr.png`（QR_SRC `0911dSb00ORvml2m`，sha256 `7863a4be…`，72,320B，09:42:05 出，约 09:47 到期；已飞书直投+IM 投递；**以 094231 为准，092157 及更早作废**）。扫后看守自动补 slot1+slot2 sph 并 finalize 中台；后台监控 **pid 21712** 负责补采 05:00/05:10 缺口、verify、把队列置 published 并回填本表；**12:15 前未恢复 → 12:30 c23 / 18:00 c24 按同法降级 partial**（slot5 deferred）。已修 ego_sweep lock 解析（10:15 清扫保留登录页）与看守到点文案。

## 已补（划掉留痕）

| 日期 | slug | 补发时间 | 补发后 platforms | 复核 |
|---|---|---|---|---|---|---|
| 2026-12-13 | `20261213-c17-proof` | **sph 22:03:20** | sph + douyin + xhs | ✅ 中台 `platforms` 三平台齐 |
| 2026-12-13 | `20261213-dance-rabbit-mei-v10` | **sph 22:05:10**（首次 22:03:52 ego 页面异常，重试成功） | sph + douyin + xhs | ✅ 中台 `platforms` 三平台齐 |
| 2026-12-17 | `20261217-news-rppi` | **sph 10:57:28**（API 直发；首发 dy 08:31:22 / xhs 08:31:57） | sph + douyin + xhs | ✅ 中台 id97 `published` 三平台齐；ledger `channels` success；queue `published` |
| 2026-12-17 | `20261213-insight-wrapfilm` | **sph 10:58:36**（ledger；RESULT 10:58:37；API 直发；首发 dy 08:33:23 / xhs 08:33:59） | sph + douyin + xhs | ✅ 中台 id98 `published` 三平台齐；ledger `channels` success；queue `published` |
| 2026-12-17 | `20261216-c23-sausage-3shot` | **sph 12:57:13**（API 直发，clipKey `15078625166687145130`；首发 dy 12:53:51 / xhs 12:54:29 降级） | sph + douyin + xhs | ✅ 中台 id99 `published` 三平台齐；ledger `channels` success；queue slot3 `published`；verify ALL_OK；audit 后台3=中台3/重复0。**非 300342**：12:53 ego 瞬时失败（SESSION_FAIL）被误判 NO_LOGIN，实际登录态一直 OK，未扫码 |
| 2026-12-17 | `20261216-c24-quilt-3shot` | **sph 18:05:55**（API 直发，clipKey `15078780541639396545`；首发 dy 18:01:42 / xhs 18:02:21 降级） | sph + douyin + xhs | ✅ 中台 id100 `published` 三平台齐；ledger `channels` success；queue slot4 `published`；verify ALL_OK 4/0；audit 后台4=中台4/配对4/重复0。**非 300342**：18:00 首发 preflight 全失败系 ego 瞬时失败被误判 NO_LOGIN（preflight 18:02/18:03/18:04/18:07 均 OK、API_OK），未扫码；12h 时点=12-18 06:05 |
| 2026-12-18 | `20261217-news-seniorcycle` | **sph 13:38:32**（API 直发；13:37 扫码恢复后看守自动补；首发 dy 08:31:20 / xhs 08:31:59） | sph + douyin + xhs | ✅ 中台 id101 `published` 三平台齐；ledger `channels` success；queue slot1 `published`；verify ALL_OK；audit 后台2=中台2/配对2/重复0；Pi `published_at` 已恢复首发 08:31:59 |
| 2026-12-18 | `20261217-insight-cc-hotpot` | **sph 13:39:58**（API 直发；13:37 扫码恢复后看守自动补；首发 xhs 08:33:31 / dy 08:34:17 重试成功） | sph + douyin + xhs | ✅ 中台 id102 `published` 三平台齐；ledger `channels` success；queue slot2 `published`；verify ALL_OK；audit 后台2=中台2/配对2/重复0；Pi `published_at` 已恢复首发 08:33:32 |

## 补发规程（不许跳步）

1. 先 `GET /api/company` 拿当前 `platforms`
2. **merge** 成 `{sph} ∪ 已有`，**不要 upsert 覆盖**（`publish_sph_api.py` 会覆盖、`record_publish` SKIP_DUP 不补列）
3. `python3 scripts/publish_all.py --slot <N> --platforms sph`
4. 补完 `GET` 复核三家齐，再在此表「已补」区划一条
5. 队列条目 `published_partial` → `published`

## 复检节奏

- **2026-12-14 07:00** 首次复检（`python3 scripts/preflight_sph.py`）
- 恢复 → 立刻补 2 条
- 08:30 前未恢复 → 当日发布走 `degrade_on_sph_fail`（自动降级 dy+xhs + `published_partial`），这两条继续挂


## 2026-12-17 09:10 · 交接（协调员 bc3e0bf7 → 09:00 告警轮 c5e447ba）

- 09:00 看守 93944 到点退出；**owner 已交 lead c5e447ba**（lock expires 12:15）；新看守 **19214**、补采/收尾监控 **19763**；09:05 活码（sha 7e3b518d…）09:07 飞书投鸣总。
- **我（协调员）09:00–12:15 按住**：不重载/不出码/不 publish slot1,2。
- **08:30 批实况**：slot1 RPPI dy 08:31:22/xhs 08:31:57；slot2 wrapfilm dy 08:33:23/xhs 08:33:59 → dy+xhs 4/4 ✓；缺 sph → `published_partial`（ledger 4 行；中台 2 行 platforms=['douyin','xhs']；verify PARTIAL 2；**audit_backend_count 12-17 = BACKEND_UNAVAILABLE → 后台条数未核**）。
- **扫后必做**：补 slot1+slot2 sph（先查 ledger；只补 sph）→ 中台 platforms 补 sph → `verify_platforms --day 2026-12-17` + **`audit_backend_count --day 2026-12-17` 重跑** → queue slot1/2 → published → 补采（channels + collect_retry）。
- **12:15 后**：12:30 `[c23-3shot]`、18:00 `[c24-3shot]` 未恢复同法 partial；`slots_locked_at=2026-12-17T07:57:35`。留痕：`state/audit/2026-12-17-0830-degrade-postcheck.md`。

> 2026-12-17 10:49 状态：视频号登录 300342 仍未恢复；ego lite 10:40:05 重启导致 10:37 码作废；**10:46:31 新活码** `~/.dsh/im/sph-qr-104718.png` = `content/sph-qr.png`（QR_SRC `061c0zu42dCtll2D`，sha256 `6ee12c62…`，71,809B，纯黑 0.3326，约 10:51 到期；飞书+IM 已投）。看守 **pid 33788**（10:47:50 起；deadline 23:30 / publish-start 08:30）在跑；扫后自动补 slot1+slot2 sph 并 finalize 中台。12:15 前未恢复 → 12:30 c23 降级 partial；17:45 前未恢复 → 18:00 c24 降级。

> 2026-12-17 11:07 状态（**已闭环，待补 0 条**）：10:55:44 鸣总扫码成功 → 10:55:51 `LOGIN_RECOVERED`；看守 pid 33788 自动补发：slot1 `20261217-news-rppi` 视频号 **10:57:28** 成功（FINALIZE 10:57:34 → 中台 id97 `published` `[sph,douyin,xhs]`）、slot2 `20261213-insight-wrapfilm` 视频号 **10:58:36** 成功（FINALIZE 10:58:42 → 中台 id98 `published` `[sph,douyin,xhs]`）；`REPUBLISH_RESULT slot1=ok,slot2=ok`，看守退出（LOCK expired）。ledger 12-17 共 6 行全 success（channels ×2）；queue slot1/2 已 `published`；Pi 行 97 `published_at` 已恢复首发 08:31:22 + note 三平台时间线（行 98 待 slot2 轮恢复 08:33:23）。10:57:28 / 10:58:37 两封「补发成功」邮件里的 GAP（缺视频号 / 缺抖音小红书）是补发过程中间态（`publish_sph_api` 先覆盖 platforms 为 `[sph]`，约 6s 后 `finalize` 才 merge 回三平台），**终态已齐**。05:00/05:10 视频号采集缺口、`verify_platforms`、`audit_backend_count` 由登录恢复轮 `session-577bff29` 统一补采与复核；12:30 c23、18:00 c24 登录已恢复，按正常三平台发布。

> 2026-12-17 13:10 状态（**c23 已闭环，待补 0 条**）：12:30 档 slot3 `20261216-c23-sausage-3shot` 12:53 首发因 ego 瞬时失败（API SESSION_FAIL + 回退 preflight「无法判断登录态」）被误判 `NO_LOGIN` → 降级 dy+xhs（12:53:51 / 12:54:29）、队列 `published_partial`、中台先记 partial；**实际视频号登录态一直有效（preflight 12:42/12:54/12:55 均 OK，非 300342）**。12:57:13 `publish_all.py --slot 3 --platforms sph` API 直发成功（clipKey `15078625166687145130`）→ 队列 slot3 `published` @12:57:13、ledger `channels success`、中台 id99 `published` `[sph,douyin,xhs]`；verify ALL_OK（3 条/未齐 0）、audit 后台 3 = 中台 3 / 配对 3 / 重复 0。根因/修复/事故账见 `state/incidents/2026-12-17-c23-ego-false-degrade.md`、`D-20261217-27`；18:00 c24 照常（API 优先，遇 ego 抖动先复检/重试再决定，不自行降级）。

> 2026-12-17 18:17 状态（**c24 已闭环，待补 0 条**）：18:00 档 slot4 `20261216-c24-quilt-3shot` 首发 preflight 全失败（NO_LOGIN/AUTH_FAIL）→ 18:01:42/18:02:21 降级 dy+xhs、队列 `published_partial`、18:02:22 发《缺视频号》邮件；**实际 sph 登录正常（API_OK；preflight 18:02/18:03/18:04/18:07 均 OK，17:40 keepalive OK），系 ego 瞬时失败被误判，非 300342 → 无需扫码**。18:04:41 `publish_all --slot 4 --day 2026-12-17 --platforms sph`（另一会话执行；本会话未重发）→ **18:05:55 API 直发成功**（clipKey `15078780541639396545`；ledger `channels` success）；queue slot4 `published` @18:05:54；中台 id100 `published` `[sph,douyin,xhs]`。独立复核（本会话 18:12–18:17）：verify 4 条/未齐 0 = ALL_OK；audit 后台 4 = 中台 4 / 配对 4 / 重复 0；中台 note PATCH 补齐三平台时间线+12h 时点（12-18 06:05）；18:09:03 更正告警已投（勿扫码）。事故账：`state/audit/2026-12-17-c23-c24-ego-false-login.md`、`state/incidents/2026-12-17-c24-ego-false-degrade.md`；CFO 令 `D-20261217-39`（开发部修 ego 误判：API 复检后再判降级）；本会话审计 `state/audit/2026-12-17-1817-c24-quilt-backfill-verify.md`。

> 2026-12-18 08:38 状态：视频号 300333/LOGIN_REQUIRED 仍失效（07:11:56 起；真失效非 ego）。08:30 批 slot1 `20261217-news-seniorcycle`（dy 08:31:20 / xhs 08:31:59）、slot2 `20261217-insight-cc-hotpot`（xhs 08:33:31 / dy 首试 ego 失败→08:34:17 重试成功）均 **published_partial，只缺 sph**（待补 2 条）。鸣总 08:35 扫码后页面曾跳 platform/statistic/post 但 preflight 仍 LOGIN_REQUIRED（登录态未落住、页面退回 login）。当前活码 `021CNWGP1Q8UGa1n`（`~/.dsh/im/sph-qr-083726.png` / sha `7d5b6fde…`，08:37:26 出，~08:42 到期；已飞书+IM 投）。看守 25853（deadline 09:00）；扫后自动补 slot1+slot2 sph（先查 ledger），漏则手动 `publish_all --slot N --platforms sph --day 2026-12-18`。12:30 B3 / 18:00 c25+v15 未恢复同法 partial。

> 2026-12-18 09:02 状态（08:35「后台条数未核」告警轮 session-98dd2604）：**12-18 后台条数仍未核**（`audit_backend_count`=unavailable，08:35:48，NO_SESSION 登录页）——与 08:30 批 slot1 SC / slot2 CC 只缺 sph 同因（300333/LOGIN_REQUIRED 真失效，非 ego）。现活码 `031Cj1xn4HEGll2U`（`~/.dsh/im/sph-qr-085849.png` / sha `5430e3d6…`，08:58:49 出，~09:04 到期；08:59 飞书+IM）；落住判据=preflight rc=0 **且** API_OK；9d95e6d2 09:04 兜底最后一张并做「扫了/跳回」双路验收。扫后：补 2 条 sph（先查 ledger）→ verify → **`audit_backend_count --day 2026-12-18` 重核** → collect → Pi platforms `[sph,douyin,xhs]`；未恢复则 12:30 B3 / 18:00 c25+v15 同法 partial；21:30 写「缺视频号 / 后台未核」。审计：`state/audit/2026-12-18-0900-backend-count-unverified.md`。

> 2026-12-18 09:07 状态（三平台未齐告警轮 session-c8eef9c8）：待补仍 **2 条**（SC/CC 只缺 sph；dy+xhs 齐，ledger 无 channels；Pi 101/102 partial）。300333 真失效未恢复（08:35 扫 0016npS 未落住）；看守 25853 09:00:09 退出（still_auth_fail）→ 新看守 **52375（09:03 起，deadline 12:15）+ 53697（09:05 起，deadline 09:20）**；lock 续 12:15；bc9c0c37 08:59 停码；9d95e6d2 **09:05:31 投最后一张**：`021SPpFo4kX8ll2L` / `~/.dsh/im/sph-qr-090523.png` / sha `a9f128f5…`（约 09:10 到期；此后不再自动续码，过期回「重发」）。扫后补 `slot1+slot2` sph（先查 ledger，只补 sph）→ Pi `published_at` 恢复首发（SC 08:31:59 / CC 08:33:32）→ verify+audit+collect → 本表移「已补」。12:15 未恢复 → 12:30 B3 降级 partial。审计 `state/audit/2026-12-18-0900-three-platform-gap.md`。

> 2026-12-18 15:50 状态（**已闭环，待补 0 条**；三平台未齐告警轮 session-a4b89e9e）：13:36:56 页面跳离登录页 → 13:37:03 `preflight rc=0 OK` / `LOGIN_RECOVERED`（鸣总扫码）；看守自动补发：slot1 `20261217-news-seniorcycle` sph **13:38:32**、slot2 `20261217-insight-cc-hotpot` sph **13:39:58**（`REPUBLISH_RESULT slot1=ok,slot2=ok`；13:41:03 `LOCK expired` 看守退出）→ 中台 id101/102 `published` `[sph,douyin,xhs]`、queue slot1/2 `published`、ledger 12-18 共 6 行全 success（channels ×2）；后台实查仅 2 条无重复。15:4x 独立复核：`verify_platforms` = 已发布 2 条 / 三平台未齐 0 / **ALL_OK**；`audit_backend_count` = 后台 2 = 中台 2 / 配对 2 / 重复 0；`preflight_sph` OK；Pi `published_at` 已恢复首发（SC 08:31:59 / CC 08:33:32）+ note 三平台时间线。**本告警邮件为 12:40 定时核对（13:02:07 送达执行）发出，邮件桥 14:25:52 才投到 IM（延迟约 83min），到达时缺口早已闭环，无需扫码/补发。** 12:30 B3（c27）为另案告警、已于 15:48:15 补发三平台齐（Pi id103）；18:00 c25+v15 ready 待发（登录正常）。审计 `state/audit/2026-12-18-1620-three-platform-gap-closure.md`。
