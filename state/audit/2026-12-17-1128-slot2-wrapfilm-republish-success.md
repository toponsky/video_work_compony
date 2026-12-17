# 2026-12-17 11:28 slot2 视频号补发成功告警处置（lead，session-5b1d9ae6）

> 告警邮件：`Subject: 【视频翻拍公司】视频号补发 slot=2 20261213-insight-wrapfilm 成功`（10:58:37 入站）。
> 邮件正文：`RESULT sph OK (API)`、`SUMMARY ok=['sph'] failed=[]`、`VERIFY 2026-12-17 已发布 2 条，三平台未齐 1 条`、`VERIFY GAP 20261213-insight-wrapfilm: 缺 抖音/小红书`。
> 定位：**该 GAP 是补发过程中的中间态（约 5 秒），不是缺发/回退**；终态三平台齐（见 §1、§2）。同事件另有 slot1 轮 `session-2369b26a`（行 97）与登录恢复轮 `session-577bff29`（采集/verify/audit）；本会话（slot2 轮）只做 slot2 记录。

## 1. 结论

1. **恢复与补发**：10:55:44 扫码成功 → 10:55:51 `LOGIN_RECOVERED` → 看守 pid 33788 自动补发；slot2 `20261213-insight-wrapfilm` **sph 10:58:36 成功**（API；clipKey `15078565586956782793`；`RESULT sph OK` 10:58:37；`FINALIZE 10:58:42 platforms=['sph','douyin','xhs'] status=published ok=True`）；`REPUBLISH_RESULT slot1=ok,slot2=ok`、`LOCK expired`（看守结束）。
2. **邮件 GAP 的成因**：`publish_sph_api` 对中台行做整行 upsert，先把 `platforms` 覆盖为 `['sph']`、`published_at` 写成补发时刻、`note` 写成「publish_sph_api 直发」；而 `publish_all.py` 内置 `verify_platforms` 在 `finalize_pi` **之前**执行（10:58:37），所以读到中间态 `['sph']` → 报「缺 抖音/小红书」；约 5 秒后 `finalize_pi`（10:58:42）才 merge 回三平台并置 `published`。**dy 08:33:23 / xhs 08:33:59 首发成功、从未失败，也未重发**（ledger 无重复行）。
3. **终态（11:00–11:27 实测）**：`verify_platforms --day 2026-12-17 --no-email` → 已发布 2 条 / 三平台未齐 0 → **ALL_OK**（rc=0）；`audit_backend_count --day 2026-12-17` → 后台 2 / 中台 2 / 配对 2 / 重复 0 → **equal=true**；中台 id98 `published` `[sph,douyin,xhs]`；queue slot2 `published`；`sph-missing.md` 待补 **0**。
4. **恢复行 98 元数据（11:24:45 PATCH，HTTP 200）**：`published_at` 10:58:36 → **2026-12-17T08:33:23+00:00**（首发 dy；xhs 08:33:59）+ `note` 三平台时间线（保留 300342 降级→补发事实）。**必要性**：20:35 定时《12h 判点：12-17 四条》的 `check_12h.py --recent 14` 按中台 `published_at` 选 12≤age≤14h 条目；若不恢复，wrapfilm 20:35 时 age 仅 9.6h 会被跳过；恢复后 age≈12.0h 可入选（与 slot1 行 97 同口径）。
5. **无重复发布**：12-17 ledger 共 6 行全 success（dy×2 / xhs×2 于 08:31–08:33；channels×2 于 10:57:28 / 10:58:36）；补发只走 `--platforms sph`，未重发 dy/xhs。

## 2. 证据

| 项 | 实测 |
|---|---|
| 恢复/补发 | `state/sph-login-recover.log`：10:55:51 LOGIN_RECOVERED；10:58:37 SLOT2 PUBLISH rc=0；10:58:42 FINALIZE 20261213-insight-wrapfilm platforms=['sph','douyin','xhs'] status=published ok=True；10:58:42 REPUBLISH_RESULT slot1=ok,slot2=ok；LOCK expired |
| 发布日志 | `logs/publish-all-2026-12-17-slot2.log`：10:57:47 RUN sph (API)；10:58:37 RESULT sph OK (API)；VERIFY 的 GAP 即中间态输出 |
| 渠道日志 | `state/publish-channels.log`：wrapfilm douyin 08:33:23 / xhs 08:33:59 / channels 10:58:36（api clipKey `15078565586956782793`） |
| ledger | `state/publish-ledger.json` 12-17：wrapfilm 3 行（douyin 08:33:23、xhs 08:33:59、channels 10:58:36）；rppi 3 行（08:31:22 / 08:31:57 / 10:57:28）；均 success，无重复 |
| 中台 `/api/company` | id98 wrapfilm：`published`、`[sph,douyin,xhs]`、`published_at=2026-12-17T08:33:23+00:00`、`updated_at=11:24:45`、`video_id=UzFfBgAAxNWTWAYuGS7FkszT4DCa2iDhrh5qr5LKouC1bU5wrw`；id97 rppi 同口径 `08:31:22` |
| queue | `content/queue/2026-12-17.json` slot2 `published` 10:58:36，note 追加「10:58:36 视频号补发成功…首发 dy 08:33:23 / xhs 08:33:59」；slot3 c23 12:30 / slot4 c24 18:00 `ready`，slot5 deferred |
| 缺档账 | `state/sph-missing.md` 待补 0；12-17 两条在「已补」区（行 98 复核：中台三平台齐 / ledger channels success / queue published） |
| verify | 本会话 11:00 `verify_platforms.py --day 2026-12-17 --no-email`：`ALL_OK 三平台齐`，EXIT 0；11:19 登录恢复轮复核同 |
| 后台条数 | 本会话 11:01 `audit_backend_count.py --day 2026-12-17`：`后台 2 条 / 中台 2 条 / 配对 2 / 重复 0`；11:19:53 登录恢复轮重跑 `equal=true`（`state/audits/2026-12-17-backend-count.json`） |
| 登录 | `preflight_sph.py` 11:00 `OK 视频号已登录（明天无云）`；11:24 复核仍 OK |
| 采集（owner 577bff29） | 11:15 channels 重试成功 118 条 / 186,872 播放；11:04 `collect_retry --days 7` 成功；12-17 两条 `views=0`（新片回读为 0，待 12:00/15:30/21:50 补采刷新，`video_id`/slug/curve 均在） |

## 3. 本会话动作

- **做过**：只读核验（ledger/queue/中台/verify/audit_backend_count/preflight，11:00–11:01）；**PATCH 中台 id98** `published_at=08:33:23` + `note`（11:24:45，HTTP 200）；写本审计；追加 `state/alerts.log`、`state/login-health.log` 闭环留痕。
- **未做**：未编辑 `state/sph-missing.md`（按分工由 577bff29 统一改，已核其终态）；未再跑 `collect_retry` / `collect_video_stats.sh` / `sync_company`（577bff29 统一执行）；未重发/重复 publish；未改脚本、定时任务、ledger、看守、slot1 行 97。
- 说明：本会话 11:00–11:01 曾先跑过 `verify_platforms --no-email` 与 `audit_backend_count`（只读，结果 ALL_OK / 2=2），早于 11:01–11:02 到达的分工消息；未运行任何采集/同步命令，无并发写冲突。

## 4. 分工与交接（同一事件 3 个并行会话）

| 会话 | 负责 | 状态 |
|---|---|---|
| `session-2369b26a`（slot1 轮） | 行 97 元数据恢复、队列 note、sph-missing、slot1 审计 `state/audit/2026-12-17-1115-slot1-republish-success.md` | 已完成 |
| `session-5b1d9ae6`（本会话，slot2 轮） | 行 98 元数据恢复、slot2 核对、本审计、alerts/login-health 留痕 | 已完成（11:24 PATCH 200） |
| `session-577bff29`（登录恢复轮） | 补采（collect_retry / channels）、sph_gap_check、sync、verify、audit_backend_count；审计 `state/audit/2026-12-17-1121-login-recovered-collect-verify.md` | 已完成（11:15/11:19 成功） |

- 交接边界：后续如需再核 12-17 三平台齐，直接看 `verify_platforms --day 2026-12-17`（应 ALL_OK）与中台 id97/98；采集数字以 577bff29 审计为准。

## 5. 遗留 / 下一步（不阻塞本邮件闭环）

1. **12:30 c23 `20261216-c23-sausage-3shot` / 18:00 c24 `20261216-c24-quilt-3shot`**：登录已恢复，按正常三平台发布（不再降级 partial）；12:00 定时补采/preflight 会再刷一遍。
2. **12-17 两条 views=0**：新片回读为 0，待 12:00/15:30/21:50 补采刷新；12:30 复盘仍 0 时按「新片 <1h 无播放数据」口径，不判漏采。
3. **20:35 12h 判点**：行 97/98 的 `published_at` 已恢复首发（08:31:22 / 08:33:23），20:35 时 age≈12.1h / 12.0h，均可入选；`views_12h_snapshot` 的 channels 首发按 ledger 10:57/10:58 计，两条将在 00:35 档落入 11.5–14h 窗口。
4. **流程改进建议（留待例会，本会话未改脚本）**：① `publish_sph_api` 对已存在行改为 merge `platforms` 并保留首发 `published_at`/`note`（或补发路径先 GET 再 merge，避免整行 upsert 覆盖）；② `publish_all` 的 VERIFY/成功告警放到 `finalize_pi` 之后，避免「缺 抖音/小红书」假 GAP 再唤起并行会话；③ 同一事件按事件归并单一 owner（本次 3 会话 + 4 封同主题邮件）。

## 6. 本会话边界

- 写：中台 id98（PATCH 200）、本审计、`state/alerts.log`、`state/login-health.log` 留痕。
- 未写：`state/sph-missing.md`、`content/queue/2026-12-17.json`（已由 slot1/登录恢复轮按分工更新）、脚本、定时任务、ledger、看守。
- 证据文件：`logs/publish-all-2026-12-17-slot1.log`、`logs/publish-all-2026-12-17-slot2.log`、`state/publish-channels.log`、`state/publish-ledger.json`、`state/sph-login-recover.log`、`state/locks/sph-login-owner.lock`、`state/audits/2026-12-17-backend-count.json`。

done: 核验 slot2 补发终态（sph 10:58:36、三平台齐、无重发）+ 定位 GAP=中间态 + PATCH 行 98 元数据（published_at 08:33:23/note）+ 写本审计 + alerts/login-health 留痕。
open: 12-17 两条 views=0 待补采刷新；12:30 c23 / 18:00 c24 待发；20:35 12h 判点待跑。
next: 12:30 发布班按正常三平台发 c23（登录 OK，不再降级）；20:35 `check_12h.py --recent 14` 应能选入行 97/98；例会提「publish_sph_api 改 merge + finalize 先于 VERIFY/告警」。
