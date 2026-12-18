鸣总：10:45 重启后核对异常已查清并加固，结论如下。

① 根因：10:46 提交的一次性重启脚本被 `launchctl submit` 保活，10:50–13:03 每 10s 重跑 `kickstart -k`（793 次），DSH 两小时「刚起就被杀」；**不是 4096 堆丢失**。13:03:15 起 pid 87118 已稳定恢复。
② 告警误报：`FAIL_NO_4096` 是核对脚本 ps 竞态；看守 69065 在 12:15 前一直正常，12:16 起 DEAD 是按计划清理（不是 10:50 被杀）。12:15 前视频号未恢复属另一场登录失效，13:41 已扫码恢复；12:30 slot3 已于 15:48 补发。
③ 已加固：`gateway/.env` 删除改 `caddy.env` + `env_file`；重启统一 `launchctl kickstart -k` + `restart-dsh.sh` 90s 节流；3 个 transient job 已移除；`/tmp` 重启脚本加过期 guard；告警邮件加 `Auto-Submitted` 防再建会话风暴。
④ 当前风险：DSH RSS 3.6–3.8GB（>3.5 提前线，15:07/15:37/16:39 urgent），尚未重启；新启动路径已配好但未实战，建议 17:30 前由单一执行人直接 kickstart（勿 submit；避开 17:50/18:00/18:40）。今日 Gmail 额度用尽，邮件兜底不可用，飞书+日志为准。

复盘：state/audit/2026-12-18-1045-restart-postmortem.md；加固复核：state/audit/2026-12-18-1605-dsh-restart-hardening.md
