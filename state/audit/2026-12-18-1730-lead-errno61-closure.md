# 「!! 飞书通道失效」13:24 邮件轮 · 独立核验与收口（2026-12-18）

> 本会话：lead（`session-a859c2da-da28-4c35-a4df-6ad8ffc84a3f`，email 轮，**13:24:09Z 建**，标题「飞书通道失效排查」）。
> 触发邮件：主题《【视频翻拍公司】!! 飞书通道失效》；正文 `发送失败：IM 投递 3 个目标；DSH age=14s，启动窗口内重试上限 120s；bot-not-connected 可延至 60s`；3 目标 `tgt_c61839c36c32e771` / `tgt_13268e761fe9ddf5` / `tgt_ddbd78837e1e50b2` 首试均 `连接失败: [Errno 61] Connection refused（可重试）`；标题：`10:45 重启后核对异常`。
> 本封与 13:07 轮（`session-aaed8b1a`，DSH age=17s）同源，是 13:02:58 最后一轮 `POSTRESTART_EXECUTOR` 告警的兜底邮件。
> 权威复盘：`2026-12-18-1045-restart-postmortem.md`；同源核验：`2026-12-18-1307-feishu-fallback-firsthand.md`、`2026-12-18-1555-alert-channel-verify.md`、`2026-12-18-1535-mail-im-alert-gap.md`、`2026-12-18-email-alert-session-storm.md`。**本会话只读核验 + 一条飞书探针 + 杀一条失控扫描；未重启 DSH、未改脚本/配置/队列、未发布。**

## 1. 结论

1. **飞书通道没有坏，这是误报。** 邮件是 `alert.py` 在 IM 投递失败时的兜底；3 个目标都走 DSH 本地投递接口 `http://192.168.178.43:3080/api/dsh-im/delivery/messages`，`Connection refused` 说明 **DSH web 3080 端口当时不可达**，不是飞书侧故障。
2. **时点**：正文 `DSH age=14s` ⇒ `notify_im` 首试在 **≈13:03:29**（pid 87118 于 13:03:15 启动），此时端口尚未 ready；3 目标 `ECONNREFUSED`；120s 启动窗口重试未果 → 兜底邮件经 Gmail SMTP 直发成功 → 13:24 建本会话。13:01/13:02 的 `IM=ok` 对应旧进程 86189；13:03:04 最后一轮 kickstart 后换 87118，故 13:03 这一轮失败。
3. **根因是 10:45 重启风暴**：一次性脚本 `/tmp/dsh-restart-1045.sh` 被 `launchctl submit` 交给 launchd 保活（submit=KeepAlive），每 ~10s 重跑一次 `kickstart -k gui/502/ai.dsh.web`，**10:50:14–13:03:04 共 793 次**；DSH 被杀/重启约 770 次，直到 13:03:12 三个 transient job 被 remove、13:03:15 bootstrap 出 pid 87118。`FAIL_NO_4096` 是核对脚本 `ps` 竞态；`FAIL_WATCHER_DEAD` 是看守 69065 在 12:15 deadline 后的预期/联动结果。详见 postmortem。
4. **13:03 后 DSH 稳定**：至 17:29 仍只有 pid 87118（`--max-old-space-size=4096`，etime 4:25）；`ai.dsh.restart-1045`/`postrestart-1045` 不在 `launchctl list`；`/tmp/dsh-restart-1045.sh` 已加过期 guard（15:00，`*.orig-20261218-1455`）；`~/.dsh/restart.log` 末条为 13:03:15 start。
5. **本会话独立验证（15:41）**：直投飞书目标 `tgt_c61839c36c32e771` → `HTTP 200 {"sent":true}`（5.9s）。与 15:10（5.5s）、15:27 的探针结论一致 → 飞书目标可用；但高负载/内存逼近时点会变慢或偶发失败（14:51、15:07、15:37、16:08 等的 `IM=fail` 里飞书实际送达情况无日志可证）。
6. **告警当前仍半残（非飞书）**：Gmail 当日发信额度耗尽（`550 5.4.5`，今日 Sent 517 封，最后成功 14:40:41）→ 2 个邮箱目标 502、直发邮件 550；`notify_im` 旧语义「3 目标任一失败=整条 fail」把邮箱失败误记为 IM 失败。其他会话已落 `notify_im.py` 主/次通道判定（15:48，16:29 仍在验证）与 `alert.py` 同类去重 + DSH 不可达不补发兜底（15:32）、`notify_email.py` 加 `Auto-Submitted: auto-generated`（15:14，dsh-im 邮件通道已忽略，代码已核）。
7. **会话风暴已止**：14:50 后 `--Users-yimingliu-.dsh-im--` 不再有告警邮件新建会话（15:00 后仅 5 个其他 lead 的团队子会话，非邮件触发）。10:50–13:03 的 96 条 POSTRESTART 告警 + 兜底邮件在 13:00–14:50 被邮件通道集中回放，曾产生 100+ 会话、load 44.9、DSH RSS 3.3–3.8GB。

## 2. 当前状态（17:29Z 实测）

- `ps`：仅 1 个 `dsh --profile web` = **pid 87118**，RSS **3.63GB**（17:21 峰值 **3925MB**，etime 4:25），`--max-old-space-size=4096`；load 4–5。
- `dsh_watch`：17:21/17:26 采样 3925/3469MB，`ALERT_SUPPRESS urgent DSH web 内存逼近上限`（30min 去重）；`state/alerts.log` 15:07、15:37 两条 urgent 内存告警均为 `IM=fail MAIL=fail`，未形成有效人工通知。
- 风险：RSS 已多次越过 3.2GB urgent / 3.5GB 提前重启线，逼近 4096MB heap 与 8GB 物理内存上限；18:00 发布前需 IT/CFO 按 `2026-12-18-restart-inflight-checklist.md` 定受控重启（**单执行人、直接 `launchctl kickstart -k gui/502/ai.dsh.web`，禁止 `launchctl submit`**；避开 17:30/17:50/18:00/18:40）。重启会中断本会话，会话可恢复。
- 18:00 档前注意：slot4/slot5 仍 ready 属正常排期；12:30 slot3 已 15:48–15:53 补发 `published`。

## 3. 本会话动作

1. 只读核验：`launchctl list`（无 restart/postrestart job）、`~/.dsh/restart.log`、`/tmp/dsh-restart-1045.log`（793 轮）、`/tmp/dsh-postrestart-1045.log`（100 轮，末轮 13:02:58）、`web-3080.log`、`dsh-watch*.log/out`、`state/alerts.log`、会话目录创建速率与邮件主题、`alert.py`/`notify_im.py`/`notify_email.py` 改动与 dsh-im 邮件 `Auto-Submitted` 过滤代码。
2. **15:41 飞书探针**：向 `tgt_c61839c36c32e771` 投递「通道探针」→ `200 {"sent":true}`（5.9s）。这是本会话唯一对外消息。
3. **16:31 杀失控扫描**：会话 `61920`→`61926`→`zstdgrep`（`find ~/.dsh/sessions -newermt 10:40 ! -newermt 13:10` × 4 模式逐个 zstdgrep，etime 1:57:54，14:22 起跑）按公司规则 kill 61920/61926；`ps` 确认已消失，load 5.22。该扫描为调查重启风暴所起，根因已由 postmortem 确定，属重复劳动。
4. 未做：未重启/kickstart、未改 DSH/插件/`start-dsh.sh`/告警脚本/队列、未 `list_sessions`、未做全盘 grep/find。

## 4. 遗留 / 建议

1. **P0 内存**：RSS 3.5–3.9GB，需在低峰窗口（17:30 前或 18:40 后）由唯一执行人受控重启；重启后核 pid/4096/看守/lock/armed（checklist 09:23/10:45 补记）。
2. **P0 告警送达**：Gmail 日额度耗尽（次日恢复）；建议换发件账号/中继，normal 级合并或只留档；`alert.py` 已有去重，需确认 dsh_watch 路径生效；IM+MAIL 双失败时加本地第三兜底（macOS 通知/显著留档）。
3. **P1 语义**：`notify_im.py` 主/次通道判定（飞书成功即 IM 成功，邮箱失败只记 `IM_PARTIAL`）待用真实告警复验；`dsh-email` pending 历史邮件需清点，防额度恢复后回放。
4. **P1 脚本卫生**：清理 `/tmp/dsh-*1045*` 一次性脚本与 `~/dsh-gateway/.env` 的 `DSH_TOKEN` 陷阱（手动起 DSH 先 `cd ~`）；核对脚本去 `ps` 竞态、按 deadline 判看守、同题去重。
5. **调查纪律**：禁 `list_sessions`；调查搜索限目录+`--include`；发现 >2min 的 grep/zstdgrep/find 立即 kill 并记 `state/audit/`。

done: 本会话独立核验并落盘本文件；15:41 飞书直投 `sent:true`（5.9s）；16:31 杀掉运行 ~2h 的失控 zstdgrep 扫描（61920/61926）；`state/alerts.log` 追加收口行。
open: DSH RSS 3.6–3.9GB 受控重启待定；Gmail 日额度耗尽；14:51/15:07/15:37/16:08 内存告警的飞书实际送达无日志可证；`notify_im` 主/次通道改动待验证；dsh-email pending 邮件待清。
next: IT/CFO 在 18:00 发布前/18:40 后择机单执行人受控重启（直接 kickstart，禁 submit）；Gmail 额度恢复后复测 `notify_email`+`Auto-Submitted` 不建会话、`notify_im` 飞书成功即成功；值班以 `2026-12-18-1045-restart-postmortem.md` 为准，不再重复立案。
