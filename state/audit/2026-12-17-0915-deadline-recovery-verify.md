# 2026-12-17 09:15 UTC · 09:00 看守到点 / 09:05–09:12 接手续码 · 独立核验

- 核验人：state-verifier（只读；除本文件外未改任何文件；未 reload/开/关 ego space、未发飞书/邮件、未发布、未改 queue/ledger/Pi/lock/看守/定时任务）。
- 核验窗口：2026-12-17T09:07:21Z–09:12:31Z（`date -u` 读数 09:07:17 / 09:10:29 / 09:11:39 / 09:12:28）；动态读数均注明时刻。
- **结论：接续处置与现场基本一致（PASS）；3 项关键偏差须处理**：① lock 最新块 `expires=12:15` 不被 `ego_sweep` 解析（取首个 `expires=09:00`）→ 10:15 起清扫不再保留登录页；② 09:00 告警/交接文案与事实有出入（“08:30 发布会失败”“18:00 slot4、5 ready”均不成立）；③ 看守不会更新 `state/sph-missing.md`、采集与后台核对，且 `publish_sph_api` 会覆盖 Pi 原 note/published_at。QR：090524 于 09:10:2x 过期，**现活码=091156（`041L6zbL1a290w3g`，09:12:28 mask=none）**。

## 1. 状态矩阵（读于 09:07–09:12Z）

| 项 | 核验结果 | 证据 |
|---|---|---|
| `preflight_sph.py` | **ERROR 自检接口返回 300342**，exit=1 | 09:07:21 / 09:10:29 / 09:11:39 / 09:12:21 四次实跑 |
| 看守 pid | **19214 存活**，与 `state/sph-login-recover.pid`=19214 一致；旧 93944 已退出 | `ps -p 19214`：09:05:49 起，PPID 19212，cmd=`... scripts/sph_login_recover.py --deadline 2026-12-17T12:15 --publish-start 2026-12-17T09:00`（TZ=GMT+0000，即 12:15Z） |
| 看守日志 | 09:05:49 start；#1 09:05:56 rc=1 300342；#10 09:09:09 rc=1；#12 09:09:50 看守中；#18 09:11:52；#19 09:12:21 rc=1 300342 | `state/sph-watch-2026-12-17f.out`、`state/sph-login-recover.log` tail |
| lock 最新块（L79–90） | owner=`lead session-c5e447ba-5b85-4645-bcef-4b033f2417c6`；since 09:06:00；**expires=2026-12-17T12:15:00+00:00**；watch_pid=19214；qr_served_at 09:05:20；qr_sha256=`7e3b518d…6290`；note 记 09:00 退出/08:30 partial/05:00 采集/“约 09:10 到期” | `tail -n 45 state/locks/sph-login-owner.lock`；lock mtime 09:06（09:11:56 续码 091156 是否已补记未复核） |
| lock 解析约定 | **未按最新块生效**：`ego_sweep.login_recovery_active()` 用 `re.search` 取**首个** `expires=`（L3=09:00，已过；L78 亦 09:00）→ 实跑返回 **False**；`relogin_sph.py` 不读 lock；`sph_login_recover.py` 只追加 `closed_at/expires`（L334–342）；无脚本读最新块；`owner=`/`watch_pid=` 无脚本解析 | `python3 -c "import ego_sweep; print(ego_sweep.login_recovery_active())"` → False；grep `expires=` 仅 `ego_sweep.py:32` |
| QR 文件（现） | `content/sph-qr.png` **72,868B**，sha256=`f6d82de579e05baac90cd429da465c8524f0442d43846dbc5efa4a1ba61acf02`；`~/.dsh/im/sph-qr-091156.png` 同字节同 sha；09:11 落盘 | `stat`/`shasum -a 256`（09:12:28） |
| QR 文件（旧 090524） | 71520B / sha `7e3b518d…6290`，与 lock 09:06 块一致；IM 副本 `sph-qr-090524.png` 同 sha；`read_image` 清晰 | `stat`/`shasum`/`read_image`（09:08–09:10） |
| QR 页面 `sph-login-qr` | space id=300、ownership=agent、Profile 2、1 page；**09:12:28 实读**：page `login.html?t=1797498688525`，iframe `img.js_qrcode_img.src=https://open.weixin.qq.com/connect/qrcode/041L6zbL1a290w3g`，两处 `.web_qrcode_img_mask` 均 `display:none` → **LIVE**。历史：~09:08:30 为 `081rmmQa1QQK000-` mask=none（LIVE）；~09:10:30 同 src mask=`block` 160×160（090524 过期） | 只读 `ego-browser nodejs`（未 goto/reload/screenshot/开关 space）三次 |
| login-health | 09:07:00 条目存在（QR_SUPERSEDE+DELIVER 090524 / 081rmmQa1QQK000- / 7e3b518d / 新看守 19214 / 05:00 采集 / 12:30、18:00 降级）；**091156 是否已落条目未复核** | `state/login-health.log` L186 及 tail |
| 05:00 采集 | channels **exit=2**（未登录 300342；`PLANNED_LOGIN_DOWN`）；xhs/douyin/youtube exit=0、xhs detail ok；`data/channels.json` 仍 12-16 15:33 旧数据；06:11 channels 重试 exit=3；05:25 后台核对 unavailable | `video-stats/logs/collect-2026-12-17.log` L64–72；`state/audits/2026-12-16-backend-count.unavailable.json` |
| 09:00 告警 | `2026-12-17T09:00:00+00:00 urgent 视频号仍未扫码登录 看守到点仍未恢复，08:30/05:00 的发布与采集会失败，需人工扫码。`（邮件主题前缀【视频翻拍公司】） | `state/alerts.log` L449；旧看守 09:00 `WATCH_RESULT=still_auth_fail` |
| queue 12-17 slots | 1 RPPI `published_partial`（08:31:58）｜2 wrapfilm `published_partial`（08:34:00）｜3 c23 `ready`｜4 c24 `ready`｜5 longform-03 `deferred`（empty_slots=[5]）；items 无 `platforms` 字段 | `content/queue/2026-12-17.json`（09:11:39 复核未变） |
| ledger 12-17 | 仅 4 行：rppi/wrapfilm × douyin/xhs=success；**无 channels** | `state/publish-ledger.json` |
| Pi 12-17 | id97 `20261217-news-rppi`、id98 `20261213-insight-wrapfilm`；均 `published_partial`、platforms=`["douyin","xhs"]` | `GET /api/company`（09:11:39） |
| `verify_platforms --no-email` | `PARTIAL 2 条…` + 2×`GAP …: 缺 视频号`；**exit 2**；未发邮件 | 实跑（09:08 许） |
| slot3 / slot4 `--check-only` | 均 `GATE PASS OK` + `CHECK_ONLY done（未打开浏览器）`，**exit 0**；成片 19,665,236B / 32,918,036B、qc.json 均在 | 实跑（09:07:59）；副作用仅新增 `logs/publish-all-2026-12-17-slot3/4.log`，queue/ledger/Pi 未变 |
| slot5 | `deferred`；lf03 被审查部打回；18:00 仅 slot4 c24；c25-orange 仅“备”；lf04（`20a4c5cb`，07:22 已签）是 **12-20 候选**，未进 12-17 队列 | queue `empty_slots/slots_locked/schedule_note`；night-watch 07:35/08:50 |
| 收尾监控 | pid **19763** 存活（09:07:40 起，`/tmp/sph_post_scan_followup_20261217.py`；log 仅 start 行） | `ps -p 19763`、`logs/post-scan-followup-2026-12-17.log` |

## 2. 扫后看守行为（读码 + 12-15 先例）

- **流程**：preflight rc=0（或页面跳离 login 且 preflight OK）→ `LOGIN_RECOVERED`；`mark_keepalive_ok()`（写 `platform-keepalive.log` sph OK + 清 heartbeat login-fail dedup）→ `republish()`；`load_day()` 选 2026-12-17（12-18/19/20 无 partial）；pending=[slot1,slot2]；`sph_already`（Pi/ledger 防重）→ `publish_all --slot N --platforms sph --day 2026-12-17`；成功后 `finalize_pi`（PATCH 补 douyin/xhs + status=published）；全部完 `expire_lock()`（追加 closed/expires=now）；`alert("视频号登录已恢复", 补发结果)`，exit 0。`--publish-start 09:00` 已过 → 扫码即补。
- **自动补 slot1+slot2 sph：会**；**Pi 终态会是 `["sph","douyin","xhs"]` + `published`**（`finalize_pi` 按 sph→douyin→xhs 追加）。**但** `publish_sph_api.py` 的 `POST /api/company` 是整行 upsert 覆盖（`server/company.ts`）：先把 platforms 覆盖为 `["sph"]`，并重写 `note="publish_sph_api 直发"`、`published_at=补发时刻`、`type`/`video_id`/`video_path`/`made_by`；`finalize_pi` 只补 platforms/status，**不恢复原 note 与 08:31 published_at**（12-15 恢复后 5 行 Pi 均 note=“publish_sph_api 直发”、published_at=19:0x，先例；12-13 c17 走浏览器回退则 note 保留、platforms 序 `[douyin,xhs,sph]`）。
- **queue slot 状态**：**API 路径会置 `published`**（`publish_all` 传 `--queue/--slug`；`publish_sph_api.py` L328–336 写该 slug `status=published`、`published_at=now`、删 `last_error`；12-15 队列 5/5=published 即此路径）；**不写 `platforms`/`note`**。**浏览器回退**（`publish_platform.py`）**不写 queue** → 仍 `published_partial`。
- **不会更新**：`state/sph-missing.md`、`state/login-health.log`、09:00 告警闭环、**05:00/05:10 采集补采**、`audit_backend_count`（12-17 及 12-16 晚发补核）、正式 `verify_platforms`（publish_all 内只 `--no-email` 且发生在 finalize 前，日志会瞬态显示“缺 抖音/小红书”）、slot3/4/5、Pi 原 note/原 published_at、lock owner（仅尾部追加 closed/expires）。
- 若某 slot 发布失败：继续下一 slot，`REPUBLISH_RESULT` 记 `slotN=fail`；最终仍发“登录已恢复”告警（summary 含 fail）→ 须看 `REPUBLISH_RESULT` 与 `FINALIZE` 行。若 `finalize_pi` 失败，Pi 会停 `["sph"]`+published（须手工 PATCH 补 douyin/xhs，勿整行 upsert）。

## 3. 不一致 / 风险

1. **ego_sweep 解析 bug（关键）**：lock 首个 `expires=`=09:00（L3）、最新=12:15（L83）。08:16 清扫曾 `KEEP=sph-login-qr`（当时首值未过期）；现 `login_recovery_active()=False` → **下次 10:15（每 2h :15）清扫将不 keep 并关掉 `sph-login-qr`**；看守 20s 内见 NOSPACE 会重开登录页（新码、无人投递）。若 10:15 前未扫，须人工 `--snap/--fresh` 出码+投递（或修 lock 首行约定；本次未改）。
2. **QR 时效**：090524 于 09:10:2x `mask=block` 160×160 过期，09:12:28 已换 **091156（`041L6zbL1a290w3g`，mask=none LIVE，~09:14–09:16 到期）**；告警/交接中“090524 为准”已作废。
3. **告警文案与事实不符**：硬编码“08:30/05:00 的发布与采集会失败”（`sph_login_recover.py:465`）。事实：08:30 批**未失败**，已降级 dy+xhs 成功（partial）；05:00 采集**已失败**（channels exit=2，其余平台成功）。12:15 若仍未扫，同一文案会再发，实际对应 12:30 slot3 / 18:00 slot4。
4. **“18:00 slot4、5 仍 ready”（lock note）/“18:00 c24,c25”（login-health 09:07）不实**：slot5=deferred 空槽，c25-orange 仅备选；18:00 仅 slot4 c24；lf04 为 12-20 候选。
5. **sph-missing 回填可能漏**：收尾监控 step6 仅在 queue `status != published` 时记 `done_slugs`；看守 API 路径已置 published（先例）→ `done_slugs=[]` → step7 不移动 `sph-missing.md` 两行，与 `sph-missing.md` 09:08 状态/监控注释“回填本表”不符；须人工核对。
6. **05:10 明细缺口**：05:00 日志仅 channels 失败（xhs detail ok）；05:10 采集应为 `collect_retry`（sph 明细/留存），无直接成功日志（`/tmp/sph_stats.json` 不存在）；须 `collect_retry.py --days 7` 补采并核。
7. **飞书送达不可独立核验**：只读下仅核到 lock/login-health 的 om_ 消息号与 IM 文件；飞书到达与“鸣总未扫”无法证实。
8. 历史文档小出入：`state/incidents/2026-12-17-sph-outage-13h.md` 记“19:40 首次失效 / 看守 16622 / 有效码 084414（bb9837ab）”均被取代（keepalive 18:40:07 OK→19:40:25 AUTH_FAIL；19:17 为值班复检；现看守 19214、现码 091156）。

## 4. 扫后剩余步骤（操作员清单）

1. 鸣总扫**当前有效码**（091156，~09:14–09:16 到期；过期须重载取新码+重投+登记 IM），不要扫已作废的 090524/081rmm…。
2. `python3 scripts/preflight_sph.py` → 期望 exit 0；确认 `state/sph-login-recover.log` 出现 `LOGIN_RECOVERED`，看守 19214 自动补发（`SLOT1/2 PUBLISH rc=0`、`FINALIZE … platforms=['sph','douyin','xhs'] status=published`）。
3. **不要**再手动重发 dy/xhs（ledger 会 SKIP；只补 sph）。若 `republish`/`finalize` 报失败：按 `publish_all.py --slot N --platforms sph --day 2026-12-17` 重跑并补 PATCH douyin/xhs。
4. 复核：`GET /api/company` → id97/98 均 `published`、platforms 三平台齐、video_id 非空；**恢复/补记被覆盖的 note 与 08:31/08:34 published_at（如需留档降级事实）**；`state/publish-ledger.json` 出现 `…|2026-12-17|channels` success×2；queue slot1/2=`published`（浏览器回退则手工改 `published` 并记 note）。
5. 正式核验：`python3 scripts/verify_platforms.py --day 2026-12-17 --no-email`（期望 `ALL_OK 三平台齐`、exit 0；再跑无参版发闭环邮件）；`python3 scripts/audit_backend_count.py --day 2026-12-17`（后台 2=中台 2）；另补 `--day 2026-12-16`（05:25 未核的晚发复核）。
6. **采集补采**：`bash scripts/collect_video_stats.sh channels`（补 05:00 channels 列表，刷 channels.json 并自动 sync_company）；`python3 scripts/collect_retry.py --days 7`（补 05:10 sph 明细/留存）；核 `collect-2026-12-17.log` exit=0 与 xhs_detail/sph 数据时间戳。
7. **`state/sph-missing.md`**：把 12-17 两行从“待补”移入“已补”（补发时间、platforms、复核），`合计待补` 2→0，更新 09:08 状态行；若 19763 已做则核对，勿重复搬。
8. 留痕：`state/login-health.log` 追加恢复/补发/补采/verify/audit 结果；回复 09:00 告警闭环；`state/locks/sph-login-owner.lock` 记续码/恢复。
9. 12:30/18:00：`slot3 c23` 12:30、`slot4 c24` 18:00 照常（12:15/17:45 前未恢复则同法降级 partial）；slot5 空槽报备；`slots_locked_at=07:57:35` 不动。
10. 清扫注意：若仍未恢复需保留登录页，10:15/12:15 前处理 lock 首行解析（或重开码）；恢复后 `expire_lock()` 追加 closed/expires，清扫即可回收登录页。
