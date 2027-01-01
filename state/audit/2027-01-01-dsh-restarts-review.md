# DSH 01-01 重启复盘（11:30 / 20:15）+ 保护窗与提前通知修复（IT 20:33）

## 实核：今日重启 = 2 次（受控），无 OOM/cron/auto-update
| 时间 | 触发 | 旧→新 pid | 重启前 RSS | 依据 |
|---|---|---|---|---|
| **11:31:05Z** | LaunchAgent `ai.videostats.dsh-restart-1130`（IT） | 21591→**86157** | 3068MB（10:27 峰 3583 >3.5） | `~/.dsh/restart.log` L858 |
| **20:16:13Z** | LaunchAgent `ai.videostats.dsh-restart-0115b`（IT；20:06 我清 done 标志开启 20:15 槽） | 86157→**37669** | 3194MB（20:04 3213 urgent） | `~/.dsh/restart.log` L860 |
| 20:24 备用槽 | 同上 | — | — | `DONE already (skip)` 无第三次 |
- **无 OOM / 无 cron / 无自动 update**：`restart.log` 两次均为 `start-dsh.sh (launchd) start` 且由我们的 `restart-dsh.sh`（kickstart）触发（脚本日志 131/141 行 rc=0）；dsh_watch 20:20 报「重启了」是检测结果非触发源。**"3 次"疑为把 20:24 fallback 槽算入；实际 2 次**（若还要查更早时段可再核 `~/.dsh/restart.log` 全日只有这两行）。
- **11:30 与 20:15 同一触发族**：都是 **IT 排的 LaunchAgent + RSS 依据**（11:30：10:27 峰 3583 >3.5 的提前单点；20:15：20:04 RSS 3213 urgent + "20:15 按惯例"）。不是自动更新、不是 OOM 恢复。

## 为什么杀了夜班 timer/链
- `launchctl kickstart -k ai.dsh.web` 替换 DSH 进程树 → **会话内 `bash -c sleep`/timer、会话子链**随 DSH 进程组被终止（20:17 timer、e0102/e0103 链）；**LaunchAgent 与 ppid=1 的脱离链不受影响**（sph 看守 85634 存活；渲染链 ppid=1 存活）。20:15 预告只提前 60s（20:15:01 飞书），20:18 steer 任务在重启后才跑 → 夜班来不及收尾；已恢复/去重，cat/wish 延迟 ~40min。

## 修复（已落，`scripts/dsh_restart_2205.sh`）
1. **保护窗 guard**（命中即跳过 + 飞书 normal「DSH 重启跳过（保护窗）」，等下一安全槽）：**12:20–12:30 / 17:50–18:00 / 19:45–20:15 / 22:20–23:00**（含边界）；`DSH_RESTART_FORCE=1` 仅 >3.5 紧急且已通知值班+夜班时用。单测 11:30 SAFE / 12:20 阻 / 20:15 阻 / 20:45 SAFE / 22:20 阻。
2. **提前通知 5min**：`DSH_RESTART_LEAD` 默认 **300s**（原 60s）；飞书 normal 文案含 RSS/lead/保护窗；值班/夜班收尾窗口 5min。
3. **槽位新规**：优先 **11:30** 或 **20:45–21:30**（避 20:30–20:40 快照；不再用 20:15 槽）。配套 SOP：重启槽前 5min 由 DSH 调度任务 `session_send(steer)` **值班+夜班**「5min 后 DSH 重启，请收尾 timer/链/存状态」；重启后再 steer 一次确认。
4. 会话内关键 timer 建议迁 LaunchAgent 或写状态（夜班侧），避免再被 DSH 重启打断。

## 现状
- DSH pid 37669（20:16 起）；30 launchd；sph 看守 85634 存活；21:xx 后无重启计划（下次按新规 11:30 / 20:45）。
