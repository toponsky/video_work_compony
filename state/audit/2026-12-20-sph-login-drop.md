# 2026-12-20 视频号掉登录事件（sph 300333/300342）· 值班 lead 记

## 时间线（UTC）
- **12-19 14:43** 恢复（鸣总扫码）；12-20 起新会话/新 CFO 096f6879。
- **12-20 15:46:35** 首次「07:00 出码窗未出新码（QR 仍旧码）」urgent；**16:22:11/16:32:00** 平台登录失效 alert（视频号）；**17:30:05** 17:30 preflight 300342/300333（18:00 自动发布将失败）。
- **17:44:08** 值班起看守 `sph_login_recover.py`（pid 46859；deadline 21:30；publish-start 18:00）；**17:44:26** 新活码；**17:45:20** 飞书投鸣总（第 1 次）。
- **18:00 档 lf04**：preflight 全部失败（NO_LOGIN）→ **降级 dy 18:01:33 / xhs 18:01:58**；sph 未发 → queue `published_partial` 18:01:59（alert 18:01:59 缺视频号）；verify PARTIAL 1（lf04 缺视频号）/已发 3/未齐 1；audit 后台不可用（NO_SESSION）。
- **18:03** 鸣总扫一次 → 落 `statistic/post` **未落住**（非 /platform）；preflight 仍 LOGIN_REQUIRED；17:45 码过期。
- **18:14:05** 第 2 次新码（`--snap --fresh --deliver`；`sph-qr-181405.png`）→ 飞书投鸣总（提示点「确认登录」）。
- **20:04:40** 第 3 次新码（`sph-qr-200440.png`）→ 飞书；**20:16:43** 第 4 次新码（`sph-qr-201643.png`）→ 飞书。
- **21:30:13** 看守 46859 到点：WATCH_RESULT=still_auth_fail；LOCK expired；登录页保持打开。**21:30 窗过** → 20:35 快照 UNVERIFIED_SPH_DOWN；lf04 保持 partial；12-20 12h（电热毯 20:30）/12-19 down T+24h 记未核。
- **21:48:55** 续看守 pid 67981（deadline 12-21 09:00；publish-start 12-21 08:00）。**21:50:03** `--snap --fresh` 发现页面跳 `platform/statistic/post`（18:03 残留 browser 登录态）→ 截到旧图；**21:50:24** close `sph-login-qr` space → 看守 21:50:28 重开 → **21:50:44 真活码**（71615B / sha f03228ff…）→ **21:50:54 飞书投鸣总（第 5 次；并更正 21:50 旧码作废）**。
- **23:39:38** 鸣总扫成：看守 KEEPALIVE_OK；**preflight OK / API_OK**（authKey=yes uin=1420403308）；REPUBLISH 检查：SLOT5 未到最早补发时间（08:00）→ 暂缓；LOCK expired。
- **12-21 08:00（裁）**：flock+ledger 查重后 `publish_all --slot 5 --day 2026-12-20 --platforms sph` 补 lf04 sph → verify/audit → queue published → collect（12-17/12-20/12-21 首采重判）；08:15 预核；08:30 鞋 正常三平台。

## 影响
- 失效窗：**15:46–23:39**（≈7h53m；12-19 14:43 恢复 → 12-20 15:46 失效 ≈ 25h03m，疑 TTL≈24h）。
- 12-20 发布：电热毯 08:31 / c26 12:31 三平台齐；**lf04 18:00 缺视频号（published_partial；dy/xhs 已发）**。
- 12-20 12h：电热毯 20:30、c26 00:30、lf04 06:00 → **未核（缺 sph）**；12-19 down T+24h → 未核；待补采重判。
- 无重复发布/无错发；出码 5 次（17:45/18:14/20:05/20:17/21:50:54）+ 18:03 扫后未落住。

## 根因/改进
- 根因：登录态 TTL≈24h + 无自动重扫；18:03 扫后落 statistic/post 未落住（browser 态 ≠ API authKey）；21:50 页面残留 browser 态导致 `--snap --fresh` 截旧图（已在 21:50:24 close+reopen 修）；看守不自动 REOPEN 过期码（靠人 出码）；`publish-start`/`cleanup-0906` 日期 bug（IT 核）。
- 改进（入 12-20/12-21 复盘）：① 告警标题明示「出码/需人扫」；② 保活 4h→2h；③ 每日固定重扫（12-21 起 08:15 预核 + 14:00–15:00 主动检）；④ 失效自动出码 + 投递（QR 自动飞书）；⑤ `--snap --fresh` 前先确认页面=login（或 close+reopen）；⑥ 补发窗口 08:00 固定；⑦ 12-21 14:00–15:00 sph 主动检保留。
