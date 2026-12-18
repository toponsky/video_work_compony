# 2026-12-18 13:41《视频号登录已恢复》通知轮 · 核验 / slot3 迟发补发 / 补采 / 18:00 准备（17:10 UTC）

- 触发邮件：`Subject: 【视频翻拍公司】视频号登录已恢复`，「扫码成功，补发结果：slot1=ok,slot2=ok」（`state/alerts.log` 13:41:03），本会话约 14:50 才收到（DSH 重启/积压后延迟）。
- 闭环 owner：本会话（lead，IM 通知轮）。协作：`collect-backfill`（补采，task-1）、`recovery-verifier`（独立复核，task-2）；并行会话 `session-a4b89e9e` 已做 Pi 101/102 元数据 + queue note + `sph-missing` 更新（其审计 `state/audit/2026-12-18-1620-three-platform-gap-closure.md`），本会话复核并引用、不重复改。
- 原则：不信邮件结论，逐条对 `sph-login-recover.log` / ledger / 队列 / 中台 API / 审计 JSON 复盘。

## 一、登录恢复与 slot1/slot2 补发终态（复核结论：真恢复、三平台齐）

| 项 | 邮件说法 | 实测 | 证据 |
|---|---|---|---|
| 扫码登录恢复 | 扫码成功 | ✅ 13:36:56 页面跳离登录页 → **13:37:03 `preflight rc=0 OK 视频号已登录（明天无云）`** → `LOGIN_RECOVERED`；本会话 15:13 / 16:17 复核 `preflight_sph.py` 均 OK；`platform-keepalive.log` 14:40 sph OK | `state/sph-login-recover.log`；`state/platform-keepalive.log` |
| 补发 slot1 `20261217-news-seniorcycle` | slot1=ok | ✅ sph **13:38:32** API 直发（clipKey `15079370742046788771`）；FINALIZE 13:38:56 → Pi id101 `published` `[sph,douyin,xhs]`，`published_at` 已恢复首发 **08:31:59** | `state/publish-channels.log`；`logs/publish-all-2026-12-18-slot1.log`；GET `/api/company?day=2026-12-18` |
| 补发 slot2 `20261217-insight-cc-hotpot` | slot2=ok | ✅ sph **13:39:58** API 直发（clipKey `15079371575143697633`）；FINALIZE 13:41:03 → Pi id102 `published` `[sph,douyin,xhs]`，`published_at` 已恢复首发 **08:33:32** | 同上；`logs/publish-all-2026-12-18-slot2.log` |
| 看守收尾 | （未提） | ✅ `REPUBLISH_RESULT slot1=ok,slot2=ok`；13:41:03 `LOCK expired`，看守退出；旧看守 5512（13:24 起）收工 | `state/sph-login-recover.log`；`state/locks/sph-login-owner.lock`（mtime 13:41） |
| 补发中间态 GAP | （未提） | 13:38:33 / 13:39:59 两封「补发成功」邮件里的 GAP（缺视频号 / 缺抖音小红书）是中间态：`publish_sph_api` 先把 platforms 覆写 `[sph]`，FINALIZE 才 merge 三平台；终态已齐 | 同上；`verify_platforms` 15:57 / 16:14 |
| 队列 | （未提） | ✅ slot1 `published`@13:38:32、slot2 `published`@13:39:58（note 已由 `a4b89e9e` 追加闭环）；slot3 另案 15:48:15 已发（见 §二） | `content/queue/2026-12-18.json` |
| 缺档账 | （未提） | ✅ `state/sph-missing.md` 待补 **0 条**（16:10 由 `a4b89e9e` 回填：SC/CC 移入「已补」） | `state/sph-missing.md` |
| 三平台齐 | （未提） | ✅ `verify_platforms.py --day 2026-12-18 --no-email` → 已发布 3 / 未齐 0 = **ALL_OK**（15:57 本会话；16:14/16:34 复核） | 命令输出 |
| 后台条数 | （未提） | ✅ `audit_backend_count.py --day 2026-12-18 --no-email` → 后台 3 = 中台 3 / 配对 3 / 重复 0 → **equal=true**（16:14:26；16:34 复核） | `state/audits/2026-12-18-backend-count.json` |

- Pi id101/102 的 `published_at` 曾被补发覆写为 13:38:32 / 13:39:58；`a4b89e9e` 于 15:55:56 PATCH 恢复为首发 08:31:59 / 08:33:32，并写三平台时间线 + 300333 降级事实（本会话 16:15 复核一致）。**这一步保证 20:35 `check_12h.py --recent 14` 能选中这两条**（age≈12.05h / 12.02h）；但注意 `views_12h_snapshot.py` 按 ledger channels 时间（13:38:32 / 13:39:58）算窗口，20:35（6.9h）/00:35（10.9h）/06:10（16.5h）三档均不命中 → 20:00/20:35 值班需显式 `check_12h.py --slugs 20261217-news-seniorcycle,20261217-insight-cc-hotpot` 判点（同 `a4b89e9e` 审计 §5.2）。

## 二、12:30 档 slot3 `20261216-c27-dogtable-3shot` 迟发 → 15:48 三平台补发（本会话执行）

**事实**
- 12:30 定时任务（`schedule-48461f8f`）计划 12:30，**13:01:43 才投递**（`state/audit/2026-12-15-schedule-delay.json` 口径：`daily publish-12:30` delay 31.7min），时值 DSH 重启风暴（10:50:14–13:03:04，`2026-12-18-1045-restart-postmortem.md`）末段；投递时视频号仍失效（13:37:03 才恢复）。
- 结果：slot3 **0 平台发布**——`logs/` 无 `publish-20261218-1230-slot3*`、无 `state/locks/publish-2026-12-18-slot3.lock`；queue 一直 `ready`；ledger 无行；中台无行。心跳 12:47:23 / 13:49:01 / 14:49:56 三次《12:30 档 slot3 应发未发》。
- 定性：**12:30 发布会话未执行任何发布动作**（非闸门拒绝、非发布失败）；与 12:30 投递被重启风暴打断/延迟、以及投递时视频号登录失效叠加有关。具体 session 侧中断证据由独立复核 `recovery-verifier` 落 `state/audit/2026-12-18-1545-recovery-independent-verify.md`；发布任务与 DSH 宿主稳定性由开发部/IT 复盘。

**处置（本会话 15:40–15:49）**
- 15:40 起 `python3 scripts/daily_publish.py --slot 3`（未用 `--force`；2h 闸锚点只看 08:30/12:30/18:00±10min，13:38/13:39 补发不作锚 → 正常放行；`--precheck` 3 可发/0 坏）→ `QC_OK`、`AUTO_SHRINK`、`GATE PASS OK`。
- 结果：**sph 15:48:16** API 直发（clipKey `15079436065153420481`）；**dy 15:48:52**；**xhs 15:49:18**；`logs/publish-20261218-1540-slot3.log`。
- 终态：queue slot3 `published` @15:48:15；ledger 3 行 success（channels 15:48:16 / douyin 15:48:52 / xhs 15:49:18）；Pi id103 `published` `[sph,douyin,xhs]` `published_at=15:48:15`；`verify_platforms` = 3 条/未齐 0 ALL_OK；`audit_backend_count` = 后台 3 = 中台 3 / 配对 3 / 重复 0（无重复发布）。
- 12h 时点：**12-19 03:48**（sph 首发 15:48:16）；本会话 16:20 PATCH Pi id103 `note` = 三平台时间线 + 迟发说明 + 12h 时点。

## 三、补采（05:00 失败缺口）

- 12-18 05:00 全平台采集：**channels exit=2**（视频号登录失效，300333）、**xhs exit=2**（列表 0 张卡片，疑似未登录/页面变化）；douyin/youtube 成功。数据滞留：channels 停 12-17 15:33，xhs 停 12-17 05:01（`video-stats/logs/collect-2026-12-18.log`；Pi runs #238/#240 note）。
- 13:02 定时补采 channels 仍 exit=2（未恢复）。
- **channels 已补**：15:31–15:35 定时「视频号补采（当日封账）」成功（119 条 / 199,775 播放；Pi run #242，`updated_at=15:35:28`）；16:28–16:32 `collect-backfill` 复核重跑成功（**119 条 / 119 with_id / 199,672 播放**；exit 0；Pi run **#243** `run_at=16:32:44Z`、`note=null`；`/api/overview` channels `updated_at=16:32:31Z`）。
- **xhs / collect_retry（明细、留存、粉丝）**：由 `collect-backfill` 进行中，结果见 `state/audit/2026-12-18-1545-collect-backfill.md`。若无 xhs 登录态，22:00 复盘须按口径写「xhs 数据截至 12-17 05:01」并不得据此做条间结论。
- 影响：channels 已新鲜，21:30 经营汇报/22:00 复盘可读当日数据；12-18 两条新片（SC/CC）views 待 21:50 补采刷新（新片回读 0 属正常）。

## 四、18:00 批准备（slot4 c25 + slot5 v15）

- 队列：slot4 `20261216-c25-orange-3shot`、slot5 `20261218-dance-rabbit-mei-v15` 均 `ready`；15:38 `--precheck` = 3 可发 / 0 坏（含 slot3/4/5）；`preflight_sph.py` 16:17 OK。
- 定时任务（`schedule_list` 16:32 实查，均 active）：`每日发布-18:00（MV+跳舞同批）`（schedule-4b124d61，target session-83f6f16c）、`发布前登录自检（17:30）`、`队列预检（17:50）`、`三平台齐发核对（18:40）`。
- 风险：
  1. **DSH 内存高位**：pid 87118（13:03:15 起，`--max-old-space-size=4096`）RSS 15:37–16:39 在 3.5–3.85GB 摆动，15:07/15:37/16:08/16:39 多次 urgent；18:00 前若受控重启须按 `2026-12-18-restart-inflight-checklist.md`，唯一执行人 `launchctl kickstart -k`（严禁 submit），并避开 17:30–18:45 发布链；重启后核 preflight/18:00 armed。若 17:45 前未重启且 RSS 继续冲高，OOM 会重演今日「12:30 未发」。
  2. **告警通道降级**：Gmail 日额度耗尽（550 5.4.5），邮件/兜底不可用；飞书高负载时时点性 502；18:00 失败需靠飞书+日志+心跳 `publish-missed`（到点+10min）兜底。
  3. 12h 快照窗口问题见 §一；20:00/20:35 值班需显式判 SC/CC。
- 本会话不代发 18:00；发布由 schedule-4b124d61 的 session-83f6f16c 执行。

## 五、本会话动过 / 没动过

- 动过：`python3 scripts/daily_publish.py --slot 3`（15:40–15:49，发布 slot3 三平台）；`logs/publish-20261218-1540-slot3.log`；Pi id103 `note` PATCH（16:20）；本审计；`state/alerts.log`、`state/login-health.log` 闭环行；`state/audits/2026-12-18-backend-count.json` 复核重跑（16:14/16:34）。
- 没动：脚本/配置/定时任务/`company/`/`decisions.md`；未重发 slot1/2 的 dy/xhs；未改 queue/ledger 的 slot1/2；未改 `sph-missing`（`a4b89e9e` 已改）；未重启 DSH/看守；未出码/扫码。

## 六、遗留 / 下一步

1. **xhs 数据补采 + collect_retry**：看 `state/audit/2026-12-18-1545-collect-backfill.md`；若 xhs 登录失效，交 05:00 采集/值班并让 22:00 复盘注明年数据时效。
2. **12:30 发布会话（session-31dd110f）中断根因**：交开发部/IT 查 13:01–13:03 重启窗口内该会话日志；补「发布任务执行结果确认」兜底（本次靠心跳 12:47 才发现，补发滞后 3h18m）。
3. **18:00 批**：17:30 preflight / 17:50 precheck / 18:00 发布 / 18:40 verify 按表；DSH 受控重启由 IT/CFO 定（唯一执行人）。
4. **12h 判点**：20:35 对 SC/CC 显式 `check_12h.py --slugs ...`；slot3 12h=12-19 03:48。
5. 21:30 经营汇报读 `state/audits/2026-12-18-backend-count.json` 应报「是（3=3）」；sph-missing 待补 0。

done: 核验 13:37 恢复 + slot1/2 补发终态（三平台齐、Pi 101/102 首发时间已恢复）；发布迟到的 12:30 slot3（15:48–15:49 三平台，queue/ledger/Pi/verify/audit 全过，无重复）；复核 channels 补采 119/199,672（Pi run #243）；写本审计 + alerts/login-health 闭环。
open: xhs 补采与 collect_retry（collect-backfill 进行中）；12:30 发布会话中断根因；DSH RSS 高位下 18:00 批风险；12h 快照窗口需显式判点。
next: 17:30/17:50/18:00/18:40 按时段核登录/队列/发布/齐发；collect-backfill 补 xhs+明细；20:00/20:35 显式 check_12h SC/CC。
