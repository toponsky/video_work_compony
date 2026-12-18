# 2026-12-18 16:20「三平台未齐 2026-12-18」邮件告警收口（lead，session-a4b89e9e）

> 邮件：`Subject: 【视频翻拍公司】三平台未齐 2026-12-18`，正文：
> `2026-12-18 有三平台未齐的条目：- 20261217-insight-cc-hotpot: 缺 视频号；- 20261217-news-seniorcycle: 缺 视频号`。
> IM 入站：**14:25:52Z**（`~/.dsh/integrations/dsh-email/bots/email_20ddfbb0946a15d2d0b69a54/state.json` → `pendingMessages` 中 text 含「2026-12-18 有三平台未齐的条目」的记录 `createdAt=2026-12-18T14:25:52.130Z`；`messageId=<6b252ed2.0b4a38d4.198ead.17e8@mx.google.com>`）。
> 与 09:00 告警轮（`session-c8eef9c8`，08:40 定时核对触发）同缺口、同正文；本次是 **12:40 定时核对** 的第二次告警，**到达时缺口已于 13:38/13:39 闭环**。
> 本会话边界：只读核验 + 恢复被覆盖的 Pi 元数据 + 队列 note/缺档账/告警账/审计留痕；**未发布、未补发、未重发 dy/xhs、未改登录态/看守/lock/定时任务/脚本；未动 slot3/4/5**。

## 1. 结论

1. **告警属实但已过期（stale）——邮件到达前约 47 分钟缺口已闭环，无需扫码/补发。**
2. **邮件为何此时才到**：`schedule-d2e42a8b`「三平台齐发核对（08:40/12:40/18:40）」的 12:40 occurrence 因 DSH 重启/调度积压，**13:02:07 才送达执行**（`state/audit/2026-12-18-schedule-delay.json`：`scheduledAt=12:40:00Z → deliveredAt=13:02:07Z`）。那一刻 SC/CC 仍是 `published_partial`、只缺视频号（08:30 批降级、视频号 300333 真失效未恢复），于是发出本邮件。邮件桥把 13:02 前后的这批告警积压到 **14:25–14:27** 才投进 IM（同期 13:02:46「视频号登录失效（12:00 preflight）」14:26:07 入、13:05「DSH web 刚重启」14:27:36 入），所以本邮件在**闭环后约 45 分钟**才把旧状态送到。
3. **闭环时间线**：13:36:56 页面跳离登录页 → **13:37:03 `preflight rc=0 OK` / `LOGIN_RECOVERED`**（鸣总扫码）→ 看守自动补发：slot1 `20261217-news-seniorcycle` sph **13:38:32**、slot2 `20261217-insight-cc-hotpot` sph **13:39:58**；`FINALIZE` 13:38:56 / 13:41:03 三平台齐；`REPUBLISH_RESULT slot1=ok,slot2=ok`、13:41:03 `LOCK expired` 看守退出（`state/sph-login-recover.log`）。
4. **终态（16:0x–16:2x 实核）**：`verify_platforms --day 2026-12-18 --no-email` = 已发布 3 条（SC/CC + 另案补发的 c27）/ **三平台未齐 0 / ALL_OK**；`audit_backend_count` = 后台 3 = 中台 3 / 配对 3 / 重复 0（两条目标各仅 1 条后台、无重复）；ledger 12-18 共 9 行（3 条 × 3 平台）全 success；Pi id101/102 `published` `[sph,douyin,xhs]`；queue slot1/2 `published`；`preflight_sph` OK。
5. **恢复被覆盖的元数据**（延续 12-17 RPPI/wrapfilm 口径）：`publish_sph_api` 补发时把 Pi `published_at` 覆盖为补发时刻（13:38:32 / 13:39:58）、`note` 覆盖为「publish_sph_api 直发」；本会话已 PATCH 恢复：**id101 `published_at=2026-12-18T08:31:59+00:00`、id102 `2026-12-18T08:33:32+00:00`**（补发前首发时刻），note 写三平台时间线 + 300333 降级事实。
6. **补发日志里的 GAP 是中间态**：13:38:33 `GAP ... 缺 抖音/小红书`（slot1 刚发完 sph、finalize 尚未 merge）、13:39:59 `GAP cc-hotpot: 缺 抖音/小红书`（同上）——终态均三平台齐，不是回退。

## 2. 逐条事实（16:1x 快照）

| 项 | `20261217-news-seniorcycle`（slot1） | `20261217-insight-cc-hotpot`（slot2） |
|---|---|---|
| 首发 dy | 08:31:20 | 08:34:17（首试 08:33:05 ego `Task space does not exist` 失败 → 重试成功） |
| 首发 xhs | 08:31:59 | 08:33:31 |
| 视频号补发 | **13:38:32**（API 直发） | **13:39:58**（API 直发） |
| 队列 `content/queue/2026-12-18.json` | `published`，published_at 13:38:32，note 已追加闭环 | `published`，published_at 13:39:58，note 已追加闭环 |
| ledger（`state/publish-ledger.json`） | douyin 08:31:20 / xhs 08:31:59 / **channels 13:38:32**，全 success | xhs 08:33:31 / douyin 08:34:17 / **channels 13:39:58**，全 success |
| 中台 `/api/company` | id **101** `published` `[sph,douyin,xhs]`，published_at 已恢复 **08:31:59**，note 三平台时间线 + 300333 | id **102** `published` `[sph,douyin,xhs]`，published_at 已恢复 **08:33:32**，note 三平台时间线 + 300333 |
| 视频号后台（`audit_backend_count`） | 1 条：`15079370947312357410`，短标题「高考改革放慢：3科新考纲给时间」，13:38:17 | 1 条：`15079371755138781221`，短标题「热菜别等凉」，13:39:53 |
| 补发前状态（09:00 起） | `published_partial`，仅 dy+xhs，无 channels 行 | `published_partial`，仅 dy+xhs，无 channels 行 |

- 16:2x `python3 scripts/verify_platforms.py --day 2026-12-18 --no-email` → `2026-12-18 已发布 3 条，三平台未齐 0 条` / `ALL_OK 三平台齐` / exit 0。第 3 条 = `20261216-c27-dogtable-3shot`（12:30 档另案，15:48:15 补发三平台齐，不属本邮件两条）。
- 16:2x `python3 scripts/audit_backend_count.py --day 2026-12-18 --no-email` → `后台 3 条 / 中台 3 条 / 配对 3 / 重复 0` / `OK 后台=中台 且无重复`。
- 16:2x `python3 scripts/preflight_sph.py` → `OK 视频号已登录（明天无云）`。

## 3. 告警 / 补发 / 恢复时间线

| 时刻（UTC） | 事项 | 证据 |
|---|---|---|
| 07:11:56 | 视频号登录真失效 300333 确认（值班） | `state/login-health.log`、`state/sph-login-recover.log` |
| 08:30 批 | SC/CC 视频号 `AUTH_FAIL 300333` → 降级 dy+xhs → `published_partial`（只缺 sph） | `logs/publish-20261218-0830-slots12.log` |
| 08:40 | 定时三平台核对（第 1 封「三平台未齐」邮件 → 09:00 告警轮 `c8eef9c8`） | `state/audit/2026-12-18-0900-three-platform-gap.md` |
| 12:00–12:15 | 出码窗；12:15 硬线未恢复（看守 12:15:03 `still_auth_fail` 退出） | `state/sph-login-recover.log` |
| **12:40 → 13:02:07** | **定时三平台核对延迟送达执行**；此时两条仍缺 sph → 发本封邮件 | `state/audit/2026-12-18-schedule-delay.json` |
| 13:02:46 / 13:05:09 | 「视频号登录失效」「DSH web 刚重启」告警（同批邮件，14:26–14:27 才入 IM） | `state/alerts.log`、email state |
| 13:24–13:27 | 重开登录页、出码、lock 延到 18:20、重起看守（deadline 18:15） | `state/locks/sph-login-owner.lock`、`state/login-health.log` |
| 13:36:56 | 页面跳离登录页（扫码成功） | `state/sph-login-recover.log` |
| **13:37:03** | `preflight rc=0 OK` → `LOGIN_RECOVERED 进入补发` | 同上 |
| **13:38:32 / 13:39:58** | slot1 SC / slot2 CC 视频号补发成功（API 直发） | `logs/publish-all-2026-12-18-slot1.log` / `slot2.log` |
| 13:38:56 / 13:41:03 | FINALIZE 三平台齐；`REPUBLISH_RESULT slot1=ok,slot2=ok`；LOCK expired | `state/sph-login-recover.log` |
| **14:25:52** | 本邮件（12:40 核对那封）才被邮件桥投到 IM（滞后约 83min） | email state `pendingMessages.createdAt` |
| 15:48:15 | 另案：slot3 c27 补发三平台齐（12:30 未发告警闭环） | ledger、Pi id103 |
| 15:5x–16:2x | 本会话核验 + 恢复 Pi 元数据 + 留痕 | 本审计 |

## 4. 本会话动作 / 证据

- **只读**：`verify_platforms --day 2026-12-18 --no-email`、`audit_backend_count --day 2026-12-18 --no-email`、`preflight_sph.py`、`GET /api/company`、queue/ledger/`state/publish-channels.log`/`state/sph-login-recover.log`/`state/alerts.log`/`state/login-health.log`、email state.json、schedule delay audit。
- **写**：
  1. Pi id101 / id102 PATCH（200）：恢复 `published_at`（08:31:59 / 08:33:32）+ 三平台时间线 note；
  2. `content/queue/2026-12-18.json` slot1/slot2 note 追加闭环（「待补已闭环」）；
  3. `state/sph-missing.md`：待补 2 → **0**；两条移入「已补」区；补 15:50 闭环状态行；
  4. `state/alerts.log`、`state/login-health.log` 追加收口留痕；
  5. 本审计。
- **未做**：未手动发布/补发/重发 dy·xhs；未改登录态、看守、lock、定时任务、脚本、company/；未动 slot3/4/5（slot3 由另案会话于 15:48 补发）；未建 12h 判点任务。

## 5. 风险 / 后续（不属本会话改动范围）

1. **邮件/IM 投递滞后且乱序（本邮件=旧闻）**：13:02 前后那批告警在 14:25–14:43 才陆续入 IM，导致「已闭环的旧缺口」在闭环后又唤醒一轮会话，与 12:17 已记录的「同事件重复告警」问题叠加。建议 IT/开发部核查 email 桥轮询/积压（是否受 10:45–13:03 DSH 重启影响），并对「三平台未齐」加「同缺口集合冷却/已闭环不发」去重。
2. **12h 自动快照窗口会漏这两条**：`views_12h_snapshot.py` 按 ledger `channels` 首发计 11.5–14h 窗口；两条 channels 首发 13:38:32 / 13:39:58 → 20:35 档 age 6.9h（太早）、00:35 档 10.9h（<11.5）、06:10 档 16.5h（>14），**三档都不命中**。Pi `published_at` 已恢复首发，`check_12h.py --recent 14` 在 20:35 可选中；请 20:00/20:35 值班对这两条显式 `check_12h.py --slugs 20261217-news-seniorcycle,20261217-insight-cc-hotpot` 判（或安排 01:35 判点；建任务需 Owner/CFO）。
3. **12:30 B3（c27）**：另案告警；15:48:15 已补发三平台齐（Pi id103），其 `note` 仍为「publish_sph_api 直发」，待该案会话补三平台时间线/首发时刻。
4. **18:00 档**：slot4 c25、slot5 v15 均 ready；preflight OK；按 18:00 定时发布。

done: 核 12:18 两条告警=12:40 核对旧闻（13:02 发→14:25:52 入 IM）；证实 13:37:03 扫码恢复→13:38:32/13:39:58 补发→13:41:03 三平台齐；终态 verify ALL_OK、audit 3=3/重复 0；恢复 Pi 101/102 published_at+note；更新 queue note、sph-missing 待补 2→0、alerts/login-health、本审计。
open: 无缺口（待补 0）；**12h 自动快照三档都不命中这两条**（需 20:35 显式判点或 01:35 判点）；邮件桥滞后/去重待 IT/开发部；slot3 c27 note 待另案收口。
next: 20:00/20:35 值班对 SC/CC 显式 `check_12h.py --slugs ...`；18:00 正常发 slot4/5；运维查邮件桥滞后。
