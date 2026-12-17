# 2026-12-17 11:15 slot1 视频号补发成功告警处置（lead，session-2369b26a）

> 告警邮件：`Subject: 【视频翻拍公司】视频号补发 slot=1 20261217-news-rppi 成功`（10:57:28）。
> 邮件内 VERIFY：`PARTIAL 1 条=20261213-insight-wrapfilm`、`GAP 202613-insight-wrapfilm: 缺 视频号`、`GAP 20261217-news-rppi: 缺 抖音/小红书` —— **均为补发过程中间态，终态三平台齐**（见 §1-4、§2）。
> 分工（11:01 起）：本会话负责 slot1 记录（Pi 行 97、`sph-missing.md`、queue note、审计/留痕）；slot2 记录由 `session-5b1d9ae6`；采集/verify/audit 由 `session-577bff29`（10:58《视频号登录已恢复》轮）统一执行。

## 1. 结论

1. **扫码恢复**：10:55:44 页面跳离登录页 → 10:55:51 `preflight rc=0 OK 视频号已登录（明天无云）` → `LOGIN_RECOVERED 进入补发`（`state/sph-login-recover.log`）。
2. **看守自动补发两条**：slot1 `20261217-news-rppi` **sph 10:57:28** 成功；slot2 `20261213-insight-wrapfilm` **sph 10:58:36**（publish RESULT 10:58:37）成功；`REPUBLISH_RESULT slot1=ok,slot2=ok`；`LOCK expired（看守结束）`，pid 33788 退出。
3. **终态（11:00 实测）**：`state/publish-ledger.json` 12-17 共 6 行全 `success`（douyin/xhs 08:31–08:33，channels 10:57:28 / 10:58:36）；中台 id97、id98 均 `published`、`platforms=['sph','douyin','xhs']`；queue slot1/2 `published`；`state/sph-missing.md` 待补 2→**0**（两条移入「已补」）。
4. **邮件 GAP 是中间态，不是漏发/回退**：`publish_sph_api` 走 `POST /api/company` 整行 upsert，先把 platforms 覆盖为 `[sph]`、`published_at=补发时刻`、`note=publish_sph_api 直发`；`publish_all` 内的 VERIFY 在 `finalize_pi` 之前（10:57:28 / 10:58:37），约 6s 后 `finalize` 才 merge 回三平台（10:57:34 / 10:58:42）。仅补 sph，未重发 dy/xhs（ledger 无重复行）。
5. **已恢复被覆盖元数据**：行 97 PATCH `published_at=2026-12-17T08:31:22+00:00`（首发 dy 时间；xhs 08:31:57）+ note 三平台时间线（保留 300342 降级事实）；queue slot1/2 note 追加闭环。**必要性**：20:35《12h 判点：12-17 四条》用 `check_12h.py --recent 14`，按 Pi `published_at` 选 12–14h 条目；若保留 10:57，20:35 时 age 仅 9.6h → 会被漏选。行 98 同理由 slot2 轮恢复为 08:33:23。

## 2. 证据

| 项 | 实测 |
|---|---|
| 恢复/补发 | `state/sph-login-recover.log`：10:55:51 LOGIN_RECOVERED；10:57:28 SLOT1 PUBLISH rc=0；10:57:34 FINALIZE 20261217-news-rppi platforms=['sph','douyin','xhs'] status=published ok=True；10:58:37 SLOT2 PUBLISH rc=0；10:58:42 FINALIZE 20261213-insight-wrapfilm … ok=True；10:58:42 REPUBLISH_RESULT slot1=ok,slot2=ok |
| 发布日志 | `logs/publish-all-2026-12-17-slot1.log`：`RESULT sph OK (API)`、`SUMMARY ok=['sph'] failed=[]`；`…slot2.log`：同 |
| ledger | 12-17：`news-rppi` dy 08:31:22 / xhs 08:31:57 / channels 10:57:28；`wrapfilm` dy 08:33:23 / xhs 08:33:59 / channels 10:58:36（均 success） |
| 中台 `/api/company` | id97 `news-rppi`：`published`、`[sph,douyin,xhs]`、published_at 已恢复 08:31:22、note 三平台时间线（本会话）；id98 `wrapfilm`：`published`、`[sph,douyin,xhs]`、published_at 已恢复 08:33:23 + 同口径 note（slot2 轮，11:2x 实测生效） |
| 队列 | `content/queue/2026-12-17.json` slot1/2 `published`，note 追加「10:57:28 / 10:58:36 视频号补发成功…三平台齐」；slot3 c23 12:30 / slot4 c24 18:00 `ready`；slot5 deferred |
| 缺档账 | `state/sph-missing.md` 待补 0、已补区新增 2 行（含补发时间/复核）+ 11:07 闭环状态行 |
| 审计（owner 577bff29） | 11:06:57 `collect_retry` 完成（`/tmp/sph_stats.json`）；11:07 `SPH_GAP` 近 7 天 38/35、重复 3（12-13 旧 DUP，审计预期内）；11:08 `audit_backend_count`：backend 2 / central 2 / `equal=true` / duplicates 0（RPPI 短标题≠长标题列为 unmatched_backend，计数仍 2=2） |

## 3. 采集与收尾（owner 577bff29；本会话不并发跑）——已全部完成（11:21）

- **11:04 `collect_retry --days 7`**：第 1 次 ego 抖动 → 第 2 次成功（followers 59 / videos_new 4 / metrics 38 / curves 38；/tmp/sph_stats.json）；11:07 `SPH_GAP` 近 7 天 38/35、重复 3（12-13 旧 DUP，审计预期内）、中台漏 0。
- **11:09 `collect_video_stats.sh channels` 首轮失败**：翻到 page 5 报 `no-shadow`（ego 微前端抖动，非登录失效），79/118 条未走完 6 页 → 不覆盖旧数据（channels exit=1；采集器按失败通知发了 1 封邮件）；**11:15 重试成功：118 条 / 186,872 播放 / exit 0**；`data/channels.json` updated 11:18:40Z；Pi `/api/runs` #235 run_at 11:19:01Z、videos 118、note=null；`sync_company updated 79`。
- **核对**：`verify_platforms --day 2026-12-17 --no-email` = 已发布 2 / 未齐 0 **ALL_OK**（11:19、11:27 各一次）；`audit_backend_count --day 2026-12-17` = 后台 2 / 中台 2 / 配对 2 / 重复 0、`equal=true`、`unmatched=[]`（11:19:53，脚本 P-14 已改按 video_id 配对）。
- **新片 views=0 属正常**：10:57/10:58 才补发、距采集约 20 分钟，视频号回读即 0；`video_id`/slug/`has_curve=1` 均已对，待 12:00/15:30/21:50 补采刷新。
- 详见 `state/audit/2026-12-17-1121-login-recovered-collect-verify.md`、`state/audit/2026-12-17-1128-slot2-wrapfilm-republish-success.md`。

## 4. 后续影响

- 12:00 视频号补采（自动）；12:30 每日复盘（需新 channels 数）；12:40 三平台齐发核对；12:30 c23 / 18:00 c24 登录已恢复，按正常三平台发布（不再降级）。
- 20:35 12h 判点：行 97 恢复首发后可按 age≈12.1h 入选；行 98 需同样恢复 08:33:23；`views_12h_snapshot` 按 ledger channels 首发（10:57/10:58）计窗口，两条将在 00:35 档落入 11.5–14h 窗口（13.6h）。
- **建议（例会）**：① `publish_sph_api` 对已存在行改为 merge platforms、保留首发 `published_at`/`note`（或至少 `finalize` 先于 VERIFY/邮件）；② 补发成功告警在 finalize 后生成，避免「缺 抖音/小红书」假 GAP 再唤起并行会话；③ 同一事件已出现 3 个并行会话（slot1/slot2/登录恢复），建议按事件归并。

## 5. 本会话边界

- 写：Pi id97（`published_at`/`note`，PATCH 200）、`state/sph-missing.md`、`content/queue/2026-12-17.json` note、本审计、`state/alerts.log`、`state/login-health.log` 留痕。
- 未跑采集/`verify_platforms`/`audit_backend_count`（由 577bff29 统一）；未改脚本、定时任务、ledger、看守、slot2 行 98。
