# 12:27「DSH web 重启了（pid 56047 → 59938）」告警 · 核验与收口

- 告警：`2026-12-18T12:27:56+00:00` urgent（`state/alerts.log` 第 626 行）；`dsh_watch` 5 分钟轮询发现 pid 变化；本会话 lead（`session-b7beb4ae`，email 轮）约 14:02 才收到这封补投邮件（当时邮件→新会话风暴已把告警邮件积压）。
- 结论：**不是 OOM、不是 dyld、也不是一次独立的手动 restart**；它是 10:45 受控重启事故（「重启风暴」）中的一次循环。根因已由 lead `28adf745` 定位，见 `state/audit/2026-12-18-1045-restart-postmortem.md`。

## 1. 证据（三条对齐）

1. **kickstart 风暴**：`state/audit/2026-12-18-1045-restart-evidence/dsh-restart-1045.log`（原 `/tmp/dsh-restart-1045.log`）在 12:27:01 / 12:27:11 / 12:27:21 / 12:27:31 / 12:27:41 / 12:27:51 连续 `kickstart gui/502/ai.dsh.web`；`~/.dsh/restart.log` 同一时段 12:22:09–12:28:52 每 ~10s 一条 `start-dsh.sh (launchd) start`。
2. **web 日志无崩溃证据**：`~/dsh-gateway/web-3080.log` 中 pid 56047 在 L7794、pid 59938 在 L7884；两 pid 之间共 **35 次** `dsh web: listening`，**0 条** FATAL / OOM / `Library not loaded` / `Error:`。即每个新进程「刚 listening 就被下一轮 `kickstart -k` 踢掉」，与告警里 `etime=00:15` 完全吻合。
3. **整场风暴**：10:50:14–13:03:04，一次性脚本被 `launchctl submit` 保活重跑 **793 次**（每 ~10s 一次 `kickstart -k`）；12:27 的 56047→59938 只是其中一次换 pid。13:03:15 起 `pid 87118`（`--max-old-space-size=4096`、单实例）稳定，此后 `restart.log` 无新 restart。

## 2. 影响与当前状态（2026-12-18 16:03 实测）

- 停机/重启风暴的下游影响由其他会话处置：13:05 调度补投 10 条；12:30 档等延误（slot3 `20261216-c27-dogtable-3shot` 15:53 已 published）；调度延迟 30 项待收口；视频号登录 13:24–13:41 已恢复（新看守 5512，deadline 18:15）。
- 当前进程：`pid 87118`，etime `02:59`，RSS **3.65GB**（`3,828,488KB`，`--max-old-space-size=4096`），单实例，load ~5.0。15:07:08 / 15:37:20 两条 urgent「DSH web 内存逼近上限」已留档，但 **IM/MAIL 均失败**（Gmail 日发信额度 15:02 起耗尽；IM 投递未成功），所以这两条 urgent 未触达值班；lead `28adf745` / `9d95e6d2` 在盯内存、未重启。
- 16:23 复核：仍 `pid 87118`（etime 03:20、RSS 3.74GB；16:14 曾 GC 回 1.23GB 再升回 3.59GB），`restart.log` 无新行；16:08 又一条 urgent「内存逼近上限」仍 IM/MAIL 失败（30min 去重窗后再次触发）。
- 建议：值班/IT 按 `2026-12-18-restart-inflight-checklist.md` 评估 **18:00 前单执行人受控重启**（直接 `launchctl kickstart -k gui/502/ai.dsh.web`，**禁止 `launchctl submit`**；重启后立即恢复 `ai.videofanpai.sph-login-recover` 并核 16:15/16:30/17:30/18:00 任务与 `schedule.json` armed）；同时尽快恢复告警可达性（Gmail 额度/飞书通道）。

## 3. 本会话动作与边界

- 只读核验告警 56047→59938 与 web 日志/风暴日志/restart.log；**未重启、未改 DSH/start-dsh.sh/dsh_watch.py/alert.py/notify_*、未删会话**。
- 未重复发飞书/邮件（假期模式只报异常，且本告警与已收口事故同源）；仅追加 `state/alerts.log` 收口行。
- 防复发项（`launchctl submit` 模板、`alert.py` 同题去重、`notify_email.py` 加 `Auto-Submitted`、`start-dsh.sh` 改 `caddy.env`、核对脚本 pid 竞态）已由 `28adf745` / `803394ea` / `9d95e6d2` / `be9ec666` 等会话推进，见对应 audit 文件。

done: 新增本核验记录；`state/alerts.log` 追加 12:27 告警收口行；核实 = 重启风暴一次循环（793 次 kickstart 之一），非 OOM/dyld。
open: 当前 RSS 3.65GB 的受控重启时机（28adf745/9d95e6d2）；告警 IM/MAIL 可达性（Gmail 额度耗尽 + IM 失败）；调度延迟 30 项收口。
next: 值班/IT 在 18:00 前评估单执行人受控重启；恢复告警通道后复测邮件/飞书。
