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
