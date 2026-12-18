# 告警/会话风暴观察（2026-12-18 15:00–16:50，IM 11:40 邮件轮）

> 关联：`2026-12-18-1045-restart-postmortem.md`（根因与收口）、`2026-12-18-1045-restart.md`（100 轮原始核对）、`state/audit/evidence-20261218-alertstorm/`。
> 本文件只记录 10:45 事件的下游观测与独立复核，不改前面的结论。

## 1. 复核结论（与 15:55 更正版一致）

- **11:40 邮件**（`new=22153`，`FAIL_NO_4096`，`watcher=69065`）与 11:06 邮件同源：10:45 的 one-shot 重启脚本被 `launchctl submit` 保活，每 ~10s 重跑一次 `kickstart -k`；10:50:14–13:03:04 共 **793 次** kickstart、**772 次** `start-dsh.sh`；`FAIL_NO_4096` 是核对脚本「先抓 pid → sleep 10s → 再查」的 `ps` 竞态（进程已被下一轮踢掉），`--max-old-space-size=4096` 始终在。
- **看守 69065 不是被 10:50 重启杀掉的**：audit 中 `看守 69065=69065` 连续 70 轮（10:50:31–12:14:30），`DEAD` 从 12:16:32 起（30 轮）；`sph-login-recover.log` 12:14:23 `#402 看守中`、12:15:03 `WATCH_RESULT=still_auth_fail` 到点收工，12:16 cleanup bootout。`FAIL_WATCHER_DEAD` 是核对 job 跨过 deadline 的误报。
- 13:03:15 重新 bootstrap `ai.dsh.web` → pid **87118**（4096、单实例），之后无 OOM/FATAL；`ai.dsh.restart-1045` / `ai.dsh.postrestart-1045` 已不在 `launchctl list`；`/tmp/dsh-restart-1045.sh` 已加过期 guard。

## 2. 下游影响

- 100 轮核对：OK 4 / `FAIL_NO_4096` 66 / `FAIL_WATCHER_DEAD` 30 → 每轮非 OK 都 `alert.py`，`state/alerts.log` 命中「10:45 重启后核对异常」**96 条**。
- DSH 10:50–13:03 每 ~10s 重启：10 项调度 13:05 补投（最大延迟 62min）；12:30 档 slot3 `20261216-c27-dogtable-3shot` 迟至 **15:48:15** 才发布（迟 3h18m，非漏发）；slot4/slot5 仍为 18:00 档。
- 视频号登录在 12:15 窗口内未恢复（看守到点；`preflight=LOGIN_REQUIRED`）；13:24–13:41 另一会话重开登录页并出新码，13:41 恢复，补发 slot1/2 成功；新看守 5512（deadline 18:15）。

## 3. 15:00–15:52 告警/会话风暴（本会话实测）

- 96 封旧告警邮件在 15:00 后被邮件→会话通道集中投递，**15:00–15:52 产生 82+ 个**「重启后核对 / 飞书通道失效 / 重启核对」新会话（首 15:01，末 15:51 仍在增长）；多数只是同一事件的不同邮件，内容重复。
- 叠加效应：15:00 后 DSH RSS 从 2.4–2.9GB 拉升至 **3.55–3.83GB**；`dsh-watch.log` 采样 3271 / 3327 / 3628 / 3550 / 3698 / 3611MB（15:07–16:45），`urgent` 被 30min 去重压制，`alerts.log` 15:07、15:37、16:08 有 urgent 记录。
- 期间出现失控 `zstdgrep` 循环（cwd `~/.dsh/sessions`，扫 4 个 pattern；15:39 实测最长 1h10m、单 grep 99.6% CPU），`grep-watch` 原判据未覆盖；16:00 后已不在进程表。
- 另一会话已建 `state/audit/evidence-20261218-alertstorm/`（15:48，拷贝 restart/postrestart 脚本与日志）；`2026-12-18-1555-alert-channel-verify.md` 在核飞书通道（结论：通道本身未坏，是批量告警回流）。

## 4. 当前（16:48–16:50 实测）

- `ai.dsh.web`=87113，node **87118**，`--max-old-space-size=4096`，etime **03:45**，RSS **3.61–3.65GB**（16:45 `dsh-watch` 3611MB；16:34 曾回落到 2560MB）；单实例，无重启 job。
- 18:00 档 slot4/slot5 待发；12:30 slot3 已 published（15:48:15）。
- 建议（不改现状、待 Owner/IT 定）：
  1. **告警熔断**：同根因只发 1 封；邮件正文带根会话 id 与「已定位/已收口」标记；飞书失败回退邮件时做合并，不要再逐轮发。
  2. **一次性动作规范**：`launchctl submit` = KeepAlive，禁止承载一次性 kickstart；改用 `RunAtLoad=true, KeepAlive=false` 的独立 plist，或单执行人直接 `launchctl kickstart -k` 一次；完成后 `launchctl remove`。
  3. **核对脚本**：连续 2–3 次采样 pid 不变再判 heap；进程消失标 `RETRY_RACE/RESTARTED`，不要报 `FAIL_NO_4096`；看守检查纳入 deadline/cleanup；同一结果只告警一次。
  4. **当前内存**：RSS 3.5–3.8GB 反复出现（>3.5GB 提前线）；18:00 发布前是否做一次单执行人直踢，由值班/CFO 定；如重启，避免在飞、勿用 submit。
  5. `~/dsh-gateway/.env` 的 `DSH_TOKEN` 只影响 cwd=~/dsh-gateway 的手动启动（13:00:21 rc=1 即此因）；建议 Caddy 用独立 env 文件。

done: 本观察落盘；根因/更正以 postmortem 与主审计 §9 为准；未重启 DSH、未改 DSH/插件/告警脚本。
open: 告警去重/熔断与 submit 规范待 IT 固化；RSS 3.6GB 高位；18:00 档待发；15:00–15:52 风暴会话的重复回复需人工/值班清场。
next: 值班/IT 核 18:00 前是否单执行人受控重启；后续告警一律先查本文件与 postmortem 再决定是否开新会话。
