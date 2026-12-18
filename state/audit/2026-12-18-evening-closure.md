# DSH 宿主 · 12-18 晚收口（D-20261218-08 / CFO 18:00 令，owner=IT，21:00 前）

> 关联：`2026-12-18-1045-restart-postmortem.md`、`2026-12-18-1605-dsh-restart-hardening.md`、`2026-12-18-restart-storm-and-tonight-oom.md`（lead cbb30ff）、`2026-12-18-list-sessions-oom.md`、`2026-12-18-dsh-oom-schedule-delay.md`（d002b22）。

## ① 重启风暴：根因/修复确认
- 根因：10:46 用 **`launchctl submit` 提交一次性重启脚本**（label `ai.dsh.restart-1045`）；本机 `launchctl submit` = **KeepAlive**（退出后 ~10s 重跑）→ 10:50–13:03 每 ~10s 一次 `kickstart -k`，**793 次 kickstart / 771–773 次启动**（`~/.dsh/restart.log` 今日 `start` 行 773；lead postmortem 793）；DSH 两小时「刚起就被杀」。13:03:15 起 pid 87118 稳定（后 17:59 OOM 重启）。
- 修复确认：
  - `launchctl list`：**无** `restart-1045` / `postrestart-1045` / `submittest` 残留（18:23 实查）；仅剩正式 job（ai.dsh.web / heartbeat / entry / scoreboard / whisper-asr / grep-watch / dsh-watch / videofanpai-recover）。
  - `/tmp` 重启脚本/日志已归档并清理：`state/audit/2026-12-18-1045-restart-evidence/tmp-archive/`（post-restart-check-1045.sh、dsh-restart-1045.log、cleanup-launchd-*.sh、hardener-*.out 等）；**/tmp 已无 1045/postrestart/submittest 脚本**（剩余 10 个为 sph 码/wake/watch 类，与重启无关）。
  - **立规（已写进 restart 脚本/文档）**：DSH 重启**只用** `launchctl kickstart -k gui/502/ai.dsh.web`（本机 uid=**502**）或正式 LaunchAgent；**禁止 `launchctl submit` 做一次性**；`~/dsh-gateway/scripts/restart-dsh.sh` 自带 90s 节流 + 新 pid/API/token 校验。
  - `scripts/dsh_watch.py`（我侧，`013ca25` 起）**重启风暴检测**：最近 **10 分钟 ≥2 次** start-dsh 启动 → `urgent`「DSH 重启循环」+ 写 `state/locks/dsh-restart-storm.flag`（**停手标记**；稳定 30min 自动清），告警按 title 去重。18:18 实测 --no-email 正常。
  - 22:05 重启脚本开头也查：flag 存在 / 近 10min ≥2 → `SKIP_STORM`（不重启）。

## ② 看守 / FAIL_WATCHER_DEAD 误报
- 事实：`sph_login_recover` LaunchAgent `ai.videofanpai.sph-login-recover`（pid 69065）**活过 793 次 kickstart**（09:51:54 起，--deadline 12:15）——是独立 LaunchAgent，DSH 重启不杀；12:15 到点后按计划 DEAD，不是被杀。13:41 视频号扫码恢复（log `LOCK expired`）。
- `FAIL_WATCHER_DEAD` 误报：核对脚本 `pgrep` **不看 deadline**，到点清理后仍报「过早死」→ 已修（`scripts/dsh_postrestart_check.py` 17:41；回归 `scripts/tests/test_dsh_postrestart_judgment.py`：deadline 未到缺 → FAIL_WATCHER_DEAD，到点/竞态不算）；另有 `FAIL_NO_4096` = ps 竞态，不是 heap 参数丢失（hardening doc §1）。
- 12:15 到点设计：deadline 到 → 自动收尾；覆盖到 12:15（0900/0904/0830 等出码窗内用它）；登录成功后 `REPUBLISH` 补齐 partial 并退出（13:41）。

## ③ 17:59:34 二次重启 + 今晚防 OOM
- 17:59:34：87118→**51801**（新 pid 带 `--max-old-space-size=4096`）；17:56 RSS **3977MB** → 4GB 堆上限 OOM（4096 下仍约 **4–5h** OOM 一次；`web-3080.log` 17:5x `FATAL ERROR` / `Abort trap`）。
- 18:12 现状：pid 51801，RSS ~3.1GB，etime 13min；`dsh_watch` 18:01:38 记 `restart detected 87118->51801`。
- **今晚 22:00–22:20 受控重启（已自动化）**：正式 LaunchAgent `ai.videostats.dsh-restart-2205`（`StartCalendarInterval` 12-18 **22:04 / 22:09 / 22:14 / 22:19** 四次机会，RunAtLoad=false、KeepAlive=false）→ `scripts/dsh_restart_2205.sh`：
  - 检查：风暴 flag / 近 10min ≥2 启动 → SKIP_STORM；在飞进程（daily_publish/publish_*/collect_*/sync_company/sph_stats_api/platform_keepalive/heartbeat/cards_render/tela_assemble/ffmpeg/views_12h/check_12h/audit_backend）→ SKIP_BUSY；持锁（发布 lock/decisions.lock/linseek）→ SKIP_BUSY；GPU gate held → SKIP_BUSY。**跳过不重试**（下次 calendar 再判；成功写 `state/locks/dsh-restart-2205.done` 防重复）。
  - 流程：飞书 normal 预告（RSS+60s）→ sleep 60 → `restart-dsh.sh`（kickstart+90s 节流+pid/API/token）→ 核 `--max-old-space-size=4096`、`restart.log`、armed 列表、preflight、watch/lock → normal 完成/urgent 失败 → 自 `bootout`。
  - 18:18 `--check`：检测到 `tela_assemble.py` 在飞 → `SKIP_BUSY proc=...`，**检查逻辑实测有效**（未真重启）。
  - 兜底：`dsh_watch` 在 RSS **>3.2GB urgent / >2.6GB normal** 报；CFO 口径 RSS>3.5GB 或 CPU>300% 持续 → 提前 kickstart（执行人：IT/值班单一执行）。
- **L1（今天落）**：`~/.dsh/profiles/web/node_modules/@ryuu-64/dsh-session-tools/lib/index.js` 的 `list_sessions` 执行器加 **RSS 门**：`process.memoryUsage().rss > 2.4GB` → 抛 `RSS_GUARD`（提示用已知 ID / projcache）；备份 `lib/index.js.bak-20261218-rssguard`，`node --check` 通过；**下次 DSH 启动（今晚 22:04）生效**。
- L2（开发部，ETA 12-19 12:00）：projcache/懒加载/并发 1/32MB/5s/最近 100 cache；L3（12-20）：sessions/attachments/data/cache 归档瘦身（dry-run 见 lead c53fa27）。12-30 复评。

## ④ 今晚任务 armed（active 任务，18:23 实查；无缺排、无积压）
| 任务 | 下次 scheduledAt |
|---|---|
| 今晚生产单（20:00） | 12-18 20:00 |
| 12h 播放快照（20:35 / 00:35，同一任务 BYHOUR=0,20） | 12-18 20:35（下一 00:35） |
| 每日经营汇报（21:30，active `fe76c042`） | 12-18 21:30 |
| 建队列（22:30） | 12-18 22:30 |
| LinSeek 日终入账（23:55） | 12-18 23:55 |
| LinSeek 日边界快照（23:58） | 12-18 23:58 |
| LinSeek 日边界快照（00:02） | 12-19 00:02 |
| LinSeek 对账（00:05） | 12-19 00:05 |
| 视频数据采集（05:00） | 12-19 05:00 |
| 12h 播放快照（06:10） | 12-19 06:10 |
| 发布前登录自检（08:00，active `4237b1fb`） | 12-19 08:00 |
| 每日发布-08:30（active `ed0254cb`） | 12-19 08:30 |
| All Hands（10:15） | 12-19 10:15 |
- 另：旧会话的 21:30 日报 / 08:00 自检 paused 副本仍在（不影响 active）。**近 3h 交付 lag>6min 的 late 任务 = 0**（无积压）。

## ⑤ 12h 快照遇重启的「数据过期」门
- `scripts/views_12h_snapshot.py` 已有：`item.updated_at` > 2h → 记「未核（数据过期 Nh）」，不写 views-12h.jsonl；sph preflight 失效 → 记「未核（300342）」跳过；只抓 11.5–14h 窗口，更老记未核（源码 71/74/96/105/129–141 行）。今晚 20:35 / 00:35 / 06:10 若遇重启，按此门走（不会用旧数冒充 12h）。

## ⑥ 下个检查点
- **12-19 10:15 前**：报「DSH 稳定运行 12h 观察」一页（含 22:05 重启结果、RSS 曲线、L1 生效确认、夜间 OOM 有无、armed/交付 lag）。
- 12-30 复评（L2/L3 完成 + 是否常态 04:30 重启/RSS 阈值调整）。

## 追加（18:31，CFO 回执）
- **22:04–22:19 四轮全 SKIP_BUSY → 23:20 / 23:25 再判一次**（plist 已加 12-18 23:20、23:25 两个 calendar 槽；同一脚本，仍走 flag/SKIP_BUSY 检查；成功写 done；成功即自 bootout）。若 23:25 仍 busy → 今晚不重启，交自动兜底 + 12-19 早上报告；**夜班起跑（23:30）前不打断**。
- **L1 生效后实测（22:04 重启后）**：已建两个一次性只读核验任务——`22:10`「DSH 22:05 重启后核验」（pid/4096/RSS/restart.log/22:05 脚本结果 + `list_sessions` 一次：低 RSS 应正常 / 高 RSS 应抛 RSS_GUARD）与 `22:40`「L1 RSS 门复核」（RSS>2.4GB 仍可调 → FAIL + 报值班）。不重启、不改文件。
- L2 12-19 12:00 / L3 12-20 不变；12-19 10:15 前「DSH 12h 稳定观察」。

## 追加 2（18:37，CFO 修正：L1 测试风险）
- **22:10「重启后核验」改为纯只读、不调 `list_sessions`**：L2（改读 projcache）12-19 12:00 才上线；此时即使 RSS<2.4GB，调 list_sessions 也会全量扫 2452 会话 → RSS 可能再 +1.5GB 到 3GB，抵消 22:04 重启效果甚至 OOM。核验内容只剩：新 pid 带 `--max-old-space-size=4096`、`~/.dsh/restart.log` 有 22:04 后 start、RSS、armed（含 12-19 08:30/10:15）、preflight、看守 agent、lock 现状。
- **22:40 保留，只测「RSS>2.4GB → 应抛 RSS_GUARD」**（guard 直接拒、不扫描，安全）；**RSS ≤2.4GB 时不再调**；「低 RSS 正常」推迟到 L2 上线后（12-19 12:00 后）用 `titleQuery` 小查询 / mock RSS 单测验证。
- 12-19 10:15 前要的证据 = **L1 已生效 + RSS>2.4 时 guard 拒调**（不是"全量扫正常"）。L2 12-19 12:00 / L3 12-20 / 10:15 12h 观察不变。

## 追加 3（20:25，CFO 21:00 提前重启）
- RSS 20:20=3219MB（>3.0）→ **21:00–21:10 由值班单点 kickstart**（避 20:35 快照）；我原准备的 20:59/21:04/21:09 槽**已撤**（避免与值班重复）。
- **22:04–22:19 自动窗保留作后备**（若 21:00 未成）；脚本已加：**restart.log 若已有今天 21:00 之后的 start → 22:04 job 自跳并把 2059/2205 两个 label 都 bootout**（21:00 成功后自动停）。
- 22:10 核验 prompt 已改：查「今天 21:00 之后（若未成则 22:04 之后）的 start + 4096 + armed + launchd 26 在册」；仍**不调 list_sessions**；22:40 L1 若 RSS≤2.4 → 记「未触线」可接受。
- 12-19 12:00 preflight：CFO 20:00 清单要求 08:00/12:00/17:30 → 已补 `ai.videostats.job.preflight-1200`（launchd，零会话；08:00 含 sph_api_precheck+precheck+gate_align；17:30、21:40 已在）→ 现 **27 个 launchd job**。

## 追加 4（21:37，21:00 重启已发生 + 22:04 窗已停）
- **20:57:26 重启发生**：新 pid **70539**（`--max-old-space-size=4096`），restart.log `2026-12-18T20:57:26Z start-dsh.sh (launchd) start`，dsh_watch 20:58:27 `restart detected 51801->70539`；RSS 21:33=1924MB 回落；preflight 21:36 `OK 视频号已登录（明天无云）`。
- **22:04–22:19 自动窗已停**：`launchctl bootout gui/502/ai.videostats.dsh-restart-2205` + 删除 plist（`launchctl list` 无 `dsh-restart-*`）；无需 done flag。
- **22:10 核验 prompt**：改为核「20:57:26（或更晚）start + pid 70539 + 4096 + 22:30 建队/00:35/06:10/12-19 06:10·08:30·12:30·复盘 armed + 27 launchd + preflight」；**22:40 L1**：RSS≤2.4 → 记「未触线（可接受）」，RSS>2.4 → 应抛 RSS_GUARD；**均不调低 RSS 的 list_sessions**。
- **外部重开（非我）**：12-19 `08:15 发布班 preflight+API 预核+队列闸`（1a369b35，COUNT=1）被恢复 active（我 preflight-0800 已并入同样检查，留在 launchd；重复只读无副作用）；财务 DeepSeek 12:00/20:00、财务 21:00 核对（3 条 session）恢复 active（我 `budget-deepseek` launchd 仍跑脚本部分，重复幂等）。
- **12-19 上午 fires 实测（21:37 active）**：00:35 12h 快照、01:45 12h 快照一次性（SC/CC）、06:10 12h、08:00 ComfyUI 新闻日报、08:15 发布班预核、08:30 发布 = **6 条 session**；active 总计 **new 3 / sess 21；fires/日 new 3 / sess 22**（若要把 08:15 与财务 3 条算回迁移降本，需 CFO/开发部定；我未擅停）。

## 追加 5（21:48，3 条财务重开已 pause + 谁重开）
- **已 pause 3 条**（按旧 CFO 21:40 裁）：财务 DeepSeek 12:00（467af246）、20:00（6da42a18）、财务 21:00 核对（6a83e640）→ paused；保留 08:15 发布班预核（1a369b35）。
- **谁重开的（日志实证）**：**会计 session-94e8bc23** 于 **21:36:18** 更新 3 条 prompt（新 CFO ID）后、**21:36:36** 以 `schedule_edit active:true` 恢复 3 条——其 reasoning：`All three tasks are paused (status paused, updated 20:19) — someone paused them (maybe CFO session switch). I need to update prompt with new CFO id and resume them.` → **误判**：20:19 的 paused 是我按 D-12 迁移-launchd 停的（budget-deepseek launchd 已覆盖），不是会话切换副作用。已同步会计/新 CFO「勿重开」。
- 08:15 发布班预核（1a369b35）：20:19 停；**新 CFO 096f6879 21:36 批量更新时恢复 active**（其自述“21:36 批量更新时被置 paused…已恢复”），CFO 裁「留」→ 保留。
- 现状（21:48）：active **new 3 / sess 18**；fires/日 **new 3 / sess 19**（3 条财务暂停后）。
