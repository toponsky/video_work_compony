# 2026-12-17 0915 采集缺口审计（视频号 300342）

- 审计时间：2026-12-17 09:10–09:15 UTC（都柏林同 UTC）｜只读；仅写本文件。
- 结论：05:00 全平台仅视频号失败（列表/播放 + 明细/留存/粉丝全缺）；xhs/douyin/youtube 成功入 Pi；05:10 collect_retry 3×NO_SESSION 静默失败；06:11 channels 补采因 ego 空间 exit=3。视频号数据停在 2026-12-16 15:33:49，至审计时约 17.7h 未刷新。05:00 日报邮件已发（含 channels 计划内失效说明）。

## 1. 运行矩阵（UTC；日志=video-stats/logs/collect-2026-12-17.log）

| 开始 | 入口/范围 | 结果与证据 |
|---|---|---|
| 00:36 | collect.sh channels | channels exit=2（重定向 login，300342）；外层 exit 1；DIGEST=0 无邮件（L1–63）。 |
| 05:00 | collect_video_stats.sh 全平台 | channels exit=2：PLANNED_LOGIN_DOWN（窗口至 07:00，活码 013649 未扫）；xhs exit=0 130/43,883；douyin exit=0 96/231,366；youtube exit=0 74/4,313（Data API token 过期，点赞 0/74；3.3% 行未渲染警示）；xhs detail 120 ok；import+Pi sync ✓ 05:07:07；PLANNED_ONLY → 不发失败告警，外层 exit 1（L64–210；/api/runs 229–232）。 |
| 05:00 日报 | digest | 已发 05:07:13（dsh-im+email+macos），《视频数据日报 · 2026-12-16》。【本次采集说明】channels 计划内登录失效、“本轮不更新，沿用上次数据，登录恢复后补采”；但【近7天增量】仍把视频号旧增量（+3,711/+94,918）当正常项列出、未标旧。 |
| 05:10 | collect_retry --days 7 | 3×NO_SESSION，exit=2；静默窗口→未发邮件；无 metrics/curves/fans，无 /tmp/sph_stats.json。结束 ego_cleanup 关掉 sph-login-qr 等（05:13），看守 45686 失联、05:14 退出（session-14d576f4；sph-watch-17d）。 |
| 05:20 | 三平台粉丝 | OK：xhs 214 / douyin 51，push=ok；脚本不含视频号→不受影响（state/platform-fans.json）。 |
| 05:25 | 后台条数核对 | 08:30 前默认核昨天：12-16 拉取 NO_SESSION → 写 12-16-backend-count.unavailable.json（expected_down=true、不告警），保留 12-16 equal=true（4=4）。 |
| 06:11 | 06:10 c29 12h 判点第 1 步 channels | exit=3：ego “Task space does not exist”、新建空间 292 空白、列表 0、不覆盖旧数据；sync_company 仍跑（c19→1,203）；c29 12h=未核 UNVERIFIED_SPH_DOWN（L211–281；12h-checks.md）。 |
| 08:34 | audit_backend_count --day 2026-12-17（独立一轮） | NO_SESSION → unavailable；当前 12-17 审计文件即此（state/audits/2026-12-17-backend-count.json）。 |

## 2. 数据新鲜度

| 对象 | 读数 | 证据 |
|---|---|---|
| data/channels.json | 115 条 / 181,893 播放；mtime=updated_at=2026-12-16 15:33:49 | stat + json |
| 上次成功刷新 | collect_runs #182 run_at 12-16 15:34:02Z（115/181,893，note 空）；前次 #181 12:04:56 114/174,408；#177 05:10:26 112/149,315 | sqlite video-stats.db |
| Pi channels 运行 | /api/runs 最新 #233 run_at 06:11:59Z，data_updated_at 12-16 15:33:49，note“数据文件 878 分钟未更新”；最近 note=null 为 15:34:02Z | /api/runs |
| Pi 汇总 | /api/overview channels updated_at=12-16T15:33:49.884Z、followers=null；/api/channel-stats 最新条目 c19（12-16 12:30，1,203 播放） | curl |
| 明细/留存/粉丝 | 最近成功 collect_retry=12-16 05:10:59（35 条快照）；12-16 21:50 亦失败；现 /tmp/sph_stats.json 不存在 | 12-16 sph-gap 审计；alerts 21:57 |
| 12-17 条目 | id97 RPPI、id98 wrapfilm=published_partial [douyin,xhs]、views=0；id96 c29 published 但 views=0（旧/占位） | /api/company |

## 3. 影响（不补采时）

- 12:30《每日播放数据与市场对标复盘》：data_loop 读 /api/overview，channels 17.7h>6h → 报告标“过期”、禁止条间比较，只能写“数据截至 12-16 15:33”。
- 21:30《每日经营汇报》：sync_company+/api/company 用旧视频号播放（c19 1,203、c29 0、partial 两条 0）；读 12-17 审计=unavailable → 报“未核”（21:55 核对晚于 21:30）。补采+重跑 audit 后才转“是”。
- 12h 判点/快照：c19（00:39–00:46）、c29（06:13）均 UNVERIFIED_SPH_DOWN；20:35《12h 判点：12-17 四条》会先跑 channels，未恢复仍 UNVERIFIED；20:35/00:35 快照遇 sph 失效只记 UNVERIFIED。c19/c29 的 12h 点已出 11.5–14h 窗口、不可回补；c19 T+24h（12-17 12:31）可在恢复后复核。
- 22:00《每日数据复盘》/留存曲线：21:50 成功前仍读旧值。
- 日报不会自动重发（digest-state.reportDay=2026-12-16）；更正需 `node scripts/digest.mjs --force`（会再发一封）。

## 4. 扫后补采（按序；前提：preflight OK 且看守补发/finalize 完成，见 §5）

```bash
cd /Users/yimingliu/视频翻拍公司
python3 scripts/preflight_sph.py                      # 0 验登录 ~10–30s；exit 0 / OK
python3 scripts/collect_retry.py --days 7             # 1 明细/留存/粉丝 ~1–2min（失败3次×90s）；成功写 /tmp/sph_stats.json、入库+sync_company+daily_cost+内部 gap check；exit 0 且 OK
bash scripts/collect_video_stats.sh channels          # 2 列表/播放 ~2–3min；自动 VIDEOSTATS_DIGEST=0（不发日报/完成通知；失败告警仍发）、成功自动 sync_company；exit 0
python3 scripts/sph_gap_check.py --stats /tmp/sph_stats.json  # 3 对账 <10s；0=一致；2=DUP/MISSING/UNKNOWN（预计仍 12-13 旧 3 条 DUP）
python3 scripts/sync_company.py                       # 4 同步公司表 ~10–30s（幂等；1/2 已自动跑）
python3 scripts/verify_platforms.py --day 2026-12-17 # 5 三平台齐发核对 → ALL_OK
python3 scripts/audit_backend_count.py --day 2026-12-17  # 6 重跑后台条数（publish_all 会覆写旧快照）→ equal=true
```

- 成功判据：① collect_runs channels 最新 run_at=本次、videos≥115（slot1/2 已补发应为 117）、views>181,893、note 空；② /api/runs 最新 channels run_at/data_updated_at=本次、note=null；/api/overview updated_at=本次；/api/channel-stats 出现 12-17 条目且新片 has_curve=1；③ data/channels.json、videostats.db mtime=本次（xhs_detail 不动）；④ /api/company id97/98 含 sph 且 published、views>0，ledger slot1/2 有 channels success、queue published；⑤ audits/2026-12-17-backend-count.json equal=true；⑥ sph-login-recover.log 有 LOGIN_RECOVERED+REPUBLISH_RESULT。
- 可选：`audit_backend_count.py --day 2026-12-16` 清 12-16 sidecar；`node scripts/digest.mjs --force` 仅当需要更正日报。

## 5. 并发/ego 风险

- 看守 pid 19214（09:05:49 起；deadline 12:15；publish-start 09:00；owner=lead）持有 sph-login-qr。截至 09:10 活码 090524（~09:10 到期）、09:09 preflight 仍 300342。扫后看守自动补 slot1/2 的 sph + finalize Pi + expire lock + 发《视频号登录已恢复》；**看守不采集**。若 12:15 后才扫，自动补发失效 → 手动 `publish_all.py --slot 1/2 --platforms sph --day 2026-12-17` 并重跑 §4 核验。
- **勿在看守等码/补发期间跑 collect_retry**：它成败都会调 ego_cleanup.py，关闭 Profile 2 所有 agent 空间（含 sph-login-qr 与发布空间）。实证：05:10 输出“关闭 95 sph-login-qr ok”，看守 45686 05:13:56 报“登录页不见了”→ego unresponsive→05:14 退出；12-13 22:03:52 slot5 channels 瞬时失败也是 collect_retry→ego_cleanup 扫掉发布空间 592/593。
- collect_video_stats.sh channels 本身不关 sph-login-qr（collector 只 finish 自己的 videostats-sph），但同属 Profile 2；仍应等看守补发+finalize 后再跑，否则列表缺刚补发的两条新片。
- 已知 ego 抖动：“Task space does not exist”/shadowRoot undefined（12-12 三连并发、06:11 新建 292 空白）。channels exit=3 若为此文案，隔 30–60s 重试一次，勿判登录失效。
- collect.sh 单实例锁 data/.collect-lock.d（30min 陈旧接管）；与 12:00/15:30 定时 channels 撞车时后者 SKIP_LOCK exit 0（看日志确认）；collect_retry 不拿该锁，勿与 collect.sh 并行。
- ego 清扫每 2h :15，KEEP=sph-login-qr；恢复后残留空间由清扫/collect_retry 清理。

## 6. 今天后续定时任务（读 ~/.dsh/storages/schedule.json；schedule_list 对子代理不可用）

- 12:00 视频号补采（发布后刷当日数）：`collect_video_stats.sh channels`（仅列表/播放+sync_company，不采明细、不发日报）；同刻 发布前登录自检（仅 preflight）。
- 12:30 每日播放数据与市场对标复盘（只读）；12:40 三平台齐发核对。
- 15:30 视频号补采（当日封账；规则 DTSTART Asia/Shanghai 23:30=都柏林 15:30）→ channels，同上。
- 20:00 / 21:40 视频号登录双检（仅 preflight）；20:35 12h 判点 12-17 四条（先 channels 再 check_12h）；20:35/00:35 12h 播放快照。
- 21:30 每日经营汇报（只读+sync_company+audits）；21:50 视频号补采（供 22:00 复盘）→ `collect_retry.py --days 7`（明细/留存/粉丝）；21:55 后台条数核对；22:00 每日数据复盘（只读）。
- 23:30（都柏林）是视频生产，不刷数据；用户所称“23:30 补采”是北京时间，即 15:30 都柏林档。
- 判断：12:00 前恢复→12:00 自动任务只补列表/播放，明细要等 21:50；手工补采对 12:30/21:30 仍必要且互补。15:30 后恢复→20:35/21:50 前无自动刷新，必须手工。12:00 任务无重试，且与手工并发时可能 SKIP_LOCK。

## 7. 其它发现

- 05:00 任务汇报“112 条/149,315”与数据面（115/181,893）不一致（引用了 12-16 05:10 旧值）；以 channels.json/Pi 为准。
- YouTube 虽 exit=0，但 Data API token 过期（点赞/评论 0/74）且逐条合计 4,313 与总计 4,458 差 3.3%，点赞维度不完整。
- 05:00 日报“近7天增量”未把视频号标旧（仅【本次采集说明】提了）；勿引用其中视频号增量。
- 本审计只读除本文件；未发飞书/邮件、未采集/发布、未改队列/台账/锁/看板/定时任务。
