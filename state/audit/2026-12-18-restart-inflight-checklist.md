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
