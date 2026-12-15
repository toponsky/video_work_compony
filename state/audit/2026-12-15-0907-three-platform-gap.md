# 2026-12-15 09:06「三平台未齐」告警处置（lead，本会话 session-beaaae36）

> 告警邮件：`Subject: 【视频翻拍公司】三平台未齐 2026-12-15`（09:06 入站）
> 条目：`20261215-insight-whiteshoes` 缺 视频号、`20261215-news-gas` 缺 视频号
> 本会话 = 09:06 邮件唤起的 IM 告警会话（标题「三平台未齐视频条目提醒」）；16:00 前登录仍 300342，等待鸣总扫码。
> 独立核验（只读，并行）：`verify-entries`（task-1）→ [2026-12-15-0907-entries-verification.md](2026-12-15-0907-entries-verification.md)；`verify-recovery`（task-2）→ [2026-12-15-0907-recovery-verification.md](2026-12-15-0907-recovery-verification.md)。

## 1. 结论

1. **告警属实，非误报、非中台回写空窗**：两条均只缺视频号；抖音、小红书已成功；视频号因登录态 **300342** 失效未发（`published_partial`）。
2. **根因 = 视频号登录失效（300342）**（12-14 22:39 起延续；07:00/08:00/08:15/09:08/09:11/09:17 preflight 均 300342），非脚本漏发、非中台漏写。
3. **09:06 这封是重复提醒**：协调员 `session-3f5b4323` 09:06:21 手工复跑 `verify_platforms.py --day 2026-12-15`（未带 `--no-email`）；同缺口 08:44:12 已由 08:40 定时任务 `schedule-d2e42a8b` 发过一封。下一告警点 **12:40**（未补齐会再发）。
4. **两条视频号从未提交**（ledger 无 12-15 `channels` key、发布日志 `AUTH_FAIL 300342 → SPH_SKIPPED`、12-14 21:55 最后后台快照不含 12-15）→ 补发属首发，不是重复条；恢复后仍须 `audit_backend_count.py --day 2026-12-15` 终验。
5. **处置**：保持既有 owner 与看守；本会话只做只读核验 + 现截活码 + 飞书/IM 投递 + 留痕；未手动发布、未写 lock、未重开登录页（仅过期自愈重载）。

## 2. 逐条事实（09:11 快照）

| 项 | `20261215-news-gas`（slot1） | `20261215-insight-whiteshoes`（slot2） |
|---|---|---|
| 队列（`content/queue/2026-12-15.json`） | `published_partial`，published_at 08:31:55 | `published_partial`，published_at 08:34:25 |
| 抖音（ledger） | success 08:31:55 | success 08:34:25 |
| 小红书（ledger） | success 08:37:58（原题 22 字超 20 上限，改短题后成功） | success 08:34:48 |
| 视频号（ledger） | **无 records（无 channels key）** | **无 records（无 channels key）** |
| 中台 `/api/company` | id 88，`published_partial`，platforms `[douyin, xhs]` | id 89，`published_partial`，platforms `[douyin, xhs]` |
| note | 「缺视频号(300342)…现仅缺视频号 1 项…中台 id=88」 | 「缺视频号(300342)，已降级发抖音+小红书；待扫码后补 sph」 |

- `python3 scripts/verify_platforms.py --no-email`（09:07 实跑，只读）：`PARTIAL 2 条`、`2026-12-15 已发布 2 条，三平台未齐 2 条`、两条 `GAP … 缺 视频号`、**EXIT 2**；与邮件正文逐字一致。
- 12-15 队列另 3 条（slot3 `20261214-c21-snow`、slot4 `20261214-c22-scale88`、slot5 `20261215-dance-rabbit-mei-v14`）均 `ready`/`gate=ready`，属 12:30/18:00 待发，不是失败。
- 发布失败仅 slot1 小红书两次标题超限（08:37:58 已成功重试）；无其他失败；`DUP_PUBLISH` 未触发。

## 3. 现场与活码时间线

- **owner**：`session-9e9cdf91`（09:00 告警轮接续）；`state/locks/sph-login-owner.lock` expires **18:20**；唯一看守 **pid 79681**（`--deadline 2026-12-15T18:15 --publish-start 2026-12-15T08:30`，09:05:06 起；09:03:25 起的是 pid 79146）；登录页 space `sph-login-qr` 保持打开。
- **活码轮换**：090321（09:03:21，09:04 飞书+IM）→ 09:08:42 过期 → 090902（09:09:02，09:09 飞书+IM）→ 09:14:16 过期 → 091436（09:14:36，t=1797326056945，sha256 `19777c1dda8f…`）→ 091910（09:19:10，t=1797326330596，sha256 `9a613ac1500e…`，本会话主动换新）→ 09:25:28 过期 → **092548（09:25:48，t=1797326728828，sha256 `caec59ef3aca…`，owner 重载出码；本会话 09:26:50 实核 LIVE；lock 已记 qr_served_file=092548）**。
- **owner 校正**：lock 的 `watch_pid` 已改为「09:03:25 起=79146，09:05:06 起=79681」；后续统一报 **sha256**。
- **本会话动作**：09:07:26 现截同码（090726，未重载）→ 09:14:15 现截发现 090902 已过期，自愈重载登录页（t=1797326056945）→ **091436**（567×567 纯黑自检 + 目视清晰，`qr_expired=False`）→ `~/.dsh/im/sph-qr-091436.png`；09:15 飞书直投：图片 `om_x100b7d241e5fa0a0dfc0d34990` / 文本 `om_x100b7d241e65f4acc31b2da58f`。09:18:50 现截 091436/091835 仍有效但临近 5 分钟到期 → `--snap --fresh --deliver` 重开登录页（t=1797326330596）→ **09:19:10 活码 091910**（纯黑自检 + 目视清晰，`qr_expired=False` LIVE）→ `~/.dsh/im/sph-qr-091910.png`；09:20 飞书直投：图片 `om_x100b7d242f28e0a8df65435274` / 文本 `om_x100b7d242f3670b0c01b3f618b`；`dsh_im_return_file` 登记 091910；两次均已 `session_send` 同步 owner。**以 091910 为准**，090321/090611/090726/090902/091436/091835 全部作废。
- **sha 更正**：`state/login-health.log` 09:15 条所写 `f0571038…` 是默认 `shasum` 的 SHA-1，非 sha256；09:17 已追加 `QR_SHA_CORRECTION`（091436 的 sha256=`19777c1d…`）。
- **preflight**：09:17:12 仍 `ERROR 自检接口返回 300342`（exit 1）；后台无法核数（同因）。

## 4. 扫码后会发生什么（看守自动补发，只读精读确认）

1. `check_loop`（20s 看 URL 跳离登录页 / 每 180s preflight）发现恢复 → `republish()` 对队列**所有 `published_partial`** 逐条 `publish_all --slot N --platforms sph --day 2026-12-15`；当前即 **slot1 + slot2**；若 12:30/18:00 已降级，扫码时会把当时 partial 的 slot3/4/5 一并补（看守到 18:15）。
2. **只发 sph，不进 dy/xhs 循环 → 不会重复发抖音/小红书**；sph 自带 ledger `channels` skip、后台同标题查重、slot 锁、API 优先 + 浏览器兜底重试。
3. 成功自动更新：queue→`published`、ledger→`|channels=success`、Pi→`platforms=[sph,douyin,xhs]`+`status=published`（POST + `record_publish` + `finalize_pi`）、收尾 `verify_platforms --no-email`。
4. 失败：`publish_all`/`publish_sph` 发 urgent；看守记 fail 后仍发 normal「补发结果 slotN=fail」并 **exit 0、一次性退出不重试** → 失败槽留 partial，需人工 `publish_all --slot N --platforms sph`（先查 ledger）。
5. **终验**：`verify_platforms.py --day 2026-12-15`（应 `ALL_OK 三平台齐`、exit 0）+ `audit_backend_count.py --day 2026-12-15`（后台条数=应发数、无同片重复）。注意 news-gas 的 title vs short 前 10 字不一致 → 配对可能 matched=1/2，但 `equal` 比条数（2=2），需人工确认后台 2 条各 1 条。

## 5. 12:30 / 18:00 暴露面

- slot3 `20261214-c21-snow`（12:30）、slot4 `20261214-c22-scale88` + slot5 `20261215-dance-rabbit-mei-v14`（18:00）现均 `ready/gate=ready`。
- **12:15 前恢复 → 12:30 正常三平台**；**17:45 前恢复 → 18:00 正常**。未恢复：`daily_publish` 走 `degrade_on_sph_fail` → dy+xhs + `published_partial` + note + 飞书 + 中台 partial 行；12:40 / 18:40 定时 verify 报 PARTIAL/GAP + 邮件。12:15 / 17:45 preflight 无独立定时任务，归发布班/值班手动 tee 留痕。
- 18:15 后扫码无自动补发；若 12:30 前扫码、18:00 再失效，看守已退出需新看守/人工。

## 6. 待开发部（不阻塞；详见 recovery 报告 §6）

1. `sph_already` 查 ledger 用 `|sph`、实际写 `|channels` → 该防线失效（靠 Pi `/api/company` 兜底）。
2. slot1 后台同标题查重因 title 与 short 前 10 字不一致失效（slot2 正常）→ 补后必须人工确认后台 2 条各 1 条。
3. `publish_all` 自身不拿 slot flock，与手工并发有双发窗口 → 坚持「唯一 owner/唯一看守」；扫后不要并行手工补发。
4. 看守拿不到 slot 锁即放弃退出；`sph_already` skip 不 finalize；成功即退出（18:00 后无自动补发）。
5. lock 叙述小误：`watch_pid=79681（09:03:25 起）` 实为 79146 09:03:25 → 79681 09:05:06；已同步 owner 校正（操作事实正确）。
6. `audit_backend_count` / `publish_all` 的 title-vs-short 配对口径；`company/08-daily-ops.md` §8 旧口径。

## 7. 本会话只读边界与留痕

- 未发布、未写 lock、未改 queue/中台/ledger/脚本/定时任务；仅执行了 `sph_login_recover.py --snap --deliver`（过期自愈重载）与 `feishu_qr_send.py` 投递。
- 留痕：`state/alerts.log`（本文件对应的 ACK 行）、`state/login-health.log`（09:15 QR_REFRESH + 09:17 QR_SHA_CORRECTION）。
- 扫后：看守自动补发；slot1 后核=`session-dcc6e893`、slot2 后核=`session-2ad29909`；本会话在鸣总回「已扫」后独立复核并回报。
