# 10:45 重启后核对异常 · 独立复核与数字对账（2026-12-18 17:30，lead·email 轮）

> 本轮触发：邮件《【视频翻拍公司】10:45 重启后核对异常》（发信时间 11:12）
> 正文 `POSTRESTART_EXECUTOR：result=FAIL_NO_4096；new=99515；heap=none；RSS=0MB；watcher=69065`。
> 该邮件属 10:50–13:03 重启风暴期间发出的 96 条同类告警之一，因 DSH 停机 + 邮件通道积压，13:07 才投递到本会话。
> 主复盘：`state/audit/2026-12-18-1045-restart-postmortem.md`（session-28adf745，16:09 修订）；原始记录：`2026-12-18-1045-restart.md`。
> 本会话只做**只读复核 + 一次 `launchctl submit` 受控复现 + 数字对账**；未重启 DSH、未改任何脚本/配置/队列、未清 pending。

## 1. 结论（对 11:12 这封告警逐项核）

| 告警字段 | 判定 | 依据 |
|---|---|---|
| `heap=none` / `FAIL_NO_4096` | **误判（采样竞态）**，4096 从未丢 | 100 轮核对里 4 轮在进程存活时采到 `--max-old-space-size=4096`；`ps -o command= -p <pid>` 取空是因为该 pid 已被下一轮 kickstart 杀掉（每 ~10s 一次）；`start-dsh.sh` 的 `NODE_HEAP_MB=4096` 未变；13:03 后 87118 也带 4096 |
| `RSS=0MB`、`etime=?` | 同上：pid 已死/已换 | 同轮 `heap=none` 一并出现，非内存为 0 |
| `new=99515` | 成立但只是第 N 个短命实例 | 10:50–12:59 `restart.log` 共 770 条 `start-dsh.sh (launchd) start`（另有 13:03:15 1 条恢复启动） |
| `watcher=69065` | **11:12 时点正常活着** | 10:50:30 `post-restart-check` 实测 `alive(pid=69065)`；audit 中 70 条 `看守 69065=69065`（10:50:31–12:14:30） |
| `FAIL_WATCHER_DEAD`（12:16 起 30 轮） | **预期，不是新故障** | 看守 deadline=12:15，`sph-login-recover.log` 12:15:03 `WATCH_RESULT=still_auth_fail（到点仍未扫码）` + `LOCK expired`；12:16:30 cleanup 按计划 bootout。**69065 不是 10:50:14 被 kickstart 杀掉的**（15:00 版复盘此句有误，16:09 修订版已改正，本复核独立确认修订正确） |

**根因（与主复盘一致）**：执行人 da742135 在 10:50:14 用 `launchctl submit` 提交一次性脚本 `ai.dsh.restart-1045`（`/tmp/dsh-restart-1045.sh`）与 `ai.dsh.postrestart-1045`；**本机 `launchctl submit` 的 job 退出后会被 launchd 保活重跑（约 10s 节流）**，于是 kickstart 每 ~10s 杀一次刚起的 DSH，持续 10:50:14–13:03:04。第一次 kickstart 把提交它的会话 da742135 的当前 turn 打断（工具调用 aborted），无人执行 `launchctl remove`，循环无人收尾。12:58:49/12:59:11 服务被移除、13:03:12 三个 loop job 被 remove、13:03:15 重新 bootstrap `ai.dsh.web` → 87118，恢复稳定（操作者非本会话；unified log 显示 13:02:47 有 `sudo log show` 排障）。

## 2. 数字对账（2026-12-18 16:40–17:30 实算）

| 项 | 精确值 | 来源 |
|---|---|---|
| `restart script start` | **794** = 793 次循环（10:50:14–13:03:04）+ 1 次 15:21:02 guarded 验证（未 kickstart） | `/tmp/dsh-restart-1045.log` |
| `kickstart gui/502/ai.dsh.web` | **793**（含 25 次 `Could not find service`，发生在服务被移除之后） | 同上 |
| DSH 实际启动 | **770**（10:50–12:59）+ **1**（13:03:15 恢复）= 771 | `~/.dsh/restart.log` |
| 核对轮次 | **100**（10:50:14–13:02:48） | `/tmp/dsh-postrestart-1045.log` |
| 核对结果 | OK **4** / FAIL_NO_4096 **66** / FAIL_WATCHER_DEAD **30** | 同上；audit §8 也是 100 条（对应 4/66/30），另 §9 收口 + 15:39 新脚本第 101 条（OK） |
| 「10:45 重启后核对异常」告警 | **96** 条（TSV 告警行） | `state/alerts.log` 按标题精确计数；另有 `!! 飞书通道失效` 兜底邮件（send_mail 不写 alerts.log；他人审计统计约 75 封/会话） |
| watcher 69065 正常存活 | 10:50:30–12:14:30（audit 70 条） | `state/audit/2026-12-18-1045-restart.md`、`/tmp/post-restart-check-1045.log` |
| 12:30 slot3 补发 | 15:48:15 已补发 | checklist 补记；alerts.log 15:54 |
| 登录恢复 | 13:37:03 `preflight rc=0` → 13:38/13:39 补发 slot1/2 → 13:41:03 收工 | `state/sph-login-recover.log` |

> 计数口径说明：主复盘「793 次」= kickstart 循环次数（对）；checklist「794 次」把 15:21 的 guarded 验证也算进 `restart script start`（因此二者不矛盾）。「770/771/793」分别指 start 行 / 含恢复启动 / kickstart 调用，勿混用。

## 3. `launchctl submit` 语义 · 受控复现（本会话 15:13）

- 提交 `ai.test.submit-oneshot`：`/bin/bash -c 'echo run $(date +%H:%M:%S) >> log; sleep 1; echo end ... >> log'`。
- 日志：`run 15:13:18` / `run 15:13:29` / `run 15:13:39` → **退出后 ~10s 被拉起**；15:13:43 `launchctl remove` 后停止；`launchctl list` 确认无残留。
- 证据：`state/audit/2026-12-18-1045-restart-evidence/lc-submit-oneshot-repro.log`、`submit-keepalive-launchd-log.txt`（含 12:58:49/12:59:11 移除 `ai.dsh.web`、13:03:12 移除 `ai.dsh.restart-1045`/`ai.dsh.submittest`/`ai.dsh.postrestart-1045`、12:59:05 `restart-1045` “Service only ran for 2 seconds. Pushing respawn out by 8 seconds.”）。
- 旁证：`ai.dsh.submittest`（10:40:53 测试 job）也一直跑到 13:03:12 才被移除（checklist 记 840 次）；13:03:06 仍见其 `Successfully spawned bash[87007]`。

## 4. 当前状态（2026-12-18 17:18–17:30Z 实测）

- **DSH**：`87118` 单实例，`--max-old-space-size=4096`，13:03:15 起，etime **4:14**（17:18）、RSS **3.18GB**（15:37–17:11 在 3.3–3.8GB 高位，17:11 3687MB；`dsh_watch` 16:08 再发 urgent、17:16 被去重）；重启循环 job 均不在 `launchctl list`。
- **登录/发布**：13:41 已恢复；slot3 15:48:15 补发；18:00 档任务在表（本会话未动）。
- **告警通道**：Gmail 当日额度已耗尽（他人 15:32 实测 `550 5.4.5`）+ 飞书侧时点性失败；`notify_im` 三目标「全成功才 OK」会因邮箱目标 502 误报 `IM=fail`。这些由 `2026-12-18-1535-mail-im-alert-gap.md` / `1555-alert-channel-verify.md` 跟进；`notify_im.py` 已由他人改为飞书优先语义。
- **邮件回放**：`dsh-email` pending 30（16:38）→ **12**（17:18），持续回落；`notify_email.py` 已加 `Auto-Submitted: auto-generated`（dsh-im 源码确认会跳过，见 `email-runtime.mjs` `skip auto-generated mail`），新告警邮件不再建会话。
- **他人已落地防复发**（非本会话改动）：`alert.py` 同题去重 + DSH 不可达不补发兜底；`notify_email.py` Auto-Submitted；`dsh_watch.py` 重启风暴检测（≥4 次/10min）；`notify_im.py` 飞书优先；新增 `scripts/dsh_postrestart_check.py`；`restart-inflight-checklist.md` §10:45 补记；证据目录 `2026-12-18-1045-restart-evidence/`。

## 5. 本会话边界 / 遗留

- **未做**：未重启 DSH（尽管 15:37 起 RSS>3.5GB）；未改 `start-dsh.sh`/插件/`alert.py`/`dsh_watch.py`/`notify_*.py`/队列；未清 `dsh-email` pending；未发新告警（避免加重风暴）。只在 15:13 做了一次不涉及 ai.dsh.web 的 submit 语义测试并已 remove。
- **遗留**：① RSS 3.2–3.8GB 高位，受控重启由 IT/CFO 按 checklist（低峰窗口、单执行人、直接 `launchctl kickstart -k gui/502/ai.dsh.web`，**禁止 submit**）决定；② Gmail 日额度今日不可用，飞书为主；③ `dsh-email` pending 12 待清；④ 18:00 发布档与 18:15 登录看守窗口注意；⑤ 明日复核 Auto-Submitted / 去重 / 通道。

done: 新增本独立复核与数字对账；证据 `2026-12-18-1045-restart-evidence/lc-submit-oneshot-repro.log` + `submit-keepalive-launchd-log.txt`；`alerts.log` 收口行。
open: DSH RSS 高位待受控重启（IT/CFO）；Gmail 日额度耗尽；`dsh-email` pending 12；18:00 档运行核验。
next: 值班/IT 在 18:00 前低峰窗口按 checklist 决定是否直接 kickstart 一次（重启后立即恢复登录看守）；明日复核告警链路修复效果。
