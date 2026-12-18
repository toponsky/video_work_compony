# 邮件《!! 飞书通道失效》/标题《10:45 重启后核对异常》轮 · 收口（2026-12-18 16:28）

> 本会话：lead（`session-fa2b0388-3205-4730-8c3a-0d648ec14238`，email 轮，13:09:13 建；Gmail message-id `6b2517f9.64232036.2f763b.cb4b@mx.google.com`）。
> 触发邮件：`From/To: yimingliu0216@gmail.com`，主题《【视频翻拍公司】!! 飞书通道失效》；
> 正文：`IM 投递 3 个目标；DSH age=13s，启动窗口内重试上限 120s` + 3 个目标全部 `连接失败: [Errno 61] Connection refused（可重试）`；标题《10:45 重启后核对异常》。
> 关联：`2026-12-18-1045-restart-postmortem.md`（根因/收口，session-28adf745）、`2026-12-18-email-alert-session-storm.md`（邮件→会话放大，session-803394ea）、`2026-12-18-1555-alert-channel-verify.md`（同主题通道核对，session-406d1483）、`2026-12-18-1535-mail-im-alert-gap.md`、`2026-12-18-1038-feishu-503-bot-not-connected.md`。

## 1. 结论（本会话独立核验）

1. **这封「!! 飞书通道失效」不是飞书故障。** 正文 3 个目标全是 `Connection refused` 且 `DSH age=13s` → 投递请求发出时 **DSH web 自身（3080 端口）不可达**。它对应 `state/alerts.log` **13:01:22** 的 `POSTRESTART_EXECUTOR` 告警（old=61906 → new=86189，heap=4096，RSS=909MB，watcher=DEAD）：`86189` 是 13:01:11 手动起的短命 node，随后 13:03:15 被稳定进程 **87118** 取代；`age=13s` 就是这个短命进程的年龄。根因是 10:50:14–13:03:04 的「重启风暴」（一次性重启脚本被 `launchctl submit` 保活、每 ~10s `kickstart -k` 一次，共 793 次）——见 postmortem。**不是飞书凭据/长连接/目标配置问题。**
2. **飞书通道当前可用（实测）**：本会话 **15:41:22** 单目标直投 `tgt_c61839c36c32e771` → `HTTP 200 {"sent":true}`（7.9s，单目标，仅飞书、不发邮件）；同窗其他会话 15:10 / 15:30 / 16:06 探测同为 `200 {"sent":true}`（5.5–11.5s）。
3. **但告警通道今日「半残」，且与飞书无关**：
   - **Gmail 每日发信额度耗尽**：15:32 实测 `notify_email.py` → `550 5.4.5 Daily user sending limit exceeded`（ssl465/starttls587 均失败）。
   - dsh-im 的 2 个邮箱目标（`tgt_13268e761fe9ddf5` / `tgt_ddbd78837e1e50b2`）走同一 Gmail → `HTTP 502 delivery-failed`；`notify_im.py` 语义是「3 个目标全部 `sent:true` 才算成功」→ 15:07、15:37、16:08 的 urgent「内存逼近上限」`IM=fail MAIL=fail`，**实际未送达，仅留档**（`dsh-watchd.out` 已记 `WARN IM/MAIL 均失败，仅留档；不补发兜底邮件`）。**不能从日志断定飞书目标那一半是否送达**（16:08 的 `IM=fail` 可能仅因邮箱目标失败，也可能含飞书 token 15s 超时）。今日 email 兜底不可用，只剩飞书目标 + 日志。
4. **本邮件是「告警邮件 → 邮件通道 → 新会话」风暴的一封**：13:00–15:00 约 170 个告警邮件触发的重复会话（《!! 飞书通道失效》75 个、《10:45 重启后核对异常》72 个）。已修 `scripts/notify_email.py`（15:14 起 `Auto-Submitted: auto-generated` + `X-Auto-Response-Suppress: All`，dsh-im 邮件通道会忽略）；**修复后无新告警邮件会话**：`state.json` pending 69 → **40**，createdAt 范围止于 `14:43:43`（无新入队），`sessions` map 稳定 517。
5. **「10:45 重启后核对异常」已闭环**：新核对脚本 `scripts/dsh_postrestart_check.py` 于 **15:39:59** 实跑 **OK**（new=87118，heap 4096，单实例，看守=EXPIRED_OK（12:15 到点正常退出），lock 末条 13:41:03，schedule.future=54），已由他会话记入 `2026-12-18-1045-restart.md`；`FAIL_NO_4096` 是旧脚本 ps 竞态、`FAIL_WATCHER_DEAD` 是首次 kickstart 连带杀 11:06 前的看守 69065（13:24–13:41 已重新扫码恢复）；视频号 **13:37** 恢复，slot1/2 补发完成，**12:30 slot3 于 15:48:15 已 published**（15:52 复核）。
6. **其余修复已由他会话落地**（本会话只读核对，未重复修改）：`alert.py` 同标题去重 + DSH 不可达不补发兜底（15:32）；`dsh_watch.py` 重启风暴检测（15:26）；`/tmp/dsh-restart-1045.sh` 过期 guard（15:00，备份 `*.orig-20261218-1455`）；`start-dsh.sh` 把 token 写到 `~/dsh-gateway/caddy.env`（不再写 `.env`，避免从 gateway 目录起 dsh 触发 `DSH_TOKEN ... only launching environment may set`），并在脚本内注明（16:15 前）。

## 2. 当前状态（2026-12-18 16:22–16:27 实测）

- **DSH**：`pid=87118`，etime **03:19:37**（13:03:15 起），`--max-old-space-size=4096`，单实例；`~/.dsh/restart.log` 末行仍为 13:03:15 start（无新 start，无新 OOM/FATAL）。
- **内存**：RSS 1.2–3.7GB 大幅波动（16:14 1.23GB → 16:19 3.59GB → 16:22 3.74GB）；load 3.44/4.31/4.69（较 13:18 的 44.9 已大幅回落）；`dsh_watch` 16:19 urgent「内存逼近上限」被 30min 去重压制。
- **告警/邮件**：pending **40**（13:04–14:43 旧告警邮件，仍在消化）、deferred 115；15:07/15:37/16:08 内存 urgent 未送达；`alerts.log` 有 15:45/15:48/15:50/15:54/16:03/16:06/16:07/16:10/16:15 多条同题收口。
- **发布/登录**：视频号 preflight `OK 视频号已登录`；队列 1/2/3 published（slot3 15:48:15），4/5 ready（18:00 档在表）。
- **launchd**：`ai.dsh.web`=87113→node 87118 在跑；`ai.videostats.grep-watch` 在跑；`ai.videofanpai.sph-login-recover` 未运行（13:41 按 lock 到期正常收工，18:16 清理）。

## 3. 本会话动作

- 只读核验：`web-3080.log` / `restart.log` / `alerts.log` / `dsh-watch*.{out,log}` / `login-health.log` / `login-recover.log` / `content/queue/2026-12-18.json` / `schedule.json` / launchctl / 进程；未调用 `list_sessions`，未做全盘 grep。
- **唯一主动外发**：15:41 经 `POST /api/dsh-im/delivery/messages` 单目标直投飞书（`tgt_c61839c36c32e771`），仅用于通道自检，`{"sent":true}`。
- 未重启 DSH、未改 `start-dsh.sh` / `alert.py` / `notify_im.py` / `notify_email.py` / `dsh_watch.py` / 插件 / 队列 / 发布 / 配置。
- 落盘：本文件；`state/alerts.log` 追加收口行（`session-fa2b0388`）。

## 4. 仍开放 / 建议（按优先级）

1. **DSH OOM 风险（P0）**：RSS 3.6–3.7GB 仍逼近 4096 heap 上限，16:19 仍处于 urgent 线；17:30–18:00 有发布/核对（18:00 slot4 等）。建议单一执行人按 postmortem §6 在低峰做**一次**受控重启：**直接** `launchctl kickstart -k gui/502/ai.dsh.web`（**严禁 `launchctl submit`**；先按 `restart-inflight-checklist.md` 查在飞，避开 17:30/17:50/18:00 调度点）；重启后 60s 核单实例 + `--max-old-space-size=4096` + `restart.log` start 行 + 看守/登录/armed。**本会话未执行。**
2. **Gmail 日额度耗尽（P0，今日）**：`notify_email.py` 直发与 2 个邮箱目标均失败；今日兜底邮件不可用。建议尽快换专用发信账号/SMTP 中继或降 normal 邮件量；额度恢复后按 email-storm 审计做一次端到端验证（发一封带 Auto-Submitted 的测试信 → 确认 0 新会话）。
3. **`notify_im` 目标语义（P1）**：现「任一目标失败 = 整条 IM fail」，邮箱目标 502 会把 IM 记 fail，并可能让 `alert.py` 补发带误导标题的「!! 飞书通道失效」；建议按 target 分类（飞书目标成功即飞书可达；失败目标单列），`alert.py` 仅在**飞书目标**失败时补发。**仍在 open**（本会话未改共享脚本，避免与他会话并发编辑冲突）。
4. **pending 40 旧告警邮件（P2）**：仍在慢慢消化；`submitted:true` 的条目在重启后走 `recoverPendingMessages` 的「报告并移除」路径（不会重新建会话），风险可控；如要彻底止损可由 IT 清空/跳过该批并记录（本会话未动）。
5. **`/tmp` 一次性脚本未清（P2）**：`/tmp/dsh-restart-1045.sh`（已加过期 guard）、`/tmp/dsh-postrestart-1045.sh`、`/tmp/post-restart-check-1045.sh` 仍在；只要再有人 `launchctl submit` 仍可能重演。建议 IT 清理或固化为 repo 脚本（已新增 `scripts/dsh_postrestart_check.py`）。
6. **本邮件/本会话本身**：属 13:09 建的重复告警会话之一；无独立待办，随本收口结束。

```
done: 新增本收口审计；state/alerts.log 追加收口行；15:41 单目标飞书直投自检 200 {"sent":true}；只读核验 DSH/邮件/队列/日志。
open: DSH RSS 3.6–3.7GB OOM 风险（受控重启待 IT/CFO 定时）；Gmail 日额度耗尽（email 兜底今日不可用）；notify_im 目标语义未改；pending 40 旧告警邮件待清/待消化；/tmp 一次性脚本未清。
next: 由单一执行人评估 17:30 前低峰受控重启（直接 kickstart -k，严禁 submit）；IT 修 notify_im 按目标分类；额度恢复后复测邮件回路。
```
