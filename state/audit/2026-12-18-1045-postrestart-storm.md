# 10:45 重启后核对异常（POSTRESTART_EXECUTOR）· 独立复核 + 防复发补丁 + 收口（2026-12-18）

> 触发：11:04 邮件《【视频翻拍公司】10:45 重启后核对异常》`result=FAIL_NO_4096；new=93470；heap=none；RSS=0MB；watcher=69065`（本会话 `session-c95bad37`，13:04 由延迟邮件创建，是同一告警的重复会话之一）。
> **主复盘**：`state/audit/2026-12-18-1045-restart-postmortem.md`（session-28adf745，15:00/15:55/16:24 更正后）。
> 关联：`2026-12-18-1045-restart.md`（100 轮原始记录 + §9 复核）、`2026-12-18-restart-inflight-checklist.md`、`2026-12-18-1605-dsh-restart-hardening.md`、`2026-12-18-1535-mail-im-alert-gap.md`、`2026-12-18-email-alert-session-storm.md`。
> 本文件定位：**独立复核（自测 launchctl submit 语义）+ 本会话唯一改动（`start_sph_login_watch.sh` 自删 job）+ 收口**；不重复主复盘全文。记录：lead（session-c95bad37），2026-12-18 15:00–17:05。

## 1. 结论

1. **告警是次生误报，不是 heap 参数丢失。** 真因：10:50:14–13:03:04 一次性脚本被 `launchctl submit` 交给 launchd，而 **submit = KeepAlive**（退出后每 ~10s 重跑）→ 脚本每轮 `launchctl kickstart -k ai.dsh.web`，DSH 被反复杀/起，`~/.dsh/restart.log` 共 **771 次 start**、`/tmp/dsh-restart-1045.log` 共 **793 次 kickstart**。
2. **`FAIL_NO_4096`（66 轮）= `ps` 竞态**：postcheck 采样到的 pid 在它 `sleep 10` 后取 heap/RSS 前已被下一轮杀掉 → `heap=none/RSS=0`。
3. **`FAIL_WATCHER_DEAD`（30 轮）= 到点误报**：看守 69065 是独立 LaunchAgent，**活到 12:15 deadline**（audit 70 轮 `69065=69065`，`sph-login-recover.log` 12:15:03 `WATCH_RESULT=still_auth_fail`），12:16:31 cleanup 按计划 bootout；postcheck 是 submit 保活的孤儿，仍用「看守必须在」的硬判据跑到 13:02:58。**不是 10:50 被重启杀掉。**
4. **13:03:15 起恢复**：`ai.dsh.web` → pid **87118**（`--max-old-space-size=4096`），至 17:00 单实例、4h 无重启；`launchctl list` 无 `ai.dsh.restart-1045` / `ai.dsh.postrestart-1045` / submit 测试 job。
5. **业务面已恢复**：视频号 13:41 扫码恢复；slot1/2 13:38–13:39 视频号补发成功；**slot3（12:30 档）15:48:15 补发 published**；slot4/5 ready 等 18:00；`ai.videofanpai.cleanup-1816` 在等 18:16（看守已恢复自退）。
6. **最大遗留 = 内存**：pid 87118 RSS 高位震荡 **3.2–3.9GB**（15:07/15:37/16:08/16:39/17:10 多轮 urgent「内存逼近上限」；`--max-old-space-size=4096`），未 OOM；**17:30 实查回落至 2422MB**（17:10 3687 → 17:26 3469 → 17:30 2422）。若再上冲 >3.5GB，18:00 前单执行人受控重启（见 §5）。
7. **告警次生代价**：96 条同题告警（alerts.log 96 条；93 次 IM=fail 走邮件）；Gmail 日发信额度耗尽（550 5.4.5，当日 Sent 517 封——他会话实测）；邮件→重复会话（本告警主题约 138 个重复会话；13 时新建 168、14 时 73、13:04 单分钟 26 含本会话）；14:37 后无新告警会话。13:04 后并发核查还引出 3 次失控 grep（grep-watch 14:02 杀掉）。

## 2. 本会话独立复核（一手实测，非转述）

| 项 | 本会话实测 | 结果 |
|---|---|---|
| `launchctl submit` 语义 | 提交 `test.oneshot.check`（只 echo）：12s 内 **runs=2**；`launchctl print` → `properties = keepalive` | 证实 submit=KeepAlive；一次性脚本必须禁用 |
| 自删 wrapper | 提交 `test.selfremove`（echo→sleep 2→`launchctl remove` 自身）：16s 内 **仅 1 次**、`launchctl list` 已消失 | 证实 wrapper 方案有效 |
| 风暴计数 | `restart.log`：start 共 772（10:50–13:03 占 771）；`dsh-restart-1045.log`：793 kickstart；`dsh-submittest.out`：840 次 submit 测试；`web-3080.log`：433 次「没抓到 token」、1 次 DSH_TOKEN Error | 与主复盘 793 次一致 |
| 核对结果分布 | 100 runs = OK 4 / FAIL_NO_4096 66 / FAIL_WATCHER_DEAD 30；IM=fail 93；同题告警 96 | 与主复盘一致 |
| 看守 69065 | `state/audit/2026-12-18-1045-restart.md` 报 10:50:31–12:14:30 `看守69065=69065`，12:16:32 起 DEAD；`cleanup-launchd-1216.log` 12:16:31 bootout | 支持 16:24 更正：非 10:50 被杀 |
| 当前单实例 | `ps` 仅 pid 87118（17:00 实查 etime 3:48–3:57、heap 4096、RSS 3.6–3.9GB）；`launchctl list` 无 rogue job | 已恢复；内存高风险 |
| `.env` 坑 | `~/dsh-gateway/.env*` 已不存在（15:17–15:22 加固迁 `caddy.env`） | 旧「cwd=gateway 手起撞 bootstrap-only」已消除 |
| 发布 | queue：slot1/2/3 published（slot3 15:48:15），slot4/5 ready | 12:30 档遗留已闭环 |

## 3. 本会话唯一改动（防同类复发）

- `scripts/start_sph_login_watch.sh`（备份 `.bak-20261218-restartstorm`）：原实现用 `launchctl submit` 跑限时看守 `sph_login_recover.py --deadline ...`，**到点/恢复后正常退出会被 KeepAlive 每 10s 重跑**（同类地雷）。改为 wrapper：看守退出后立即 `launchctl remove "$LABEL"`；参数用 `printf %q` 转义。
  - 验证：`bash -n` PASS；实际 `bash scripts/start_sph_login_watch.sh --help` → 13s 后 job 已消失、无残留进程（快速退出时脚本自检打印 `SUBMIT_FAIL` 属正常，因为 job 在 `sleep 1` 前已自删）；`test.selfremove` 实证 16s 仅 1 次；`bash -c` 参数转义实测输出 `--deadline 2026-12-18T18:15 --publish-start 2026-12-18T08:30`。
  - 1045-restart.md §9 已把本项计入「已生效的防复发改动」。
- `state/audit/2026-12-18-restart-inflight-checklist.md` 文末新增「10:50–13:03 重启风暴教训」：一次脚本禁 submit、清理 submit job 与 LaunchAgent 同步、长跑看守退出自删、postcheck 绑定本次重启/自终止/去重、手动启停走 `launchctl kickstart`。
- 本文件；`state/alerts.log` 追加收口行。
- **未再发 Feishu/邮件**（同题已 96 封 + 多会话收口，避免第 97 封噪声；主复盘/收口已由 28adf745/0e2706b5/406d1483 等送达）。

## 4. 他会话已落地（本会话复核时已存在，不重复动）

- `alert.py` 同题去重（urgent 10min/normal 30min）、`notify_email.py` 加 `Auto-Submitted`、`dsh_watch.py` 重启风暴检测 + 去重、`heartbeat.py` 调度延迟去重；`scripts/dsh_postrestart_check.py`（新核对器：去 ps 竞态/看守 deadline/重启循环判据）。
- `~/dsh-gateway/.env` → `caddy.env`（`docker-compose` 用 `env_file`）；`start-dsh.sh` 不再写 `.env`；`restart-dsh.sh` 统一 `launchctl kickstart` + 90s 节流（见 `2026-12-18-1605-dsh-restart-hardening.md`）；`/tmp/dsh-restart-1045.sh` 加过期 guard。
- 邮件→会话风暴：14:37 后 0 新建告警会话；Gmail 日额度耗尽（今日邮件兜底不可用）；`alerts-pending.json=[]`（16:00 实查）。

## 5. 待办（不越权项，owner=CFO/IT/值班）

1. **内存与受控重启（最高优先）**：RSS 3.2–3.9GB 高位震荡、多次触发 >3.5GB 提前线；**17:30 实查回落 2422MB**（GC 释放）。若 18:00 前再上冲 >3.5GB 或 OOM 前兆重现 → 避开 17:50/18:00/18:40 发布窗，**单一执行人**，用 `~/dsh-gateway/scripts/restart-dsh.sh`（已加固：单次 kickstart + 90s 节流）或直接 `launchctl kickstart -k gui/502/ai.dsh.web`；**严禁 `launchctl submit`**；否则可延到 18:20 后低峰。重启后首走新 `start-dsh.sh` → `caddy.env` → Caddy 路径，需核：新 pid 带 4096、`restart.log` 单 start、Caddy token 前 8 位==新日志、`dsh_postrestart_check.py` 结果、看守/space/lock、18:00 任务 armed。
2. **18:00 档**：slot4/5 ready（`20261216-c25-orange-3shot` / `20261218-dance-rabbit-mei-v15`）；重启勿打断 17:55–18:20 发布窗。
3. **Gmail 日额度**：今日邮件兜底不可用；恢复前重要告警走飞书，额度次日重置。
4. **收尾**：18:16 cleanup 自动 bootout 已退出的看守；`/tmp` 证据文件保留至复盘归档；不要再用 `launchctl submit` 跑一次性脚本。

## 6. 未做 / 边界

- 未重启 DSH、未改 `start-dsh.sh`/`restart-dsh.sh`/`alert.py`/`dsh_watch.py`/插件/队列/发布/登录页；未删邮件或会话；`slot3` 补发由发布侧完成，本会话只读核对。
- 告警/会话数量来自日志与 `~/.dsh/sessions` 目录创建时间统计；未逐封邮件归因；Gmail 额度细节引用他会话实测（`alert-storm`/`1535` 审计）。
- 本告警的重复会话仍在陆续收口；以主复盘 + 本文件 + 各会话 `state/alerts.log` 收口行为准。
