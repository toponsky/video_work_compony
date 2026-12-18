# 《!! 飞书通道失效》13:07 邮件轮 · 第一手核验与收口（2026-12-18）

> 本会话：lead（`session-aaed8b1a-235b-41cc-8584-23a70d946f5e`，email 轮，**13:07:23Z 建**）。
> 触发邮件：`From/To yimingliu0216@gmail.com`，主题《【视频翻拍公司】!! 飞书通道失效》；
> 正文：`发送失败：IM 投递 3 个目标；DSH age=17s，启动窗口内重试上限 120s；bot-not-connected 可延至 60s`，
> 3 个目标 `tgt_c61839c36c32e771` / `tgt_13268e761fe9ddf5` / `tgt_ddbd78837e1e50b2` 首次均 `连接失败: [Errno 61] Connection refused（可重试）`；标题：`10:45 重启后核对异常`。
> 关联（权威）：`2026-12-18-1045-restart-postmortem.md`、`2026-12-18-1045-restart.md`、`2026-12-18-email-alert-session-storm.md`、`2026-12-18-1555-alert-channel-verify.md`。
> 本会话只读核验；未重启、未改脚本/配置/队列、未发消息。权威修复由 28adf745 / 63044cf4(Team) / 803394ea / 406d1483 等会话在 15:00–16:30 完成。

## 1. 结论

1. **飞书通道没有坏。** 这封「!! 飞书通道失效」是 `alert.py` 对「IM 投递失败」的兜底邮件；不是飞书 bot 掉线。
2. **本封对应的正是 13:02:58 那一轮 `POSTRESTART_EXECUTOR` 告警**（`/tmp/dsh-postrestart-1045.log` L387–388：`13:02:48 postcheck start` → `13:02:58 done new=86189 result=FAIL_WATCHER_DEAD`）。
   - 正文 `DSH age=17s` ⇒ `notify_im` 首试在 **≈13:03:32**（pid 87118 于 13:03:15 启动）；当时投递端点未就绪，3 目标全 `ECONNREFUSED`。
   - 120s 启动窗口重试于 **≈13:05:32** 耗尽 → `alert.py` 走 `notify_email.py` 直连 Gmail 补发兜底邮件（成功）→ dsh-email 下一轮 Poll 建本会话（13:07:23）。
   - **3 个目标都经 DSH 本地投递接口**（`~/Documents/deepseek-harness/default-workspace/xhs-flow/config.json`：endpoint `http://192.168.178.43:3080`，1 飞书 `bot_*` + 2 邮箱 `email_*`，入口 `/api/dsh-im/delivery/messages`）→ `Connection refused` 说明 **DSH web 3080 不可达**，与飞书侧无关。
3. **为什么 13:01/13:02 还 `IM=ok`、13:03 又失败**：13:01:22 / 13:02:24 的 `IM=ok`（`/tmp/dsh-postrestart-1045.log` L382/L385）对应旧进程 **86189**；13:03:04 最后一轮 kickstart，**13:03:15** 新进程 **87118** 启动，13:03:32 首试时投递端点未就绪，120s 内未恢复。13:05:09–13:05:20 `dsh_watch` 的 3 条告警最终 `IM=ok`（`state/audit/dsh-watchd.out` L68–70）；87118 的 `web-3080.log` 只有 13:03 启动时的 `ws client ready`（L8477），**之后无 `[ws] reconnect`** → 飞书长连接正常。
4. **根因是重启风暴**（不重复展开）：10:50:14–13:03:04 一次性重启脚本被 `launchctl submit` 保活、每 ~10s 重跑一次 `kickstart -k`，共 793 次；本封是风暴最后一轮告警的兜底。`FAIL_NO_4096` 为 `ps` 竞态（heap 4096 一直生效）；`FAIL_WATCHER_DEAD` 系核对脚本硬编码看守 69065 且不看 12:15 deadline（16:24 更正确认 69065 活到 12:15:03，12:16:32 起 30 轮为到点误报；见 `state/alerts.log` 16:24 条与 `2026-12-18-1227-dsh-restart-alert.md`）。
5. **当前状态（16:56 实测）**：仅 1 个 `dsh --profile web` = pid **87118**（13:03:15 起，etime 3:52，`--max-old-space-size=4096`，api 401 正常）；`ai.dsh.restart-1045` / `ai.dsh.postrestart-1045` 已不在 `launchctl list`；`/tmp/dsh-restart-1045.sh` 已加过期 guard；`dsh_watch` 已加重启风暴检测；`alert.py` 已加同类去重 + DSH 不可达不误报「飞书通道失效」；`notify_email.py` 已加 `Auto-Submitted`（止住告警邮件→新会话放大）；`notify_im.py` 16:29 正在改「邮箱次通道失败不再把整条 IM 判 fail」。
6. **仍 open（不属本邮件范围，但影响告警送达）**：
   - **RSS 3.6–3.7GB**（16:56 = 3726MB，超 3.2 urgent / 3.5 提前线），heap 上限 4096；受控重启时机待 IT/CFO 定（**禁止 `launchctl submit`**）。
   - **Gmail 当日发信额度耗尽**（`550 5.4.5`，15:32 实测）→ 今日告警/兜底邮件发不出；`dsh-email` 仍 pending ~53 封，存在历史告警邮件回放风险。
   - 14:51/15:07/15:37/16:08 的 `IM=fail` 中 **2 个邮箱目标 502**，飞书目标是否送达无法从日志确认（`notify_im` 目标分类 16:29 在改）；16:08/16:55 的 urgent 内存告警走 `IM=fail MAIL=fail → 仅留档`。
   - 12:30 slot3 已 15:53 published（发布侧闭环）；视频号 13:41 已恢复。

## 2. 本会话检查项

- 读：`state/im-channel` 对应配置（xhs-flow/config.json）、`notify_im.py` / `alert.py` / `notify_email.py`、`/tmp/dsh-postrestart-1045.log`、`/tmp/dsh-restart-1045.log`、`~/.dsh/restart.log`、`~/dsh-gateway/web-3080.log`、`launchctl list`、`dsh-watch*.log/out`、`state/alerts.log`、`state/audit/*`。
- 未做：任何重启/kickstart/kill、任何脚本/配置改动、任何消息投递、`list_sessions`、全盘 grep/find。

## 3. 交接

done: 第一手核验本封兜底邮件的时点（13:02:58 告警 / 13:03:32 首试 / 13:05:32 重试耗尽 / 13:07:23 建会话）与「非飞书故障」结论；本审计落盘；`state/alerts.log` 追加收口行。
open: RSS 3.6–3.7GB 待受控重启；Gmail 日额度耗尽；`notify_im` 目标分类改动待验证；pending 53 封待清；14:51–16:55 告警的飞书实际送达情况无日志可证。
next: IT/CFO 择机单执行人受控重启（先查在飞；直接 `launchctl kickstart -k gui/502/ai.dsh.web`，禁止 submit）；额度恢复后复测 `notify_email` + `Auto-Submitted` 不再建会话；值班以 `state/audit/2026-12-18-1045-restart-postmortem.md` 为准，不再重复立案。
