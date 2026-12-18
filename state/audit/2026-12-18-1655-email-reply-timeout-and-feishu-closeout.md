# 10:45 重启风暴 · 邮件回复通道 / 飞书补报补记（2026-12-18 17:28）

> 本会话：lead（`session-3d6c6ce3-4aa9-4dfa-b8a3-87173db34460`，email 轮，13:08:55 建）；
> 触发邮件：主题《【视频翻拍公司】!! 飞书通道失效》，正文 `DSH age=15s` + 3 目标 `Connection refused`，标题《10:45 重启后核对异常》。
> 关联：`2026-12-18-1045-restart-postmortem.md`（根因/收口，28adf745）、`2026-12-18-1555-alert-channel-verify.md`（通道核对，406d1483）、`2026-12-18-1045-restart.md`（原始核对记录）。

## 1. 结论（补两条此前未落盘的证据）

1. **这封「飞书通道失效」不是飞书故障**：10:50:14–13:03:04 重启风暴期间（一次性脚本被 `launchctl submit` 保活、每 ~10s `kickstart -k` 一次，共 793 次），DSH 本地 3080 反复被杀，`notify_im` 3 个目标全部 `Connection refused`；`DSH age=15s` 是短命 node 的年龄。13:03:15 起 pid 87118 稳定。
2. **当前邮件回复通道不可达（新证据）**：
   - **Gmail 当日发信限额耗尽**：16:14 直接 SMTP 测试 → `SMTPDataError 550 5.4.5 Daily user sending limit exceeded`（`ssl465`/`starttls587` 均可登录、发送失败）；`[Gmail]/Sent Mail` 自 12-18 起 **517 封**（免费账号上限 ~500 封/日），最后一封成功发出 **14:40:41**。→ 14:41 之后 `alert.py` 的邮件与 `dsh-im` 的 2 个邮箱目标（`tgt_13268e761fe9ddf5`、`tgt_ddbd78837e1e50b2`，同一 Gmail）全部失败；这就是 14:52/15:07/15:37/16:08 告警 `IM=fail MAIL=fail` 的原因，**飞书目标其实已送达**（本会话 17:28 直投 `200 {"sent":true}`）。
   - **您 14:37–14:40 收到的 10 封「Re: …」回复不是报告，是超时报错**：`HARNESS_TIMEOUT`（14:37:31 内存偏高 / 14:37:38 飞书失效）与 `MODEL_REPLY_TIMEOUT`（14:37:40、14:38:34、14:38:53、14:38:59、14:40:16、14:40:34 飞书失效；14:40:37、14:40:41 重启核对异常）。即 **14:40 后没有任何一封实质报告经邮件送达**。
3. **飞书仍可用**：15:10（406d1483）、16:06（406d1483 状态说明）与本会话 **17:28 收口直投 `tgt_c61839c36c32e771` → HTTP 200 `{"sent":true}`（6.7s）** 均成功。本条收口已用飞书补报。

## 2. 17:28 现场

- `ps`：pid **87118**，etime **04:24:55**，`--max-old-space-size=4096`，单实例，RSS **3767MB**，CPU 112%。
- `~/.dsh/restart.log` 末行仍为 `13:03:15 start`（无新重启）；`launchctl list` 无 `restart-1045` / `postrestart-1045`。
- 15:07/15:37/16:08 三条 urgent「DSH web 内存逼近上限」留档，但邮件/邮箱目标未达（飞书侧应已达）；RSS 在 3.2–3.8GB 区间反复，16:14 曾 GC 回落 1.2GB。
- 18:00 档任务在表（`schedule.json` 18:00 任务 lastDelivery 仍为 12-17）；视频号 13:41 恢复、slot1/2 补发成功、slot3 15:53 已发。

## 3. 本会话动作

- 只读核验：Gmail IMAP（Inbox/Sent，14:37–14:40 报错回复、Sent 517 封）、SMTP 限额实测、DSH/launchd/restart/watch 状态。
- **17:28 经飞书直投鸣总一条收口**（根因、现状、Gmail 限额、待办；`200 {"sent":true}`）。
- 未重启、未改配置/脚本/队列，未重复发邮件（限额下也发不出）。
- 本文件 + `state/alerts.log` 一行补记。

## 4. 待办（承接 postmortem / 1555）

1. **DSH 内存高位**：建议值班/IT 18:00 前按 `2026-12-18-restart-inflight-checklist.md` 评估一次单执行人受控重启（直接 `launchctl kickstart -k gui/502/ai.dsh.web`，**禁止 submit**；重启后立即恢复 `ai.videofanpai.sph-login-recover` 并核 18:00 任务）。
2. **Gmail 限额**：恢复前以飞书为准；建议换发件账号/中继、降 normal 级邮件、告警邮件已加 `Auto-Submitted` 不再建会话。
3. **告警语义**：`notify_im` 已改为「飞书主通道成功即 ok、邮箱次通道失败仅 IM_PARTIAL」（16:31 版，测试 8/8、alert 6/6 通过）；`alert.py` 仍只按整体 IM 结果判断，建议后续把「仅邮箱目标失败」从「飞书通道失效」兜底中排除。
4. 调度延迟 30 项收口；`launchctl submit` 禁令与核对脚本竞态已由 28adf745 写入 postmortem §5。

## 5. 17:45 追加观察

- 17:41:05 `dsh_watch` 再次触发 urgent「内存逼近上限」（RSS 3498MB）→ `dsh-watchd.out` 显示 **`IM=ok MAIL=ok`**（17:41 轮），说明 16:31 的 `notify_im` 主通道修复已生效、告警可达性短时恢复；此前 17:1x 轮出现 `IM=ok MAIL=fail`（Gmail 限额余波）与 `IM=fail MAIL=ok`（飞书单次失败、邮件补上）。
- DSH 仍 pid 87118（17:45 etime 04:41:59，RSS 3596MB，CPU 229%；17:42 曾 3834MB），`restart.log` 无新行、无 restart job；18:00 档任务仍在 `schedule.json` 表内。截至本文件写入未做受控重启。
