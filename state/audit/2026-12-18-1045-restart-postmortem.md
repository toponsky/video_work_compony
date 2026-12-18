# 10:45 受控重启后核对异常 · 根因与收口（2026-12-18 15:00；15:55 更正）

> 告警：11:06 邮件《【视频翻拍公司】10:45 重启后核对异常》`POSTRESTART_EXECUTOR：result=FAIL_NO_4096；new=94723；heap=none；RSS=0MB；watcher=69065`。
> 本会话：lead（session-28adf745，email 轮）。只读核验 + 审计；未重启、未改 DSH/插件/start-dsh.sh/告警脚本。
> **更正（15:55，回应 lead session-86f83ba0）**：初版误判「10:50:14 首次 kickstart 杀掉看守 69065、FAIL_WATCHER_DEAD 是看守损失」——**此结论作废**；69065 全程存活到 12:15 到点收工，FAIL_WATCHER_DEAD 是核对 job 自身被 `launchctl submit` 保活循环过 12:16 后的误报。详见 §1-2、§6。其余结论（793 次 submit 保活重启 + ps 竞态）不变。
> 关联：`2026-12-18-1045-restart.md`（自动核对原始记录 100 轮）、`2026-12-18-1045-restart-evidence/`（86f83ba0 归档）、`2026-12-18-dsh-restart-kills-watcher.md`、`2026-12-18-list-sessions-oom.md`、`2026-12-18-restart-inflight-checklist.md`。

## 1. 结论（TL;DR）

1. **`FAIL_NO_4096` 不是 heap 参数丢失**：`--max-old-space-size=4096` 一直生效。真实故障是 **10:50:14–13:03:04 的「重启风暴」**：一次性重启脚本被 `launchctl submit` 交给 launchd，而 submit 的语义是 **退出后保活重跑**（`man launchctl`: "also tells launchd to keep the program alive in the event of failure"）；脚本自身无循环、目标时刻已过，于是每 ~10s 重新 `kickstart -k` 一次，共 **793 次**。核对脚本抓到的都是刚被下一轮踢掉的短命 node → `ps` 竞态得 `heap=none / RSS=0MB / etime=?` → 误判 `FAIL_NO_4096`（66 轮）。
2. **看守 69065 没有被重启风暴杀掉（15:55 更正）**：它是独立 LaunchAgent `ai.videofanpai.sph-login-recover`，**活过了全部 793 次 kickstart**，一直看守到 12:15 deadline（`state/sph-login-recover.log`: 12:14:23 `#402 看守中 url=login` → 12:15:03 `WATCH_RESULT=still_auth_fail` → `LOCK expired（看守结束）`；`state/audit/2026-12-18-1045-restart.md` 10:50:31–12:14:30 全程 `看守 69065=69065`；`/tmp/post-restart-check-1045.log` 10:50:30 `watcher: alive(pid=69065)`）。12:16:31 `cleanup-1215` 按计划 bootout + 删 plist，**12:16:32 起**核对才记 `DEAD`。因此 **30 轮 `FAIL_WATCHER_DEAD` 是误报**：核对 job `/tmp/dsh-postrestart-1045.sh` 同样被 `launchctl submit -l ai.dsh.postrestart-1045` 保活，本应 10:50 一次性结束却循环到 13:03（100 轮），12:16 之后仍去查已按计划收工的看守。**没有 10:50 被杀的 69065 证据。**
3. **重启风暴的真实代价**：10:50–13:03 DSH 每 ~10s 重启一次，调度任务 10 项延后（13:05 补投）、12:30 档在 13:02 才投递、slot3 `20261216-c27-dogtable-3shot` 至 15:27 仍 ready（发布侧遗留）；视频号登录在 12:15 窗口内未恢复（`still_auth_fail`，无人扫码/未落态），13:24–13:41 另一会话（9d95e6d2）重开登录页后扫码成功恢复，新看守 5512（deadline 18:15），slot1/2 已于 13:38–13:41 补发成功。
4. **13:03:15 起已稳定**：`ai.dsh.web` pid **87118**（13:03:15 启动，`--max-old-space-size=4096`，单实例）；`ai.dsh.restart-1045` / `ai.dsh.postrestart-1045` 均已不在 `launchctl list`；`~/.dsh/restart.log` 自 13:03:15 无新 start；`dsh_watch` 每 5 分钟稳定记录 87118。
5. **内存现状（15:52）**：pid 87118 RSS 在 **3.2–3.7GB** 高位震荡（15:07:08 `dsh_watch` 已发 urgent「内存逼近上限」3271MB；15:12 3327 / 15:17 3230 / 15:27 3628 / 15:48 3550 / 15:52 `ps` ≈3602MB；15:12–15:48 因 30min 去重 `ALERT_SUPPRESS`）。尚未 OOM、无新 FATAL；需值班/IT 评估是否低峰受控重启。初版「当前 2.4–2.9GB」已过时，作废。

## 2. 时间线（2026-12-18，都柏林）

| 时间 | 事件 | 证据 |
|---|---|---|
| 10:44–10:46:49 | 执行人 da742135 发 5 条 1min 预告（`session_send` 共耗时约 2m45s），错过原定 10:45:20 窗口 | da742135 会话日志 seq 637–649 |
| 10:50:14 | da742135 提交 `launchctl submit -l ai.dsh.restart-1045 ... /tmp/dsh-restart-1045.sh` 与 `-l ai.dsh.postrestart-1045 ... /tmp/dsh-postrestart-1045.sh`；当天首轮 kickstart 61906 → **81790**（heap 4096） | `/tmp/dsh-restart-1045.log`、da742135 seq 663–665 |
| 10:50:16 | da742135 本轮被自己触发的 kickstart 打断（`turns:{"1":"aborted"}`），**无人 `launchctl remove`** 两个 submit job | da742135 projcache/会话日志 |
| 10:50:14 起 | launchd 保活把一次性重启脚本每 ~10s 重跑 → 每轮 `kickstart -k`；**793 次**（10:50:14–13:03:04），连 `start-dsh.sh` 的起停日志都来不及写 | `/tmp/dsh-restart-1045.log`: 793 start / 793 kickstart；25 次 `Could not find service` 在 13:01–13:03 |
| 10:50:31–10:50:52 | 前三轮 postcheck 在 81790 存活期间采样：heap 4096、RSS 100→214→456MB、etime 00:17→00:38 → OK | `/tmp/dsh-postrestart-1045.log` |
| 10:51:03 | 81790 已被 10:50:54 的下一轮踢掉；postcheck 的 `ps -o` 拿到空 → `heap=none, RSS=0, etime=?` → **FAIL_NO_4096**（同类 66 轮） | 同上 |
| 10:50:30 | 独立脚本 `post-restart-check`（9d95e6d2，10:07:44 起等新 pid）核到 `watcher: alive(pid=69065)`、space=1、lock 有效、preflight LOGIN_REQUIRED；**10:50:38 正常结束** | `/tmp/post-restart-check-1045.log` |
| 10:50–12:15 | **看守 69065 持续存活**（12:14:23 #402 看守中 url=login）；audit 自动核对全程 `看守 69065=69065` | `state/sph-login-recover.log`、`state/audit/2026-12-18-1045-restart.md`、`state/login-health.log` 12:14:30 行 |
| 12:15:03 | 看守到 deadline：`WATCH_RESULT=still_auth_fail（到点仍未扫码，未补发；登录页保持打开）`、`LOCK expired（看守结束）` | `state/sph-login-recover.log` |
| 12:16:31 | `cleanup-1215` 按计划 `bootout+rm ai.videofanpai.sph-login-recover` 与 `ai.videofanpai.postrestart-check` | `/tmp/cleanup-launchd-1216.log`、`state/login-health.log` 12:16:31 行 |
| 12:16:32 | 仍在循环的 postcheck 首次记 `FAIL_WATCHER_DEAD`（查已到期/已 bootout 的 69065）→ 共 30 轮误报 | `/tmp/dsh-postrestart-1045.log`、audit 12:16:32 起 |
| 12:59–13:03 | 另一处置会话手动恢复：13:00:21 从 `~/dsh-gateway` cwd 手动起 `start-dsh.sh` 撞 `DSH_TOKEN in .env` 报错 rc=1（pid 84815）；13:01:11 手动起 86189；13:01–13:03 测试 `launchctl submit`；13:03:04 最后一轮 kickstart 报 `Could not find service`；**13:03:15 重新 bootstrap `ai.dsh.web` → 87118**；两个 loop job 已移除 | `~/.dsh/restart.log`、`/tmp/dsh_manual.log`、`/tmp/dsh-submittest.out`、`/tmp/dsh-restart-1045.log` 尾部 |
| 13:02:58 | 最后一次 postcheck（第 100 轮，new=86189）；POSTRESTART_EXECUTOR 停止 | `/tmp/dsh-postrestart-1045.log` |
| 13:24–13:41 | 另一会话（lead 9d95e6d2）重开登录页、出新码、13:41 扫码恢复，补发 slot1/2 成功，新看守 5512（deadline 18:15），lock 延到 18:20 | `state/login-health.log`、`state/sph-login-recover.log`、`state/alerts.log` |
| 15:07–15:52 | RSS 升破 3.2GB：15:07:08 urgent 3271MB（已发）；15:12/15:17/15:22/15:27/15:48 被去重压制；15:52 ≈3602MB；15:07 起另有 6 个「重启后核对异常」旧邮件补投新会话 + 多条全盘 grep（15:22 见 4 个 90%+ CPU） | `state/audit/dsh-watch.log`、`state/alerts.log` |

## 3. 证据要点

- **793 次重启循环**：`/tmp/dsh-restart-1045.log` `restart script start` 与 `kickstart gui` 各 793 条，间隔稳定 ~10s（launchd 默认 ThrottleInterval）。脚本正文只有「sleep 到目标时刻 → kickstart 一次」，无循环。
- **`man launchctl`（submit）**："A simple way of submitting a program to run without a configuration file. This mechanism also tells launchd to keep the program alive in the event of failure."
- **核对 job 同样被保活**：与 restart 同一次 bash 调用里提交了 `launchctl submit -l ai.dsh.postrestart-1045`；postcheck 脚本本身是 one-shot（等新 pid→sleep 10→查一次→失败时 alert 后退出），实际跑了 **100 轮**（4 OK / 66 FAIL_NO_4096 / 30 FAIL_WATCHER_DEAD），直到 13:03。失败轮因 `alert.py` IM 重试/邮件耗时长，轮距 30–90s。
- **看守存活证据（反驳初版）**：`grep` 结果显示 audit 10:50:31–12:14:30 全部 `看守 69065=69065`；`state/sph-login-recover.log` 12:14:23 `#402 看守中`、12:15:03 `WATCH_RESULT=still_auth_fail`；`/tmp/cleanup-launchd-1216.log` 12:16:31 bootout。**没有 10:50 被杀的证据**（`launchctl kickstart -k ai.dsh.web` 只杀 `ai.dsh.web` job；09:23 那次被杀的是 nohup 看守 52375，不是这个 LaunchAgent）。
- **启动风暴规模**：`~/dsh-gateway/web-3080.log` 787 条 `dsh web: listening`；无新 OOM/FATAL（最近仍为 07:34）；`DSH_TOKEN` 报错仅 1 次（13:00:21，cwd=~/dsh-gateway 的手动启动）。
- **核对结果分布**（`/tmp/dsh-postrestart-1045.log`）：OK 4、FAIL_NO_4096 66、FAIL_WATCHER_DEAD 30。
- **执行人自断**：da742135 `sessionToolsReceipts.turns["1"]="aborted"`、最后 bash 调用 10:50:16；因此没有人工收尾，循环持续到 12:59 被另一会话发现。

## 4. 当前状态（2026-12-18 15:52 实测）

- `ps`: 仅 1 个 `dsh --profile web`：**pid 87118**，etime ~2:49，RSS **≈3602MB**（15:48 dsh_watch 3550MB），`--max-old-space-size=4096`，cwd `/Users/yimingliu`；CPU 100%+（多会话并发）。
- `launchctl list`：`ai.dsh.web`=87113（node 87118）；**无** `ai.dsh.restart-1045` / `ai.dsh.postrestart-1045`。
- `~/.dsh/restart.log` 末 2 行：13:00:21 exit rc=1（手动 cwd 错误）、13:03:15 start；之后无新 start。
- `dsh_watch`：`dsh-watch-state.json` 正常更新；15:48:04 `pid=87118 etime=02:44:49 rss=3550.0MB`（urgent 被去重）；无 OOM/FATAL。
- 调度：15:30–18:40 任务均在表；18:00 三项 lastDelivery 仍为 12-17（今晚待发，未丢）；14:40 登录保活心跳按时投递（14:40:31）。
- 遗留（非 10:45 核对本身）：12:30 档 slot3 `20261216-c27-dogtable-3shot` 至 14:49 仍 ready（14:49 告警；发布侧）；`调度投递延迟 28 项` 待收口；视频号登录/补发由 9d95e6d2 于 13:41 恢复，但 12:15 窗口内未恢复的原因=窗口内无人扫码落态（非看守丢失）。

## 5. 根因归类与防复发（建议 IT/开发部落实）

1. **禁止把一次性动作交给 `launchctl submit`**：submit = KeepAlive，退出即重跑。受控重启应使用独立 LaunchAgent（`RunAtLoad=true`、`KeepAlive=false`），或 submit 后立刻 `launchctl remove`；脚本内加一次性 guard：
   - `[ $((NOW - TARGET)) -gt 120 ] && exit 0`（过期不执行）；
   - 锁文件防重入；执行前核对当前 pid 与目标 pid；
   - 一次性核对脚本同样要自带 deadline（如 10 分钟无结果即退出）+ 一次性 guard，不能依赖 submit 生命周期。
2. **核对脚本去掉瞬时 pid 竞态**：先确认单实例且连续 2–3 次采样 pid 不变，再判 heap；`heap=none` 要区分「进程已退出/竞态」与「缺 4096」；测到旧 pid 退出标 `RETRY_RACE` 而非 `FAIL_NO_4096`。
3. **看守是独立 LaunchAgent，重启风暴下会存活**（本次 69065 活过 793 次 kickstart）；但 `cleanup-1215` 在 12:15 deadline 后按计划 bootout 看守属正常收工——核对脚本的窗口不要跨过 deadline，否则会把正常收工误报成 `WATCHER_DEAD`。09:23 的教训只针对 nohup 看守 52375；后续受控重启仍要核「看守是否独立 LaunchAgent、是否在 deadline 内」。
4. **`.env` 陷阱**：`~/dsh-gateway/.env` 的 `DSH_TOKEN` 只在「cwd=~/dsh-gateway 手动起 dsh」时被拒（`dsh-app-boot` 拒绝在 project .env 放 bootstrap 变量）；launchd 正常 cwd=`/Users/yimingliu` 不受影响。建议 Caddy 用独立 env 文件（`docker compose --env-file`）或规定不得在 gateway 目录起 dsh。
5. **告警风暴/内存治理**：10:50–13:03 的异常每轮都发 urgent 邮件 → 13:04 一次补投创建 10+ 新会话；15:07 起 6 个旧告警补投新会话 + 全盘 grep，把 RSS 从 2.6GB 推到 3.6GB（grep-watch 13:59/14:24 已 kill，见 `2026-12-18-1355-runaway-grep-kill.md`）。重启核对应固定单一执行会话；告警正文直接带 session id，接收方不得再 `list_sessions`；同一异常 30min 去重覆盖所有级别。

## 6. 更正与协同记录

- **15:39 lead session-86f83ba0 指出冲突**：`post-restart-check` 10:50:30 记 `watcher: alive(pid=69065)`；audit 10:50–12:14:30 全程 `69065=69065`、12:16:32 才 DEAD；`cleanup-1215` 12:16 自动 bootout。**15:40–15:50 复核全部证据，确认 86f83ba0 正确、初版结论作废**：69 065 不是 10:50 被杀；`FAIL_WATCHER_DEAD` 是核对 job 循环超窗的误报。
- **本会话改动（我写的，避免双写）**：`2026-12-18-1045-restart-postmortem.md`（本文件，15:55 更正版）；`2026-12-18-1045-restart.md` 末尾 §9（已按更正修正）；`state/alerts.log` 15:00 收口行 + 15:55 更正行；`/tmp/dsh-restart-1045.sh` 15:00 加 guard（原文件备份 `/tmp/dsh-restart-1045.sh.orig-20261218-1455`；86f83ba0 已归档为 `dsh-restart-1045.orig.sh` / `dsh-restart-1045.guarded.sh`）。
- **未写**：`2026-12-18-1045-restart-verify.md`（86f83ba0 的 subagent 写）、`~/dsh-gateway/scripts/dsh-restart-once.sh`（86f83ba0 写/待写）。本会话不碰这两处。
- 建议后续以 86f83ba0 的独立核验为准交叉复核本文件；如再有冲突以原始时间戳日志（`sph-login-recover.log`、`dsh-restart-1045.log`、`dsh-postrestart-1045.log`、`cleanup-launchd-1216.log`）为准。

## 7. 15:27–15:52 后续观察（非 10:45 事件本身）

- 15:07:08 `dsh_watch` 报 **urgent「DSH web 内存逼近上限」RSS 3271MB**（已发）；15:12 3327 / 15:17 3230 / 15:27 3628 / 15:48 3550 / 15:52 `ps`≈3602MB；15:12–15:48 因 30min 去重被 `ALERT_SUPPRESS`。
- 尚未 OOM；heap 上限 4096MB。已进入 10:20 告警轮记录过的 3.4–3.5GB 高位区。
- 同时 15:07 起 6 个「重启后核对异常」旧告警邮件补投创建新会话 + 多条全盘 grep（15:22 见 4 个 90%+ CPU grep，grep-watch 会 kill）。这是「异常告警→新会话→grep/读大文件→内存再涨」的正反馈，与 09:30/10:20 两轮同型。
- 建议：由值班/IT 评估 15:30–18:00 间是否做一次**单执行人、直接 `launchctl kickstart -k gui/502/ai.dsh.web`** 的受控重启（不要 submit；重启前核提交单与 GPU/发布在飞；重启后核看守 5512、ego space、lock、preflight、16:15/16:30/17:30/18:00 任务）；否则至少在 3.2GB 持续期间暂停新告警会话/禁 list_sessions。本会话不自行重启。

## 8. 本次动作

- 只读核验上述证据；未重启、未改 DSH/插件/`start-dsh.sh`/`dsh_watch.py`/`alert.py`。
- 给 `/tmp/dsh-restart-1045.sh` 加「过期>120s 拒绝执行」guard（原文件备份 `/tmp/dsh-restart-1045.sh.orig-20261218-1455`）。
- 追加/更正：本文件（15:55）；`state/audit/2026-12-18-1045-restart.md` §9；`state/alerts.log` 收口 + 更正行。

done: 复盘（已更正 69065 结论）落盘；主审计 §9 修正；alerts.log 追加收口+更正；/tmp 脚本加 guard 并留原备份；与 86f83ba0 对齐分工（不双写 verify/dsh-restart-once.sh）。
open: 内存 3.2–3.7GB 高位（15:07 urgent、15:12 起去重压制）；12:30 slot3 应发未发；调度延迟 28 项；submit 规范/核对竞态待 IT 固化；12:15 窗口内登录未恢复（无人扫码）需发布/值班复盘。
next: 值班/IT 决定是否低峰单执行人受控重启（直接 kickstart、勿 submit；重启后核看守 5512 与 16:15/16:30/18:00 及 18:20 lock）；发布侧处置 slot3；86f83ba0 完成 verify + restart-once 工具后与本复盘交叉核对。

## 9. 事实更正（lead session-d5be4990，2026-12-18 16:24，只读复核）

- 更正 §1.2 / §3 中「10:50:14 第一次 kickstart 把看守 69065 连带杀掉」：**不成立**。证据：
  1. `state/audit/2026-12-18-1045-restart.md` 的 100 轮核对里，`看守 69065=69065` 连续 **70 轮**（10:50:31–12:14:30），`看守 69065=DEAD` 才 **30 轮**（12:16:32 起）；11:05 那封告警正文本身就是 `watcher=69065`。
  2. `state/sph-login-recover.log`：10:50–12:14 持续 `#N 看守中`（12:14:23 #402 仍在），**12:15:03 `WATCH_RESULT=still_auth_fail` + `LOCK expired（看守结束）`** 才退出——与 lock `expires=12:15:03` 完全一致。
- 因此：`FAIL_WATCHER_DEAD`（12:16–13:02 的 30 轮）是核对脚本**硬编码 `pgrep -f sph_login_recover.py`、不看 deadline** 导致的到点误报（看守按设计在 12:15 正常退出），不是重启杀看守。11:05 告警的 `FAIL_NO_4096` 才是真异常（submit 循环导致 `ps` 竞态，§1.1 结论不变）。
- 09:23 被 kickstart 杀掉的是 nohup 看守 52375；09:51 改用 LaunchAgent 起的 69065 在 10:45 这次重启中**存活到 deadline**，说明 LaunchAgent 看守方案本身有效。
- 盘点影响：10:45 事件中实际损失是 DSH 被循环重启 793 次（10:50–13:03）、12:15 前视频号未恢复、12:30 档无法按点发；**不是**「看守被杀后无人拉起」。

## 10. 加固复核（lead，16:35；`.env` → `caddy.env` 已落地）

- 15:17–15:22 已在 `~/dsh-gateway` 落地并复核通过：`.env` 删除、token 改 `caddy.env`（600）+ `docker-compose.yml` `env_file: ./caddy.env`；`start-dsh.sh` 只写 `caddy.env`；新增 `restart-dsh.sh`（统一 `launchctl kickstart -k` + 90s 节流 + 验活）；备份 `*.bak-20261218-envfix`。
- 复核：`bash -n` OK；`docker compose config` 含 DSH_TOKEN；运行中 Caddy 的 DSH_TOKEN 前 8 位与 `caddy.env` 一致；无 `ai.dsh.*-1045` job；`/tmp/dsh-restart-1045.sh` 过期 guard 生效；`ai.dsh.web` runs=1。
- 因此 §6 P0 的「从 gateway 目录手动跑会读 .env」为历史风险（`.env` 已不存在）；仍建议手动起前 `cd ~`（`start-dsh.sh` 尚未加 `cd "$HOME"`）。
- 未验证：新启动路径未经过一次真实重启；下次重启后核 `docker inspect dsh-caddy` 的 token 与新日志 token 前 8 位一致。
- 16:05–16:42 实况：pid 87118 单实例（etime 3:39，RSS 3.58–3.83GB，heap 4096）；12:30 slot3 已 published（15:48:15 补发）；16:39 又一轮 urgent RSS 3701MB。
- 详见 `state/audit/2026-12-18-1605-dsh-restart-hardening.md`。

## 8. 独立复核（2026-12-18 16:55，lead，11:35 邮件轮）

- **独立复现 `launchctl submit` 语义**：15:27 提交一次性 `echo` job → 24s 内运行 3 次（15:27:03 / 15:27:13 / 15:27:23，pid 不同、ppid=1，间隔 10s）；`launchctl remove` 后 12s 无新运行（`/tmp/diag-submitcheck.out`）。确认「submit=KeepAlive 重跑」就是 10:50–13:03 根因，且单次 kickstart 不会产生循环。
- **告警→会话放大规模**（15:48 实查 IM 工作区）：会话总数 672；10:50 后新建 **228** 个；正文含「10:45 重启后核对异常」者 **166** 个（含该告警文本的会话语料，非仅标题）。与 96 条 POSTRESTART + 飞书兜底邮件吻合，是 13:18 load 44.9 与内存高位的主因之一。
- **16:39–16:54 复核**：`ai.dsh.web` 单实例 pid 87118（13:03:15 起）；无 `restart-1045` / `postrestart-1045` / `submittest` 残留 job；`/tmp/dsh-restart-1045.sh` 与 `/tmp/dsh-postrestart-1045.sh` 均已带一次性 guard；`~/.dsh/restart.log` 自 13:03:15 无新 start。
- **RSS/CPU**：16:39–16:54 在 3.5–3.6GB / 100–294% 波动（`dsh_watch` 16:08、16:33 urgent）。18:00 发布前应做一次单执行人受控重启（直接 `launchctl kickstart -k gui/502/ai.dsh.web`，或 `RunAtLoad=true`+`KeepAlive=false` plist；**勿 submit**），窗口避开 17:30 / 17:50 / 18:00。
- **更正确认**：`FAIL_WATCHER_DEAD` 30 轮（12:16:32–13:02:58）是看守 69065 按 12:15 deadline 正常收工后核对 job 仍循环产生的误报；10:50–12:14 全程 `看守 69065=69065`（70 轮），未被重启杀死。
- 本会话只读核验 + 独立复现 + 追加本复核；未重启、未改发布/脚本/配置。

## 11. 17:25 收口补正（lead，13:01 邮件轮；独立核对 13:01 告警）

- **看守 5512 已随恢复退出，不再活到 18:15**：`state/sph-login-recover.log` 13:37:03 `LOGIN_RECOVERED` → 13:38:33/13:39:59 补发 slot1/2 → 13:41:03 `REPUBLISH_RESULT slot1=ok,slot2=ok` + `LOCK expired（看守结束）`；`launchctl print gui/502/ai.videofanpai.sph-login-recover` = `state = not running`（runs=1 / exit 0）；`state/locks/sph-login-owner.lock` 末条 `expires=2026-12-18T13:41:03+00:00`。故本文前文中「新看守 5512（deadline 18:15）/ lock 延到 18:20」是恢复前状态，**现已不成立**；18:00 前没有自动出码看守，安全网 = 17:30 preflight + 17:50 precheck + 18:00 发布；若 17:30 自检失效，需临时重启看守/出新码。
- **17:00 实核**：DSH 仍 pid 87118（etime 03:57，heap 4096；17:21 RSS 3925MB → 17:25 GC 回落 2816MB）；`launchctl list` 无 `restart-1045/postrestart-1045/submittest`；`.env` 仍不存在、`caddy.env` 600、`docker compose config` 含 DSH_TOKEN；`start-dsh.sh` `bash -n` OK。
- **12-18 发布终态**：`verify_platforms.py --day 2026-12-18 --no-email` = **已发布 3 / 三平台未齐 0 / ALL_OK**；slot1/2/3 published，slot4 `c25-orange-3shot`、slot5 `dance-rabbit-mei-v15` ready；`daily_publish --precheck` = 2 条可发/0 坏；18:00 发布、17:30 自检、17:50 预检、18:40 核对、会计周结均在表。
- **残留风险**：RSS 3.5–3.9GB 大幅摆动；15:07 起内存 urgent 多次 `IM=fail MAIL=fail`（Gmail 日额度 550 5.4.5 耗尽），值班可能未收到；12:30 slot3 迟发 **3h18m**（15:48:15 补发，已 ALL_OK）。若做受控重启：等 17:30 自检落盘后、17:50 前由**单一执行人**直接 `launchctl kickstart -k gui/502/ai.dsh.web`（勿 submit），重启后核新 pid+4096、preflight、caddy token 前 8 位、18:00 任务 armed；否则等 18:40 核对后再评估。
