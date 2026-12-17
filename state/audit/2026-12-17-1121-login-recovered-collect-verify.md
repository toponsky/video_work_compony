# 2026-12-17 视频号登录恢复 · 补发终态 / 补采 / 核对闭环（11:21 UTC）

- 触发：10:58:42 邮件《【视频翻拍公司】视频号登录已恢复》「扫码成功，补发结果：slot1=ok,slot2=ok」（鸣总转发到 IM）。
- 闭环 owner：登录恢复通知轮 `session-577bff29`（IM）；slot 核验留痕：`session-2369b26a`（slot1）、`session-5b1d9ae6`（slot2）。
- 原则：不信邮件结论，逐条对 `sph-login-recover.log` / ledger / 队列 / 中台 API / 采集库 / 审计 JSON 复盘。本文件写于 11:21，后续 12:00/15:30 补采会再刷新数字。

## 一、逐条复核

| 项 | 邮件说法 | 实测 | 证据 |
|---|---|---|---|
| 扫码登录恢复 | 扫码成功 | ✅ 10:55:44 页面跳离登录页 → 10:55:51 `preflight rc=0 OK 视频号已登录（明天无云）`；11:03 复核 `preflight rc=0` | `state/sph-login-recover.log`；`state/login-health.log` |
| 补发 slot1 RPPI | slot1=ok | ✅ sph 10:57:28 成功（API，clipKey 15078564833479953621）；FINALIZE 10:57:34 → 中台 id97 `published` `[sph,douyin,xhs]` | `state/publish-channels.log`；`state/publish-ledger.json`；`content/queue/2026-12-17.json` |
| 补发 slot2 wrapfilm | slot2=ok | ✅ sph 10:58:36 成功（API，clipKey 15078565586956782793）；FINALIZE 10:58:42 → 中台 id98 `published` `[sph,douyin,xhs]` | 同上 |
| 看守收尾 | （未提） | ✅ `REPUBLISH_RESULT slot1=ok,slot2=ok`；`LOCK expired` 10:58:42；看守 pid 33788 退出，无残留进程 | `state/sph-login-recover.log`；`state/locks/sph-login-owner.lock` |
| 三平台齐发 | （未提） | ✅ `verify_platforms.py --day 2026-12-17 --no-email`：已发布 2 条 / 未齐 0 条 → **ALL_OK**（rc=0） | 11:19 运行 |
| 后台条数 | （未提） | ✅ 重跑 `audit_backend_count.py --day 2026-12-17`：后台 2 / 中台 2 / 配对 2 / 重复 0 → **equal=true**（checked_at 11:19:53Z） | `state/audits/2026-12-17-backend-count.json` |
| 缺档账 | （未提） | ✅ `state/sph-missing.md` 待补 0 条；12-17 两条已移入「已补」（11:08 回填，slot2 轮/slot1 轮） | `state/sph-missing.md` |
| 队列 | （未提） | ✅ slot1 `published` 10:57:27；slot2 `published` 10:58:36；slot3 c23 / slot4 c24 ready，slot5 deferred | `content/queue/2026-12-17.json` |

> 说明：10:57:28 / 10:58:37 两封「补发成功」邮件里的「GAP 缺视频号 / 缺抖音小红书」是补发过程的**中间态**（`publish_sph_api` 先把 platforms 覆写为 `[sph]`，约 6s 后 FINALIZE 才 merge 三平台）；终态已齐，11:01 后中台 id97/98 均 `[sph,douyin,xhs]`。

## 二、补采（05:00 视频号缺口 + 当日新片）

按 `state/audit/2026-12-17-0915-collect-gap-audit.md` §4 的扫描后补采序执行（等看守退出、补发 finalize 后才跑，避免 ego 空间争用）：

| 时间 | 命令 | 结果 |
|---|---|---|
| 11:04:13 | `collect_retry.py --days 7` | 第 1 次 `EGO_ERROR`（ego nodejs exit 1，采集中抖动，非登录问题）→ 90s 后第 2 次成功：**followers 59 / videos_new 4 / metrics 38 / curves 38**；`/tmp/sph_stats.json` 已写；`sync_company updated 79`；电费 +0.825（5 条）；内部 gap check 见下；rc=0 |
| 11:09:22 | `collect_video_stats.sh channels`（第 1 次） | ❌ 翻到 page 5 报 `no-shadow`（微前端抖动，非登录失效）：采到 79/118 条未走完 6 页 → **不覆盖已有数据**（channels.json 仍 115 / 12-16 15:33），`channels exit=1`。采集器按失败通知发了 1 封失败邮件（标题「视频数据中台：channels：采集脚本出错（exit 1）」；飞书 503 → email+macos）。**→ 11:15 重试已成功，这封失败邮件按瞬时抖动读，非登录失效** |
| 11:15:00 | `collect_video_stats.sh channels`（第 2 次，隔 ~90s） | ✅ 6 页全走完：**118 条 / with_id 118 / total_views 186,872**，`channels exit=0`；导入+同步 Pi 成功；`sync_company updated 79`，`UNMATCHED_WARN 1`=day15-b8-drama（历史已知；见 `state/sync-company-unmatched.log` 11:19:10）；补采轮 `VIDEOSTATS_DIGEST=0` 不发日报（静默）；rc=0 |

**数据新鲜度（成功判据）**

| 对象 | 实测 | 证据 |
|---|---|---|
| `data/channels.json` | 118 条 / 186,872 播放 / 238 赞 / 18 评；`updated_at=2026-12-17T11:18:40.389Z`，mtime 11:18 | `~/Documents/deepseek-harness/default-workspace/video-stats/data/channels.json` |
| Pi `/api/runs` 最新 channels | #235 `run_at=2026-12-17T11:19:01.603Z`、`data_updated_at=11:18:40.389Z`、videos 118、views 186,872、**note=null**（前一条 #234 是 11:12 失败轮：115 条旧数 +「数据文件 1178 分钟未更新」） | `GET /api/runs` |
| Pi `/api/overview` | channels `updated_at=2026-12-17T11:18:40.389Z`，videos 118；douyin 05:01 / xhs 05:01 / youtube 05:01 | `GET /api/overview` |
| Pi `/api/channel-stats?days=1` | 出现 12-17 两条（RPPI、wrapfilm），**slug 已回填、has_curve=1**；views=0（新片，见下）；c29=1,098、c19=1,485、sweater=406、sppi=618 | `GET /api/channel-stats?days=1` |
| `/api/company` 12-17 | id97 RPPI `published` `[sph,douyin,xhs]` views=0、video_id 已写；id98 wrapfilm `published` `[sph,douyin,xhs]` views=0、video_id 已写；12-16 四条 views 已刷新（c29 0→1,098、c19 1,485、sweater 406、sppi 618） | `GET /api/company` 11:21 |

- 12-17 两条新片 views=0：视频号列表回读即 0（10:57/10:58 才补发，距采集 ~20 分钟）；**待 12:00 / 15:30 / 21:50 补采刷新**，不是漏采/错配（`has_curve=1`、`video_id`、slug 都在）。
- `day15-b8-drama` 无匹配是历史已知项（`state/qc-audit.md`、`state/sync-company-unmatched.log`），本轮非新增。

## 三、对账结果

- `sph_gap_check.py --stats /tmp/sph_stats.json`（11:19）：近 7 天（12-10 11:06 → 12-17 11:06）**平台 38 / 中台 35（同窗口逐条）｜重复 3｜中台漏 0｜未登记 0**，rc=2（因 3 条重复）。
  - 3 条 DUP 均为 **12-13 旧账**（kettle 08:34:49、c17 20:08:56/22:03、v10 23:10:06/22:05），与 09:15 采集审计预期一致；**无新增重复、无漏登**。
  - 11:07:01 `alerts.log` 的 `normal 视频号与中台条数不一致` 就是这次 gap check 发的，属**已知 12-13 旧 DUP**，非本轮问题。
- `verify_platforms.py --day 2026-12-17 --no-email`（11:19）：2 条已发布 / 三平台未齐 0 → **ALL_OK**，rc=0。
- `audit_backend_count.py --day 2026-12-17 --no-email`（11:19:53）：后台 2 / 中台 2 / 配对 2 / 重复 0 → **OK 后台=中台 且无重复**，rc=0；JSON `equal=true`（`unmatched_backend=[]`）。
  - 注：11:08 那次 audit 曾把 RPPI 列为 `unmatched_backend`（后台短标题「爱尔兰房价涨4.4% 中位40万」vs 中台长标题），11:19 重跑已配平 2=2；口径以 JSON 为准。

## 四、遗留/注意（不阻塞）

1. **11:09 失败邮件**：`视频数据中台：channels：采集脚本出错（exit 1）` 是 page5 `no-shadow` 微前端抖动，**11:15 重试已成功**（118/186,872 已入库并同步 Pi）；不需扫码、不需人工处理。补采成功按设计不发完成邮件，若鸣总只看到失败邮件，以本文件为准。
2. **12-17 两条 views 仍 0**：新片回读为 0，等 12:00/15:30/21:50 补采刷新；12:30 复盘如仍为 0，按「新片 <1h 无播放数据」口径处理，不要判漏采。
3. **12h 判点旧缺口不可回补**：c19（00:39–00:46）、c29（06:13）12h 点当时 UNVERIFIED_SPH_DOWN；c19 T+24h（12-17 12:31）与 c29 可复核（`check_12h.py` / 12:31 后窗口）。
4. **05:00 日报**仍含视频号旧数（已注明沿用旧数据）；如需更正可 `node scripts/digest.mjs --force`（会再发一封），本轮**未**重发。
5. **12:30 c23、18:00 c24**：登录已恢复，按正常三平台发布（不再降级 partial）；12:00 定时补采/preflight 会再刷一遍数据（12-17 数据已新鲜 11:18，不会过期）。
6. 12:13 `sync_company` 的 `UNMATCHED_WARN day15-b8-drama` = 历史已知，忽略。

## 五、本会话动过什么 / 没动什么

- 动过：`collect_retry --days 7`（写 `/tmp/sph_stats.json`、采集库/Pi、`data/sync-company` 相关、`state/sync-company-unmatched.log`）；`collect_video_stats.sh channels` ×2（成功那次更新 `data/channels.json`、导入 Pi、`sync_company`）；`audit_backend_count.py --day 2026-12-17`（重写 `state/audits/2026-12-17-backend-count.json`）；本审计文件；`state/alerts.log`、`state/login-health.log` 闭环留痕。
- 没动：队列、ledger、中台代码/发布行、定时任务、看守、`company/`、sph-missing（由 slot 轮回填）。
- 与并发会话约定：采集/verify/audit 由本轮统一执行；slot1 轮（2369b26a）做 Pi 行 97 元数据 + sph-missing + 审计留痕，slot2 轮（5b1d9ae6）做行 98/queue 核对；11:08 曾见一轮 audit 并发，11:19 本轮重跑已覆盖为最新。

## 六、补记（11:27 复核）

- 中台 id97/id98 的 `published_at` 已恢复为首发时间（RPPI 08:31:22 / wrapfilm 08:33:23；补发时曾写成 10:57:27 / 10:58:36），`note` 均写明三平台时间线；11:27 GET `/api/company` 复核两行均 `published`、`[sph,douyin,xhs]`、video_id 在、views=0（新片）。slot1 轮（2369b26a）办行 97 + sph-missing；slot2 轮（5b1d9ae6）办行 98（11:24:45 PATCH 200，写 `state/audit/2026-12-17-1128-slot2-wrapfilm-republish-success.md`）；sph-missing 待补 0。
- 并发口径澄清：11:00–11:01 的 `verify_platforms` / `audit_backend_count` 是 slot2 轮在分工消息到达前跑的（11:01:48 的 audit JSON 即它写的）；本轮 11:19 重跑已覆盖为最新（checked_at 11:19:53Z），两轮结果一致，无冲突。slot2 轮 11:09–11:16 未跑 collect_*/sync_company。

done: 核验补发终态 + 补采 05:00 缺口（118/186,872）+ verify ALL_OK + audit 2=2 equal + gap 38/35（3 旧 DUP）+ 写本审计 + alerts/login-health 闭环。
open: 12-17 两条 views=0 待 12:00/15:30/21:50 补采刷新；c19/c29 T+24h 复核；12:30 c23、18:00 c24 正常三平台发布。
next: 12:30 复盘读取已刷新数据；21:30 汇报读 `audits/2026-12-17-backend-count.json` 应报「是」。
