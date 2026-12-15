# 2026-12-15 09:00 视频号看守到点未扫 → 09:00 后接续记录（session-9e9cdf91，09:00 告警轮）

> 触发：09:00 告警邮件《【视频翻拍公司】视频号仍未扫码登录》（看守到点仍未恢复，需人工扫码）。
> 关联：`state/runbook-2026-12-15-morning.md`、`state/audit/2026-12-15-0830-degrade-and-backfill.md`、`state/locks/sph-login-owner.lock`、`state/login-health.log`。

## 一、现场（09:00–09:12 实核）
- **09:00:21** 看守 pid 72567 到点仍未扫：`WATCH_RESULT=still_auth_fail`；`expire_lock()` 写 `closed_at/expires=09:00:21`；登录页 `sph-login-qr` 保持打开；无看守、无新 owner。
- **preflight**：09:03 / 09:08 / 09:11 均 `ERROR 自检接口返回 300342`。
- **08:30 批（已降级，三处一致）**：slot1 `20261215-news-gas`、slot2 `20261215-insight-whiteshoes` = `published_partial`；dy+xhs success（slot1 dy 08:31:55 / xhs 08:37:58；slot2 dy 08:34:25 / xhs 08:34:48）；**缺视频号**；`/api/company` id 88/89 `platforms=[douyin,xhs]`；ledger 无 `|channels`、无 failed 行；后台无 sph 条目。
- **05:00 采集**：仅视频号失败（`channels exit=3`，日志 `url=.../login.html` 未覆盖旧数据；属旧版「只看正文」误归因为 exit 3，现采集器已改 URL 优先 exit 2）；xhs 130 条 / douyin 87 条 / youtube 74 条 OK；05:10 `collect_retry --days 7` 3 次 NO_SESSION、exit=2（计划内窗口静默）。缺：视频号当日/7 日 metrics、留存曲线、粉丝（`/tmp/sph_stats.json` 停在 12-14 21:51；`data/channels.json` 停在 12-14 15:33）。
- **12:30/18:00 就绪**：queue slot3 `20261214-c21-snow` / slot4 `20261214-c22-scale88` / slot5 `20261215-dance-rabbit-mei-v14` 均 `ready`；12:15 复核、12:30/18:00 发布照 handoff（发布班）。
- **后台条数审计**：`state/audits/2026-12-14-backend-count.json` 主结果 21:55 equal=true（12-14 已核过）；05:33 追加 `.unavailable.json`；`state/audits/2026-12-15-backend-count.json` = unavailable（05:28 NO_SESSION）。恢复后需补核 12-14 与 12-15。

## 二、09:00 后接续动作（本会话 = 唯一 owner）
- **09:02:59** 重写 `state/locks/sph-login-owner.lock`：owner=`session-9e9cdf91-bc25-4e62-a26c-dd12f302668f`、`expires=2026-12-15T18:20:00+00:00`（原 12:20，09:05 续到 18:20 以覆盖 12:30+18:00）；`ego_sweep.login_recovery_active()` 读首个 `expires=` → 10:15/12:15/14:15/16:15/18:15 清扫均 keep `sph-login-qr`。旧 lock 备份 `state/locks/sph-login-owner.lock.bak-20261215-0904`。
- **出码/投递**：
  - 09:03:00 现截 085615 已过期 → 重载登录页(t=1797325380620) → 09:03:21 活码 `sph-qr-090321.png`（sha 6d620f41，纯黑 0.2244）→ 飞书（图 `om_x100b7d246825f4a4c3d95f0121` / 文 `om_x100b7d2469cdf4acc04b5711d6`）+ IM 登记。
  - 09:08:42 该码过期 → 重载(t=1797325722458) → **09:09:02 新活码 `~/.dsh/im/sph-qr-090902.png`（sha 56f0db95…，纯黑 0.2313，自检+目视）** → 飞书（图 `om_x100b7d24755a4c90c364057092` / 文 `om_x100b7d24757e6ca4c0863d3102`）+ IM 登记。**090321/090611/090726 作废**；09:11:53 复核 090902 仍 LIVE。
- **看守**：09:03:25 起 pid 79146（deadline 12:15）→ 09:05:06 停、起 **pid 79681**（`--deadline 2026-12-15T18:15 --publish-start 2026-12-15T08:30`，完整 ISO 避免 py3.11 裸时间 ValueError）；`state/sph-login-recover.pid`=79681；09:05:13 / 09:08:24 preflight 300342、url=login。
- **交接/通知**：12:30 发布班 31dd110f、08:30 发布班 8ae86b4b、协调员 bc3e0bf7、主管 9bed8730、dcc6e893（slot1 后核）、2ad29909（slot2 后核）、6c3a2ee5（三平台未齐告警轮）均已对齐：**唯一 owner=本会话；扫后看守自动补发；发布班/后核会话只做后核，不并发手动 publish_all**。

## 三、扫后自动链路（`scripts/sph_login_recover.py`）
1. `check_loop` 20s 轮询页面 / 180s preflight → 扫码后 `preflight rc=0` → `republish()`。
2. `load_day()` → 2026-12-15；`pending_slots` → 当前 slot1/2（12:30/18:00 若降级会一并纳入）；`sph_already` 查中台+ledger 防重。
3. 每槽 `publish_all.py --slot N --platforms sph --day 2026-12-15`（占 `state/locks/publish-2026-12-15-slotN.lock`）→ 成功写 queue `published` + 中台 upsert `[sph]` + ledger `|channels`；随后 `finalize_pi` GET-merge 补 dy/xhs → `[sph,douyin,xhs]` + `status=published`；`alert(normal, 视频号登录已恢复, 补发结果)`。
4. 风险（补发后必须人工核）：
   - queue note 残留「缺视频号…待补」；中台 note 被 `publish_sph_api 直发` 覆写；published_at 改为补发时刻（原 dy 时间仅 ledger 保留）。
   - `finalize_pi` GET/PATCH 失败只记日志不重试；POST 失败被吞 → 中台可能只剩 `[sph]` 或仍 partial。
   - 后台同标题查重对 news-gas 失效（短标题前 10 字不同）；`publish_all` 不占 slot 锁 → 其它会话并发手工 `--platforms sph` 可能双发（已要求勿并发）。
   - 补发失败不重试：sph API 失败回退浏览器未传 `--short`（slot1 title 含「？」「，」易被 UI 拒）。
   - `publish_all` 发前跑 `audit_backend_count --day 2026-12-15` → **会把 audits 覆写成补发前旧快照** → 补发后必须重跑。
   - `republish` 每槽只试一次，失败后仍发「已恢复」并 exit 0（靠 publish_all urgent 留痕）。

## 四、扫后必做后核（发布班/后核会话）
1. `python3 scripts/preflight_sph.py` → OK。
2. `state/publish-ledger.json`：slot1/2 各 `|channels` success。
3. queue slot1/2 `published`；`/api/company` id 88/89 `platforms` 含 sph+douyin+xhs、`status=published`（若缺 → 手工 GET-merge PATCH，勿覆盖 note 以外字段）。
4. `python3 scripts/verify_platforms.py --day 2026-12-15` → ALL_OK。
5. `python3 scripts/audit_backend_count.py --day 2026-12-15`（补发后重跑；后台条数=应发数、无同片重复；注意 news-gas 短标题/中台标题前 10 字不等会进 unmatched_backend，需人工看）。
6. 补采：`python3 scripts/collect_retry.py --days 7`（视频号 metrics/留存/粉丝）→ `bash scripts/collect_video_stats.sh channels`（列表/播放，静默）+ `sph_gap_check.py --stats /tmp/sph_stats.json`。
7. 补核后台条数：`python3 scripts/audit_backend_count.py --day 2026-12-14`（协调员主责）；12-15 在 18:00 发完且登录 OK 后再核（21:30 汇报读 audits）。
8. 若 12:15 仍 300342：12:30 批照降级分支（`daily_publish --slot 3` 自动 dy+xhs + published_partial + 中台行 + 飞书 + 日报）；18:00 同理。看守持续到 18:15，扫后自动补所有 partial。

## 五、open / 待办
- **等鸣总扫码**（090902，过期回「重发」；扫完回「扫好了」）。
- 扫后按第四节后核；补发后 `audits/2026-12-15` 必重跑。
- 12:15 复检 tee `logs/preflight-2026-12-15-1215.log`（主管/协调员，handoff）；17:45 同。
- 12-14 / 12-15 后台条数补核（12-14=协调员；12-15=补发后/18:00 后）。
- 若 18:15 仍未扫：看守到点 alert；20:00/21:40 双检照常；次日 05:00/08:00 仍将失败，需在 08:15 前扫。

## 六、09:15 更新（码刷新，owner 确认）
- 09:14:15 090902 过期（糊化）→ 09:06 三平台未齐告警轮 session-beaaae36 自愈重载(t=1797326056945) → 09:14:36 新活码 `~/.dsh/im/sph-qr-091436.png`（sha256 19777c1d…；sha1 f0571038…；纯黑 0.2224，自检+read_image 目视清晰）→ 09:15 飞书直投（图 om_x100b7d241e5fa0a0dfc0d34990 / 文 om_x100b7d241e65f4acc31b2da58f）+ IM 登记。
- owner 09:15:26 复核 **LIVE**（页面 t=1797326056945）；lock 已更新 `qr_served_file=091436`；**以 091436 为准，090902/090321/090611/090726 作废**；preflight 09:14:54 仍 300342；看守 79681 存活；lock expires 18:20。
- 口径提醒：sha 以 **sha256** 为准（本次 19777c1d…；f0571038… 是 sha1）。过期回「重发」→ 现截（过期自愈重载）并同步 owner。

## 七、09:25 更新（码刷新 + watch_pid 口径校正）
- 09:14:36 → 091436；09:19:10（beaaae36 重载 t=1797326330596）→ 091910；均约 5–6 分钟过期。
- **09:25:28 091910 已过期** → owner 重载登录页(t=1797326728828) → **09:25:48 新活码 `~/.dsh/im/sph-qr-092548.png`（sha256 caec59ef…，纯黑 0.2241，自检+read_image 清晰）** → 09:26 飞书直投（图 om_x100b7d2432dc58a8c47335eb2e / 文 om_x100b7d2432ea6080de12fa4221）+ present。**以 092548 为准**；091910/091835/091436/090902/090321/090611/090726 全部作废。
- 口径校正：`watch_pid` 实际为 **79146 于 09:03:25 起、79681 于 09:05:06 起**（lock 已改）；preflight 09:25 仍 300342；看守 79681（deadline 18:15）存活；lock expires 18:20。
- 观察：单张码有效期约 **5–6 分钟**；本次 09:00 后已连续 09:03/09:09/09:14/09:19/09:25 刷新。过期回「重发」即时现截即可。

## 八、09:45 更新（092548 过期 → 094332）
- 092548 约 09:31 到期；09:43:11 09:40 保活告警轮 session-c6399f92 现截发现过期 → 重载登录页(t=1797327792104) → **09:43:32 新活码 `~/.dsh/im/sph-qr-094332.png`（sha256 467f3a29…，纯黑 0.2242，自检+read_image 清晰）** → 09:44 飞书直投（图 om_x100b7d248ea8e0b4c13f5e4fe6 / 文 om_x100b7d248e4d1d04c1f3e311d1）+ IM 登记。
- owner 09:45:01 复核 LIVE（页面 t=1797327792104）；lock 已更新 `qr_served_file=094332`；以 094332 为准，092548 及更早全部作废；preflight 09:45 仍 300342；看守 79681 存活（deadline 18:15）；lock expires 18:20。

## 九、09:50 更新（094332 过期 → 095024）
- 09:50:05 094332 过期 → 重载登录页(t=1797328205306) → **09:50:24 新活码 `~/.dsh/im/sph-qr-095024.png`（sha256 5fea40ab…，纯黑 0.2319，自检+read_image 清晰）** → 飞书直投（图 om_x100b7d249989b4a0c36277eb0f / 文 om_x100b7d2499916cb0dc18a5d45c）+ present（c6399f92）。
- owner 已复核 LIVE、lock 已更新 `qr_served_file=095024`；以 095024 为准，094332/092548 及更早全部作废；preflight 仍 300342；看守 79681（deadline 18:15）存活；lock expires 18:20。

## 十、09:58 更新（095024 过期 → 095647）
- 09:56:26 095024 过期 → 重载登录页(t=1797328587829) → **09:56:47 新活码 `~/.dsh/im/sph-qr-095647.png`（sha256 21b102ee…，纯黑 0.2283，自检+read_image 清晰）** → 飞书直投（图 om_x100b7d24becfd8b8dfb7d30e35 / 文 om_x100b7d24bed420a8c04f6a7b53）+ IM 登记（09:55 保活告警轮 71b231ff）。
- owner 09:58:15 复核 LIVE（页面 t=1797328587829）；lock 已更新 `qr_served_file=095647`；以 095647 为准，095024 及更早全部作废；preflight 09:58 仍 300342；看守 79681（deadline 18:15）存活；lock expires 18:20。

## 十一、10:37–10:50 紧急窗口（鸣总站会要扫码；lead 临时接管 → owner 回归）
- 09:58 后无人刷新码：095647 过期后 content/sph-qr.png 停在旧码；10:37 站会审计 lead(session-2295eb31) 要求出码，owner 10:37:34 `--snap --fresh` 出 103734（sha256 4295d3df…，t=1797331034071）并飞书（图 om_x100b7d25c9bedca0dfcf530d40 / 文 om_x100b7d25c944fca4df1549d324）。
- 因 owner 未能在 60s 内更新 lock，**lead 10:44 临时接管**（lock owner=lead、expires 18:20、看守 79681 未动）：10:43:24 重载(t=1797331404916)→10:43:45 新活码 104345（sha256 4a091a4e…）投鸣总。
- owner 10:48 恢复在线：10:48:17 实核 104345 LIVE、preflight 300342；10:49:32 将 lock owner 改回 9e9cdf91；lead 10:49 确认停手、不抢码。10:49:33 104345 过期 → 重载(t=1797331775770) → **10:49:54 新活码 104955（sha256 bcab48755e1087a125070659ed143906530cb8e002a80b84fa863defe6d22531，~/.dsh/im/sph-qr-104955.png）** → 10:50 飞书直投 + 回 lead 路径/sha。
- **以 104955 为准**；104345/103734/095647 及更早全部作废；preflight 仍 300342；看守 79681（deadline 18:15）存活；lock expires 18:20。
- 教训：单张码约 5–6 分钟；owner 离线/忙超过 5 分钟必须有授权兜底（本次由 lead 顶班）。**12:15 前是 12:30 批最后窗口；17:45 前是 18:00 批最后窗口。**

## 十二、10:49–11:18 连续盯码（鸣总站会扫码窗口）与收尾
- owner 10:49 回归后连续盯码/续码（每张约 5–6 分钟到期即自愈重载 + 飞书直投 + 回 lead 路径/sha）：
  - 10:49:54 **104955**（sha256 bcab4875…）→ 10:55:17 **105517**（6182e301…）→ 11:00:37 **110037**（f7b74d02…）→ 11:06:17 **110610**（d1106668…）→ 11:11:30 **111130**（fd7f1e38…）→ **11:17:45 111737（sha256 3b0cff27…，当前活码）**。
  - 每张均：`--snap --deliver`（过期自愈重载，不投过期码）→ 自检+read_image → 飞书直投（图+文）→ lock/login-health/alerts 留痕 → 回 lead 同步。lead(session-2295eb31) 负责把最新码内嵌图+文件卡转鸣总；10:44–10:48 lead 曾临时接管出 104345（已作废）。
- **11:18 实核**：preflight 仍 300342（鸣总尚未扫码）；看守 79681 存活（deadline 18:15）；lock owner=9e9cdf91、expires 18:20；登录页保持打开；08:30 slot1/2 仍 published_partial、slot3–5 ready、ledger 无 channels。
- **收尾**：owner 结束连续盯码（已盯约 45 分钟，鸣总未扫）。当前活码 **111737**（约 11:23 到期）；后续刷新触发：11:40 保活心跳 / 12:00 视频号补采失败告警 / 12:10–12:15 复检 / 鸣总或 lead 回「重发/出码」。**12:15 前是 12:30 批最后窗口**；12:15 仍 300342 → 12:30 降级 dy+xhs；扫后看守自动补 slot1/2 + finalize，后核照旧。

## 十三、11:46–12:15 最后窗口（12:30 批前）
- 11:45:28 保活轮 51338496 兜底出 114528（sha256 06961b27…）→ 11:51:01 owner 续 **115053**（b505f97f…）→ 之后到 12:06 无人续码（115053 于 ~11:56 过期，12:00 补采告警轮未出码）。
- 12:06 owner 恢复：**12:07:21 出 120721**（sha256 a64fe617…，飞书 om_x100b7d26993800a8c06d187ced / om_x100b7d2696c2c8a0c08df932f6）；11:56 告警轮 73fe497a 12:08–12:09 只读现截同码（sph-qr-120902.png）并 IM 投鸣总。
- **12:13:11 120721 过期 → 新活码 121303（sha256 4c1dce9f9088677c…，~/.dsh/im/sph-qr-121303.png）** → 飞书直投（图 om_x100b7d26a39414acdc07101a42 / 文 om_x100b7d26a3a3d094c302883410）→ 写 lock（qr_served_file=121303）。约 12:18–12:19 到期；owner 继续盯到 12:20。
- 12:15 复检 = 主管/协调员（preflight tee -1215.log + precheck/gate_align/ledger）；仍 300342 → 12:30 降级 dy+xhs + published_partial + 中台行 + 飞书 + 日报；扫后看守自动补 slot1/2 + finalize，后核照 handoff。**12:30 前扫到仍可正常发（看守 20s–3min 内发现）。**

## 13. 12:10–12:15 最后窗口 · 协调员回执（session-bc3e0bf7，12:21）

- **12:15 复检已落**：`logs/preflight-2026-12-15-1215.log`（12:18:15 实跑 `ERROR 300342`，含 12:18:21Z）；加上我早班 tee 的 `-0700/-0800/-0815.log`，今天 4 份 preflight 留痕齐（0700/0800/0815/1215）。
- **12:10:41 我 `--snap --deliver` → `sph-qr-121044.png`**：与 lead 12:07:21 的 120721 **同 sha a64fe617…**（同码；未重投、未撞车）；12:18:35 owner 新码 **121828**（sha c739069a…，lock 末已写）；我此后不再出码。
- **12:15 判定 = 降级**：仍 300342 → 12:30 批按 handoff（`daily_publish --slot 3` → dy+xhs + `published_partial` + 中台行 + 飞书 + 日报「缺视频号」）；扫后看守自动补 slot1/2 + finalize；**发布唯一 owner=发布班**。
- **12:19 就绪核**：slot3 precheck OK（3 可发/0 坏）、`gate_align --slug 20261214-c21-snow` = OK；slot4/5 ready。
- **补核 12-14**：仍待登录恢复（协调员主责，恢复即 `audit_backend_count.py --day 2026-12-14`）；`login-health.log` 12:20 已留 ACK。
- **18:00**：17:45 复检 tee（若未见 `-1745.log` 我兜底）+ 18:00 批同法后核。

## 十四、12:15–12:35 最后窗口（12:30 批降级）与收尾
- **12:15 复检留痕**：`logs/preflight-2026-12-15-1215.log` = `ERROR 自检接口返回 300342`（12:18:21Z）→ 12:30 批按计划降级。
- **12:30 批（发布班 31dd110f）**：slot3 `20261214-c21-snow` → **published_partial** @12:32:27；ledger：dy 12:32:05 / xhs 12:32:26 success，**无 channels**；中台 id 90 `platforms=[douyin,xhs]` status=published_partial；queue slot1/2/3 = published_partial、slot4/5 ready；**3 条均缺视频号**。
- **owner 连续续码（12:07–12:34，飞书直投+lock+login-health+alerts）**：12:07:21 120721 → 12:13:11 121303 → 12:18:35 121828 → 12:23:55 122348 → 12:29:21 122913 → **12:34:30 123430（sha256 b92bb3e9e86052cb…，当前活码，约 12:40 到期）**。每张过期即自愈重载，不投过期码；lead(2295eb31) 负责内嵌图+文件卡转鸣总；73fe497a（11:56 告警轮）12:08–12:09 只读现截 120721 同码投递。
- 12:34 实核：preflight 仍 300342（鸣总全天多次要码但截至 12:34 未扫）；看守 79681 存活（--deadline 18:15）；lock owner=9e9cdf91、expires 18:20；登录页保持打开；10:15/12:15 清扫均 keep。
- **收尾**：owner 结束本轮连续盯码。后续刷新触发：**12:40 保活心跳**（之后每小时 :40）/ **12:40 三平台齐发核对**（会报 3 条缺视频号）/ **17:45–17:50 复检** / **18:00 批** / 鸣总或 lead 回「重发/出码」。**17:45 前恢复可保 18:00 正常**；未恢复 → 18:00 批降级。扫后看守自动补 slot1/2/3（+4/5 若已降级）partial + finalize；补发后后核必须重跑 `audit_backend_count --day 2026-12-15` 并补采 `collect_retry --days 7`。

## 十五、13:25 之后（13:03 码过期 → 看守自愈 132514）
- 130348（13:03:48）~13:08:48 过期后无码约 16 分钟；13:24:51 现截过期→自愈重载(t=1797341091796)→**13:25:13 出 132514（sha256 47010b8d1adc9fb8f7a7f109b17f08ba315e71fdfca896a792a91edad109540a，~/.dsh/im/sph-qr-132514.png，纯黑 0.229，read_image 清晰）**；lead 13:27:40 已转鸣总。
- owner 13:27 复核 LIVE、更新 lock `qr_served_file=132514`；**以 132514 为准，130348/125652/124938 及更早全部作废**；preflight 13:27 仍 300342；看守 79681 存活（deadline 18:15）；lock expires 18:20；3 条 partial（slot1/2/3）待补；slot4/5 ready（18:00）。
- 节奏：到期自动续码+飞书+同步 lead；13:40 保活心跳亦会触发。**18:00 需 17:45 前恢复**。

## 十六、13:30–13:34 续码记录竞态更正
- 13:30:50 自动续码脚本读取 `sph-qr-133044.png` 时遭遇写入竞态，哈希到空文件 → 记录成 `e3b0c442…`（空文件 sha256）；**133044 实际 sha256=0c7aada11ae88395…（22654B）**，当时是有效码（13:30:44 重载 t=1797341425593）；lock/login-health/alerts 已追加更正。
- 13:32:50 owner 现截 133044 已过期→重载(t=1797341551569)→**133250（sha256 122bf9be8351c8a5…，纯黑 0.2303）** 飞书直投（图 om_x100b7d20528db4b0df11b2d0ca / 文 om_x100b7d2052980134ddecc06ed8）+ 写 lock；**以 133250 为准**；133044/132514 作废。教训：续码脚本对 hash/空文件要重试+校验大小（qr_expired 对空文件返回 False 的坑），下次修。

## 14. 17:45 复检 · 协调员回执（session-bc3e0bf7，2026-12-15T17:51:45）
- `logs/preflight-2026-12-15-1745.log` 已落（17:45:01Z ERROR 300342；17:40 已有同结果文件，内容一致）。
- 17:43 活码 174315（sha 32bd4828…）；**17:45 仍 300342 → 18:00 批降级**：slot4 c22-scale88 + slot5 v14 → dy+xhs + `published_partial` + 中台行 + 飞书 + 日报「缺视频号」；扫后看守自动补 slot1-5 partial + finalize。
- 就绪核（17:45）：precheck 2 可发/0 坏；gate_align --queue 5 OK/0 FAIL；slot4/5 ready。发布唯一 owner=发布班。
- 12-16 slot2 定稿：**毛衣**（qc 15:11:15 已签，fails=[]，ratio min 11.0 ≥10）；wrapfilm 备而不触发。
