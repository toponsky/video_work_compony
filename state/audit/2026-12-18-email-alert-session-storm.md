# 告警邮件 → 邮件通道 → 新会话风暴（2026-12-18）

> 触发：本会话（lead，email 轮，session-803394ea）收到 13:04 的《【视频翻拍公司】!! 飞书通道失效》邮件。
> 关联：`2026-12-18-1045-restart-postmortem.md`（重启风暴根因，lead 28adf745）、`2026-12-18-memory-grep-cleanup.md`（内存/失控 grep，lead 9d95e6d2）。
> 结论：10:45 重启风暴的**次生放大器**——每封告警邮件都会被 dsh-im 邮件通道当成用户来信，各新建一个 DSH 会话；132 个重复会话 + 失控 grep 是 13:18 load 44.9、RSS 冲 3.3GB 的直接原因。已修 `notify_email.py`（告警邮件加 `Auto-Submitted: auto-generated`）。

## 1. 机制（已从代码与状态两处核实）

1. `scripts/alert.py`：每次告警都发邮件（`send_mail` → `notify_email.py`）；IM 失败时再补发一封《!! 飞书通道失效》。收件人都是 `yimingliu0216@gmail.com`。
2. DSH 的 dsh-im「邮箱」通道盯的就是 `yimingliu0216@gmail.com` 这个 Gmail 邮箱（`~/.dsh/integrations/dsh-email/config.json`，imap-smtp）。
3. dsh-im 的邮件入站判定（`@xmanrui/dsh-im/lib/index.js`，`Jdt()` / `Kdt()`）：
   - 发件人在 `allowedSenders`（含 yimingliu0216@gmail.com）且 **不带 `Auto-Submitted`**（或值为 `no`）、本地名不是 no-reply/noreply/notification/... → 当作一封**新的直接来信**，按其 Message-ID 新建/映射一个会话；
   - **带 `Auto-Submitted: auto-generated` 的邮件会被直接忽略**（`Kdt()` 返回 true → `Jdt()` 返回 null）；
   - 机器人自己回信带 `Auto-Submitted: auto-replied`，所以 agent 回信不会再触发新会话（无自激环）；但 `notify_email.py` 发的告警是裸 `MIMEText`，**没有任何 Auto-Submitted 头** → 全部被当成用户来信。
4. 结果：**告警越多 → 新会话越多 → 每个会话都去查同一个事故（并发 bash/grep/LLM）→ 内存与负载越高 → 更容易触发内存/过载告警**，正反馈。
5. `notify_email.py` 的 `From`/`To` 都是 yimingliu0216@gmail.com（自发自收）；人手动回复不带该头，不受影响。

## 2. 证据（2026-12-18 15:35 实测）

- 重启风暴（`2026-12-18-1045-restart-postmortem.md`）：10:50:14–13:03:04 `/tmp/dsh-restart-1045.sh` 被 `launchctl submit` 保活重跑 **793 次**；`POSTRESTART_EXECUTOR` 重跑 100 轮。
- `state/alerts.log`：标题《10:45 重启后核对异常》**97 条**（含 10:50–13:03 的 66+ 条失败告警）。
- 告警邮件被当成用户来信新建会话（`~/.dsh/sessions/--Users-yimingliu-.dsh-im--/`，按首条 user prompt 主题统计，15:22）：
  - 《10:45 重启后核对异常》→ **72 个会话**
  - 《!! 飞书通道失效》→ **75 个会话**
  - 另有《机器过载/内存告急》11 个、《白天窗口 GPU 利用率低（带判据）》22 个等；当日 13:00–15:00 新建会话约 170 个（全工作区仅此两主题就 147 个）。
  - 多会话并发全盘 grep：grep-watchdog 13:25–14:24 记录 14+ 条失控 grep（多数是本轮调查 `POSTRESTART`/`飞书通道失效`/`list_sessions`），13:18 load 44.91；`2026-12-18-memory-grep-cleanup.md`。
- 邮箱通道状态：`~/.dsh/integrations/dsh-email/bots/email_20ddfbb0946a15d2d0b69a54/state.json` 已映射 517 封邮件；15:02 之后未见新的邮件会话。
- **Gmail 每日发信额度已耗尽**：15:32 用 `notify_email.py` 发测试信报 `550 5.4.5 Daily user sending limit exceeded`（ssl465 与 starttls587 均失败）。约 15:02 起告警的邮件/兜底邮件大概率已发不出去 → **email 兜底通道今天不可用，只剩飞书 + 日志**；也正因发不出去，15:02 后未再冒新邮件会话。
- 15:07/15:37 `DSH web 内存逼近上限`：RSS 3.3→**3.7GB**（`--max-old-space-size=4096`），OOM 风险仍在（28adf745 / 9d95e6d2 在盯）。

## 3. 已做修复（本会话，15:15）

- `scripts/notify_email.py`：所有系统通知邮件加头
  - `Auto-Submitted: auto-generated`
  - `X-Auto-Response-Suppress: All`
  - 备份：`scripts/notify_email.py.bak-20261218-alertloop`。
  - 效果：dsh-im 邮件通道从此忽略告警/通知邮件 → 不再为每封告警新建 DSH 会话；**人照常收到邮件**；人回信不带此头，仍可触发会话。
  - 验证：monkeypatch `smtplib` 截获 `sendmail` 内容，解析确认两个头存在、Subject/From/To 正常；真实投递因 Gmail 日额度耗尽暂时无法端到端验证（额度恢复后发一封《邮件回路修复测试》看是否 0 新会话即可）。
  - 立即生效，无需重启 DSH。
- `/tmp/dsh-restart-1045.sh` 的一次性 guard 已由 28adf745 加上（15:00，备份 `*.orig-20261218-1455`）；15:21 实测过期后 REFUSE，不再 kickstart。

## 4. 防再发建议（给 IT/开发部/值班）

1. **告警去重/限频进 `alert.py`**：同标题 30min 内（不分级别）只发一次；或在 POSTRESTART 类核对脚本里“失败只报 1 次、恢复再报 1 次”。本次 97 条同题告警是风暴的燃料。
2. **一次性重启严禁 `launchctl submit`**（submit=KeepAlive）；改用 `RunAtLoad=true`+`KeepAlive=false` 的 LaunchAgent 或 submit 后立刻 `remove`；脚本加过期 guard + 单次锁（已加 guard，建议固化成模板）。
3. **邮件兜底额度**：Gmail 免费号 500 收件人/天；告警+兜底+日报一天内可打满（今天已打满，明天 0 点前兜底邮件不可用）。建议告警邮件只对 urgent 发、normal 合并日报；或换专用发信账号；在 `notify_email.py` 里识别 550 5.4.5 并落 `state/audit/`，避免静默丢兜底。
4. **邮件通道侧可再加一条硬护栏**：忽略主题以 `【视频翻拍公司】` 开头且发件人=本机 bot 地址的系统通知（即使某脚本漏加 Auto-Submitted）；只对“人手动写的邮件”建会话。
5. 值班调查纪律不变：禁 `list_sessions`；调查类搜索限目录 + `--include`，别从 `~`/`~/.dsh` 全树 grep（`2026-12-18-memory-grep-cleanup.md`）。
6. 当前 RSS 3.3–3.7GB：**低峰期受控重启**（单次 `launchctl kickstart -k gui/502/ai.dsh.web`，先按 `restart-inflight-checklist.md` 查在飞），重启后按新规矩核新 pid / 4096 / 看守 / lock / armed；有 Auto-Submitted 修复后，重启补投不会再把积压告警邮件变成新会话。

## 5. 待办

- [ ] 额度恢复后做一次端到端验证：`notify_email.py` 发一封测试 → 确认 `~/.dsh/integrations/dsh-email/.../state.json` 不新增 session、`~/.dsh/sessions/...` 不新增会话。
- [ ] IT：把 `alert.py` 同题去重 + 一次性重启模板落到脚本；监控 Gmail 额度。
- [ ] 当前 RSS 3.7GB 的受控重启（28adf745/9d95e6d2 决定时机）。

done: 新增本审计；`scripts/notify_email.py` 加 `Auto-Submitted: auto-generated` + `X-Auto-Response-Suppress: All`（备份 `.bak-20261218-alertloop`）；`state/alerts.log` 追加收口行；已通知 28adf745、9d95e6d2。
open: 端到端验证（Gmail 额度耗尽）；`alert.py` 去重与 Gmail 额度告警未改；RSS 3.7GB 待受控重启。
next: 28adf745/9d95e6d2 决定重启时机；IT 落 `alert.py` 去重；额度恢复后复测邮件回路。
