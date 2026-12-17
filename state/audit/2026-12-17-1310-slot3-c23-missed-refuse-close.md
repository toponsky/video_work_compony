# 2026-12-17 12:50 slot3「应发未发」告警处置（lead，session-09ff79cd）

> 告警入站：`2026-12-17T12:50:32+00:00` urgent《12:30 档 slot3 应发未发》——「12:30 已过 20 分钟，队列 slot3 `20261216-c23-sausage-3shot` 仍为 ready（应 published）」。
> 触发源：`heartbeat.check_publish_due`（`79996b6` 新增，`state/heartbeat.log` 12:50:42 `ALERT publish-missed-12:30-3`；`heartbeat-dedup.json` 键 `publish-missed-12:30-3` = 12:50:32）。
> 定位：**告警属实，真未发**（非误报、非回写空窗、非调度未触发）；12:30 定时任务被 2h 间隔硬闸 `REFUSE_TOO_SOON` 拒绝 → 12:53–12:57 补发，**12:30 档延迟 24–27 分钟**；**终态三平台齐**。同事件另见 `state/incidents/2026-12-17-c23-ego-false-degrade.md`（发布班 8ae86b4b）与 `D-20261217-26/27`；本审计只负责「应发未发」告警轮：原始证据、闸修核查、终态与残留风险。

## 1. 结论

1. **12:30 确实没发**：`schedule-48461f8f`（每日发布-12:30）`lastDelivery.deliveredAt=2026-12-17T12:30:09.734Z` 已投发布班 `session-31dd110f`；该会话执行 `python3 scripts/daily_publish.py --slot 3` 返回
   `REFUSE_TOO_SOON 上一条 2026-12-17T10:58:36+00:00 距今 1.53h < 2h，拒绝发布 20261216-c23-sausage-3shot（--force 可绕过，但当日复盘判红）`，`[exit code: 5]`，**未发布、未 `--force`、未重试**。
2. **根因**：`last_publish_utc` 把上午恢复登录后的 **sph 补发**（RPPI 10:57:28 / wrapfilm 10:58:36，写进 `publish-channels.log`）当成「上一次发布」→ 12:30 距 10:58:36 仅 1.53h < 2h → 硬闸拒绝。**不是调度没触发，而是补发被当成一次计划发布**（D-20261217-26）。同一根因 12-10 已发生过一次（09:00 批拖到 12:15，挡住 12:30）。
3. **修复**：`79996b6`（12:50:42）`last_publish_utc` 只认计划时点 08:30/12:30/18:00 ±10min 内的发布为 2h 锚（补发/手动不算）；`heartbeat` 加 `check_publish_due`（到点 +10min 应 published 却无 → 告警）——本封 12:50 告警即其首次触发。`21f9a5a` 另修 `publish_sph_api` 补 sph 时 union 已有平台（原覆盖成 `['sph']`）+ `check_sph_skipped`。
4. **实际发布（补发）**：12:52 手动重跑 `daily_publish --slot 3` 通过闸 → **dy 12:53:51 / xhs 12:54:29**；sph 因 ego 瞬时失败（`API_FAIL→SESSION_FAIL→preflight 无法判断登录态`）被误判 `NO_LOGIN` 走降级（**非 300342**，12:42/12:54/12:55 preflight 均 OK，另案 D-20261217-27）→ **12:57:13 `publish_all.py --slot 3 --platforms sph` API 直发成功**（clipKey `15078625166687145130`）→ 三平台齐。
5. **终态（本会话 12:59–13:05 实测）**：queue slot3 `published` @`2026-12-17T12:57:13+00:00`；中台 id 99 `published` `['sph','douyin','xhs']`；ledger 3 行 success（douyin 12:53:51 / xhs 12:54:29 / channels 12:57:13）；`verify_platforms --day 2026-12-17 --no-email` = **已发布 3 / 三平台未齐 0 / ALL_OK**（EXIT 0）；`audit_backend_count --day 2026-12-17` = **后台 3 / 中台 3 / 配对 3 / 重复 0 = OK**；`preflight_sph.py` 13:05 = `OK 视频号已登录（明天无云）`；**无重复发布**。

## 2. 原始证据

| 项 | 实测 |
|---|---|
| 12:30 定时投递 | `~/.dsh/storages/schedule.json` → `schedule-48461f8f…`：`lastDelivery={scheduledAt: 2026-12-17T12:30:00Z, deliveredAt: 2026-12-17T12:30:09.734Z, targetSessionId: session-31dd110f…}` |
| 12:30 拒绝原文 | `session-31dd110f` 转录（`session.v4.jsonl.zstd`）：`REFUSE_TOO_SOON 上一条 2026-12-17T10:58:36+00:00 距今 1.53h < 2h，拒绝发布 20261216-c23-sausage-3shot…` + `[exit code: 5]` |
| 12:30 发布班回执 | 同转录回复：「未发布。脚本返回 `REFUSE_TOO_SOON`：上一条 `10:58:36` 刚发布（距现在 1.53 小时），不足 2 小时…没有 `--force`、没有重试。这已经是第二次同因（12-10 也是 09:00 批被延到 12:15 才发，把 12:30 档挡住）。建议 Owner 决定：要么把 12:30 档的时点后移，要么把最小间隔从 2h 放宽。」 |
| 告警触发 | `state/heartbeat.log`：12:50:42 `ALERT publish-missed-12:30-3: 12:30 档 slot3 应发未发`；12:51:27 `DEDUP`（60 分钟内已告警）；12:59:50 / 13:06:28 `publish-due: 已核`（不再报） |
| 补发日志 | `logs/publish-20261217-1230-slot3-manual.log`（12:52–12:57：QC_OK → AUTO_SHRINK → sph API_FAIL/SESSION_FAIL → preflight NO_LOGIN → 降级 FANOUT dy/xhs → COMPANY_ROW_INSERT → `PARTIAL …（sph 待补）` RC=0）；`logs/publish-all-2026-12-17-slot3-sph-backfill.log`（12:55:49–12:57:14：`RESULT sph OK (API)`） |
| 渠道日志 | `state/publish-channels.log`：c23 douyin 12:53:51 / xhs 12:54:29 / api clipKey `15078625166687145130` 12:57:13 / channels success 12:57:13 |
| ledger | `state/publish-ledger.json`：c23 3 行全 success（douyin 12:53:51 / xhs 12:54:29 / channels 12:57:13）；12-17 共 9 行（RPPI/wrapfilm/c23 × 3） |
| queue | `content/queue/2026-12-17.json` slot3 `published` @12:57:13；note 已由发布班回填（12:57:13 sph 补发成功…非 300342…12h 时点=12-18 00:57） |
| 中台 | `GET /api/company`：id 99 `20261216-c23-sausage-3shot` → `published` `['sph','douyin','xhs']` `published_at=2026-12-17T12:57:13+00:00`；12-17 共 3 行（id97/98/99） |
| verify / audit | `state/audits/2026-12-17-backend-count.json`（13:00:08）：后台 3 / 中台 3 / equal=true / 配对 3 / 重复 0 |
| 登录态 | 本会话 13:05 `preflight_sph.py` → `OK 视频号已登录（明天无云）`（佐证 12:52/12:54 的「登录失效/缺视频号 300342」为 ego 误判，非真掉线） |

## 3. 闸修核查（只读实测，13:05–13:08）

- **当前 18:00 c24 不会被拦**：现网 `last_publish_utc(ROOT, ("api","ui"))` = `2026-12-16T18:09:30+00:00`（今日 10:57:28 / 10:58:36 / 12:57:13 均不计锚）→ 到 18:00 gap ≈ 23.8h ≫ 2h → 不触发 `REFUSE_TOO_SOON`。
- 逻辑测试（临时目录，不动现网日志）：`today actual (10:58, 12:57) → None`；`yesterday 18:09 + today 10:58/12:57 → 2026-12-16 18:09:30`；`+ today 18:02 → 2026-12-17 18:02:10`（命中锚）→ 符合预期。
- **⚠ 残留 1（2h 闸在「延迟批 + 下一档」场景会被绕过）**：锚点法把「不在 ±10min 内」的正常批次也排除。模拟 `08:30 批拖到 11:00 + 12:30 档` → `last=12:30:05`，即 11:00 与 12:30 仅隔 1.5h 仍放行；12-10 场景（09:00 批 12:15 + 12:30 档）新逻辑会连发两批 15 分钟间隔。**建议**：按 D-20261217-26 首选方案，补发/补 sph 行显式带 `backfill` 标记（不计 2h 锚），其余发布（含延迟批）仍计入锚点。
- **⚠ 残留 2（时区硬编码 UTC）**：`_loc = t.astimezone(timezone(timedelta(hours=0)))  # 都柏林冬令 = UTC`。2027-03-28 进入夏令时后 08:30/12:30/18:00 都柏林 = 07:30/11:30/17:30 UTC，锚点全不匹配 → 2h 闸**静默失效**。建议改用 `zoneinfo.ZoneInfo("Europe/Dublin")`（假期内不影响）。
- **⚠ 残留 3（拒绝时无本地日志）**：12:30 被拒只打印到会话 stdout（无 `logs/` 文件、无即时告警），直到 +10min 才由 `check_publish_due` 检出（已有，可接受）；`check_publish_due` 窗口为 due+10min…due+3h，超 3h 后不再报（低风险）。建议 `daily_publish` 的 `REFUSE_TOO_SOON` 同时写 `logs/` 并即时告警。

## 4. 分工与并行会话（同一时刻多条告警）

| 会话/角色 | 负责 | 状态 |
|---|---|---|
| 发布班 `8ae86b4b` | 12:52 手动重跑、12:57 sph 补发、queue note、`state/incidents/2026-12-17-c23-ego-false-degrade.md`、alerts 13:02 收口 | 已完成 |
| 开发部 | `79996b6`（闸+体检）、`21f9a5a`（union+check_sph_skipped）、`78018d2`（D-20261217-27） | 已完成 |
| 值班经理 | 12:47 根因定位、清 12:30 残锁 47507、night-watch 12:47/13:01/13:05 闭环 | 已完成 |
| `session-5a10bc64`（补发失效视频号平台轮） | 12:54:30《缺视频号》告警轮；已执行 12:57 sph 补发 | 进行中/收尾 |
| `session-6e69bdda`（视频号登录失效轮） | 12:52:44《视频号登录失效》告警轮（ego 误判，非 300342） | 已收尾/闲置 |
| **本会话 `09ff79cd`（slot3 应发未发轮）** | 只读复核 + 12:30 原始转录证据 + 闸修边界测试 + 本审计 + alerts 留痕 | 已完成 |

- 本会话**只写**：本审计文件、`state/alerts.log` 一行闭环留痕。**未改**代码/队列/中台/ledger/定时任务/看守/锁；未重发、未出码、未发飞书/邮件。

## 5. 遗留 / 下一步

1. **18:00 c24 `20261216-c24-quilt-3shot`**：`ready`，闸已核不拦；17:30 自检 + 17:50 preflight + 17:55 预核；API 直发优先，若 ego 再抖动先复检/重试再决定降级（见 incident 文件建议）；18:12 核 `verify_platforms` + `audit_backend_count`。
2. **开发部**：残留 1（backfill 标记替代锚点猜测）、残留 2（Europe/Dublin 时区）、残留 3（REFUSE 落 log/即时告警）。
3. **12h 判点**：c23 从 sph 时刻 `12:57:13` 起算 → **12-18 00:57**（已记 night-watch）。
4. 本告警**无需 Owner 动作**；告警已由 heartbeat 发出，本会话不另发飞书/邮件。

done: 新增 `state/audit/2026-12-17-1310-slot3-c23-missed-refuse-close.md`；`state/alerts.log` 追加本告警闭环一行；只读核验 queue/ledger/中台/verify/audit/preflight 与 12:30 会话转录；逻辑测试闸修边界。
open: 18:00 c24 尚未发（待 18:00 档）；闸修 3 个残留（锚点法边界、DST 时区、REFUSE 落 log）待开发部排期；12h 判点 12-18 00:57。
next: 17:50–18:12 发布班按 18:00 流程发 c24 并核 verify/audit；开发部评估把补发行改显式 `backfill` 标记 + `Europe/Dublin` 时区。
