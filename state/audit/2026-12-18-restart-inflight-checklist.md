# 受控重启「在飞检查清单」（2026-12-18，开发部；给 IT：04:30 定点重启 / RSS>3.2GB 受控重启）

> 目的：重启前 1 分钟确认没有「正在写入/正在发布」的动作被打断（DSH OOM 已致 21:40–06:10 投递积压 → 07:09 补投；受控重启必须避开在飞）

## A. 进程（`ps -Ao pid,ppid,pcpu,etime,command | grep -E '...'`）
1. 发布：`daily_publish.py` / `publish_platform.py` / `publish_sph_api.py` / `publish_all.py`
2. 采集：`collect_*` / `sync_company.py` / `sph_stats_api.py` / `platform_keepalive.py` / `heartbeat.py`
3. 渲染/出片：`tela` / `h3_audio_drive` / `cards_render` / `ffmpeg` / `finish_longform` / `tela_assemble`
4. 判点/快照：`views_12h_snapshot.py` / `check_12h.py` / `audit_backend_count.py`
5. ASR：`whisperq.py` / `asr_remote`（5090 远端，本机无进程时不算在飞）

## B. 锁/状态文件
- `state/locks/publish-<day>-slot<N>.lock`（当天未释放 = 正在/僵锁）
- `state/locks/decisions.lock`｜`state/linseek-cost.json.lock`
- GPU 占卡：`gpu_gate.py status` 的 `"held": true`（持有者/pid）
- 队列 status：当天队列里 `status==ready/pending` 且到了档期 ±10min（发布在飞）
- `state/views-12h.log` 最近一行（快照是否正在跑）

## C. 条件准
- **任一 A/B 命中 → 跳过本次重启**（`dsh_watch` 记「SKIP_BUSY」+ 追加到 `state/audit/2026-12-18-restart-decisions.json`），等 5–10min 再判
- 04:30 时段典型在飞：**pilot/长口播 渲染**（GPU）、`collect`（05:00 前）、无发布、无 12h 快照（06:05/06:10 在重启后）
- 重启后必须核：`~/.dsh/storages/schedule.json` 12:30/18:00/10:15 任务 armed；`preflight_sph`（扫后）；`queue_audit`

## D. 重启窗口建议
- 04:30（谷值，无条件准；在飞则 skip，观察 3 天）｜09:20 受控重启（IT 执行；提前 1min 通知；~20s）
- 09:20 前后 5min 不排 DSH 依赖动作（发布/建队/判点已避开；09:15 看守与 IT 对齐）

## 复现命令（一键看）
```bash
ps -Ao pid,pcpu,etime,command | grep -E 'daily_publish|publish_platform|publish_sph_api|collect_|tela|h3_audio_drive|ffmpeg|views_12h_snapshot|check_12h|audit_backend' | grep -v grep
python3 scripts/gpu_gate.py status
ls -t state/locks/publish-*.lock | head -3
```


## 09:23 重启补记（2026-12-18，IT）
- `launchctl kickstart -k gui/501/ai.dsh.web` **会连带杀掉 nohup PPID=1 的 `sph_login_recover.py` 看守**（09:23:02 实测：52375 消失；ego space 196 仍在、登录页在）。
- 新规矩：**扫码看守改用 `scripts/start_sph_login_watch.sh --deadline ... --publish-start ...`**（内部 `launchctl submit -l ai.videostats.sph-login-watch`，独立 launchd job，不在 ai.dsh.web job 内，DSH 重启不会杀）。
- 重启后立刻核：`pgrep -fl sph_login_recover`（不在就按上面命令重起）、`ego_spaces` 里 `sph-login-qr` 在、`state/locks/sph-login-owner.lock` 的 expires 未清、preflight + 立即出新码。
- 09:23 重启后现状：新 pid 61906（带 `--max-old-space-size=4096`）、restart.log 有 `09:23:02 start`、dsh_watch 09:23:55 记 `restart detected 32781->61906`、看守已由 9d95e6d2 重起（pid 69065，--deadline 12:15）。

## 10:50–13:03 重启风暴教训（2026-12-18，lead session-c95bad37；详见 `state/audit/2026-12-18-1045-postrestart-storm.md`）
- **`launchctl submit` 建的是 KeepAlive job**：命令退出后 launchd 每 ~10s 重跑（实测提交 `test.oneshot.check`，12s 内 `runs=2`、`launchctl print` 显示 `properties = keepalive`）。**一次性脚本（重启/核对/告警）禁止 submit**；要重启就直接单次 `launchctl kickstart -k gui/$(id -u)/ai.dsh.web`，或用 `KeepAlive=false` + `RunAtLoad=true` 的 plist。
- 10:45 执行人 `da742135` 用 `launchctl submit` 提交「一次性」restart + postcheck 脚本 → **10:50:14–13:03:15 每 ~10s 踢一次 DSH（771 次 start）**；postcheck 66 次 `FAIL_NO_4096`（采样 pid 在 `ps` 前已死）+ 30 次 `FAIL_WATCHER_DEAD`（12:15 看守/lock 正常到期、12:16 cleanup 后仍沿用旧判据）→ **96 封同题告警**。
- **清理 submit job 必须与 LaunchAgent 一起**：`launchctl remove <label>`；cleanup 脚本先 `launchctl list | grep` 列出本轮新增 job 再逐个 remove。
- 长跑看守若用 submit，必须 **退出时自删 job**（`scripts/start_sph_login_watch.sh` 已改为 wrapper `launchctl remove`；实测到点/退出后 job 消失，不再每 10s 空转）。
- postcheck 规矩：绑定本次 restart（`restart.log` 新 start + pid + 同一条命令里取 heap/RSS）；首次 OK 或 T+15min 自停；状态变化才告警（同题去重）；看到「10s 一个 pid」先判重启风暴并 `launchctl list` 找 rogue job，不要继续按旧判据刷告警。
- 手动启动 DSH 走 `launchctl kickstart`（WorkingDirectory=`~`）；从 `~/dsh-gateway` 作 cwd 启动会读该目录 `.env` 的 `DSH_TOKEN` 并 `rc=1`（DSH_ 前缀只允许启动环境设置）。

## 10:45 事故补记（2026-12-18 15:45，lead 实查；详见 `state/audit/2026-12-18-1045-restart-postmortem.md`）

- **血泪教训：本机 `launchctl submit` 的一次性 job 会被 launchd 每 ~10s 反复拉起（不是一次性）。** 实证：`ai.dsh.submittest`（`echo ok; sleep 2; echo done`）10:40:53→13:03:06 跑了 **840 次**；`ai.dsh.restart-1045` 10:50:14→13:03:04 跑了 **794 次**，每次都 `kickstart -k ai.dsh.web` → DSH 连续 2h13m「刚起就被杀」，770 次 start、768 个实例没打印出 token；核对脚本同步重复 100 次、发 96 条「10:45 重启后核对异常」告警。三 job 13:03:12 才被 remove。
- **受控重启只许这两种方式**：① 直接 `launchctl kickstart -k gui/$(id -u)/ai.dsh.web`（一步，不在循环里）；② 一次性 plist（`RunAtLoad=true`、`KeepAlive=false`）+ `launchctl bootstrap gui/$(id -u) <plist>`；**禁止 `launchctl submit` 跑重启/核对脚本**。重启前 `launchctl list | grep -E 'restart|postrestart|submittest'` 确认无残留；脚本必须带一次性闸（`.done` 标记）。
- **手动起 DSH 先 `cd ~`**：从 `~/dsh-gateway` 目录手动跑 `start-dsh.sh`/`dsh` 会读 `~/dsh-gateway/.env` 的 `DSH_TOKEN` → DSH 报 bootstrap-only 错并退出（12:59 实测 rc=1）。launchd 正常启动 cwd=`~`，不读该 `.env`；`~/dsh-gateway/.env` 是给 Caddy docker compose 用的。
- **核对口径**：新 pid 稳定 ≥60s 再判 `--max-old-space-size=4096`；`ps -o command= -p <pid>` 取空 → 判「pid 已换/已退出」不是 `FAIL_NO_4096`；看守 69065 的 deadline=12:15，**12:16 起 DEAD 是预期**；同题告警 30min 去重、连续失败 N 次只升级一次。
- **重启窗口避开**：15:30/15:40 采集类、17:30 登录自检、17:50 队列预检、18:00 发布、18:40 齐发核对（宁可等窗口，也别在 18:00 前 1h 内反复踢）。
- **本次后果**：12:30 档 slot3 `20261216-c27-dogtable-3shot` 迟发，**15:48:15 已补发**；DSH 13:03:15 起 pid 87118 稳定；15:30–15:58 RSS 3.4–3.7GB（>3.5 提前线，18:00 前注意受控重启窗口）。

### 16:35 加固补记（`.env`→`caddy.env`，lead 复核）
- 15:17–15:22 已落地：`~/dsh-gateway/.env` 删除；token 改 `caddy.env`（600）+ `docker-compose.yml` `env_file: ./caddy.env`；`start-dsh.sh` 只写 caddy.env；新增 `restart-dsh.sh`（统一 `launchctl kickstart -k` + 90s 节流 + 验活）。
- 复核：`docker compose config` 含 DSH_TOKEN；运行中 Caddy token 与 caddy.env 前 8 位一致；无 `ai.dsh.*-1045` job；`/tmp/dsh-restart-1045.sh` 过期 guard 生效。详见 `2026-12-18-1605-dsh-restart-hardening.md`。
- 上面「从 gateway 目录手动跑会读 .env」仅适用于 15:17 之前；现在 `.env` 不存在，仍建议手动起前 `cd ~`（`start-dsh.sh` 尚未 `cd "$HOME"`）。
- 新启动路径尚未经真实重启演练；下次重启后核 Caddy token == 新日志 token 前 8 位。

### 17:10 补记（dsh-email 积压回放，lead session-d05182b4）
- **重启前先看** `~/.dsh/integrations/dsh-email/bots/email_20ddfbb0946a15d2d0b69a54/state.json` 的 `pendingMessages`：这是「会话忙时排队」的入站邮件（重启时 dsh-im text bridge 会 `recoverPendingMessages()` 重放，见 `@xmanrui/dsh-im/src/channels/shared/text-harness-bridge.mjs:305,826`）。17:08 实测 **pending=13**（全为 10:51–13:03 重启风暴的旧告警；13:02 起 58→13 持续排空，17:00–17:08 仍有 85 个旧告警会话活跃，41《10:45 重启后核对异常》+38《!! 飞书通道失效》）。
- **若在 pending>0 时重启，旧告警会再回放一波**（约 0.4–0.6 封/min 排空）。优先等 pending=0；若必须马上重启：先停 DSH → `cp state.json state.json.bak-<ts>` → 把 `pendingMessages` 置空（`deferred` 136 条是 Gmail 额度耗尽后发不出的回信，可按需清/留）→ `launchctl kickstart -k gui/$(id -u)/ai.dsh.web` → 起后核 pending 不增长、无旧告警新会话。
- 通道现状：Gmail 日发信额度 15:32 起耗尽（`550 5.4.5`），今天 email 只能收不能发；飞书 16:13 曾 `HTTP 502/15s 超时`、16:17 复投成功；今日告警兜底只剩飞书+日志（见 `2026-12-18-email-alert-session-storm.md`、`2026-12-18-1535-mail-im-alert-gap.md`）。本会话只读核验，未重启/未改队列/未改脚本。
