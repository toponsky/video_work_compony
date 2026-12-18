# 「!! 飞书通道失效」兜底邮件轮 · 本会话核验收口（2026-12-18 16:30）

> 本会话：lead（由兜底邮件《【视频翻拍公司】!! 飞书通道失效》/ 标题《10:45 重启后核对异常》触发的重复会话之一）。
> 只读核验；未重启、未改脚本/配置/队列/发布。

## 1. 这封邮件是什么

- 正文「发送失败：IM 投递 3 个目标；DSH age=14s，启动窗口内重试上限 120s」来自 `scripts/notify_im.py` 的 verbose 输出；3 个目标 = 1 个飞书 + 2 个邮箱（配置：`~/Documents/deepseek-harness/default-workspace/xhs-flow/config.json` → `notify.dsh_im.channels`）：
  - 飞书：`bot_83e62c29…` → `tgt_c61839c36c32e771`
  - 邮箱：`email_20ddfbb0946a15d2d0b69a54` → `tgt_13268e761fe9ddf5`、`tgt_ddbd78837e1e50b2`
- `DSH age=14s` = `dsh_watch`/postrestart 轮刚 kickstart 出的短命进程（`--max-old-space-size=4096` 一直生效）；`Connection refused` 是因为该进程在监听前/刚起即被下一轮 `kickstart -k` 踢掉。`startup window` 的 120s 重试在「每 ~10s 重启一次」下没有一次能连上。
- `alert.py` 在 IM 全目标失败后补发兜底邮件「!! 飞书通道失效」，该邮件被 dsh-im 邮箱通道当作用户来信 → 本会话（75 个同类会话之一，见 `2026-12-18-email-alert-session-storm.md`）。
- 因此：**「飞书通道失效」是症状/误报，不是飞书故障**；飞书侧 13:05 告警 `IM=ok`，14:31 直投目标 `200 {"sent":true}`（其他会话实测）。

## 2. 根因与已完成的处置（引用既有审计）

| 问题 | 根因 | 处置/记录 |
|---|---|---|
| 10:45 重启后 2h13m 异常 | 一次性重启脚本被 `launchctl submit` 保活，10:50:14–13:03:04 每 ~10s `kickstart -k`，共 793 次；`FAIL_NO_4096`=ps 竞态，`FAIL_WATCHER_DEAD`=首次 kickstart 连带杀看守 69065 | `2026-12-18-1045-restart-postmortem.md`；13:03:15 起 pid 87118 单实例稳定；loop job 已移除；`/tmp/dsh-restart-1045.sh` 加过期 guard |
| 邮件→会话风暴（72 个《10:45…》+75 个《!! 飞书通道失效》） | `notify_email.py` 告警邮件无 `Auto-Submitted`，被 dsh-im email 通道当作用户来信建会话 | `2026-12-18-email-alert-session-storm.md`；已加 `Auto-Submitted: auto-generated` + `X-Auto-Response-Suppress: All`（15:15） |
| alert.py 误报「飞书通道失效」与重复兜底 | DSH 不可达也补发兜底；同题无冷却 | 已改 `alert.py`：DSH 不可达/IM+MAIL 均失败时仅留档不补发（15:32）；`dsh_watch` 加重启风暴检测 |
| 12:30 slot3 未发 | 停机期错过档期；LATE 规则不盲发 | 15:53 已 `published`（发布侧处置） |

## 3. 16:25 实测现状与仍开放风险

- DSH：仅 1 个 `dsh --profile web` = pid **87118**（13:03:15 起，etime 3h21m，`--max-old-space-size=4096`）；RSS **3.59–3.75GB**（16:03 3757 / 16:19 3589 / 16:24 3648MB），**已超 3.5GB 提前线、逼近 4GB 上限**；`dsh_watch` 正常每 5 分钟记录，16:08 起 urgent 告警被 30min 去重压制。
- 告警送达：**16:08 urgent「内存逼近上限」`IM=fail MAIL=fail`**（`dsh-watchd.out`；新 alert.py 仅留档）。原因：① Gmail 日发信额度耗尽（`550 5.4.5`，今日 email 兜底不可用）；② 高负载下 DSH 调飞书 `tenant_access_token` 多次 15s 超时（`web-3080.log`；外网 `open.feishu.cn` 现可 1.6s 连通，属时点性）。→ **今天 owner 可能收不到内存告警，只剩日志/飞书直投。**
- `dsh-email` pending 40 封 / deferred 115（15:32 起 58→40，回放风险仍在，建议清空/跳过旧告警邮件）。
- 18:00 档（slot4/5）在表；若 16:00–18:00 间 OOM，将重演今天上午的档期影响。12:30 slot3 已 published。
- 受控重启：按 10:45 事故后的分工由 IT/CFO（28adf745 / 9d95e6d2）决定唯一执行人与时机；**本会话未重启**。

## 4. 建议（交 IT/CFO）

1. **尽快定受控重启**：RSS 持续 3.6–3.75GB，18:00 发布前是窗口；按 `2026-12-18-restart-inflight-checklist.md` 查在飞后单次 kickstart，并确认 4096/单实例/看守/lock/armed。
2. **清理 dsh-email pending 旧告警**，避免 Auto-Submitted 修复前的积压继续回放成新会话。
3. **告警链路第三兜底**：IM+MAIL 均失败时写本地显著告警/系统通知；Gmail 额度耗尽要落审计（今天已静默丢 15:07/15:37/16:08 三条内存告警）。
4. **飞书投递超时**：查高负载下 outbound 代理/连接池；`dsh_watch` 告警的 120s 重试应覆盖 15s token 超时。
5. **防再发**：禁 `launchctl submit` 做一次性重启；告警同题 30min 冷却；核对脚本去 ps 竞态；重启后立即恢复被杀的 LaunchAgent 看守。

done: 本文件 + `state/alerts.log` 16:30 收口行；只读核验，未改别人已修脚本。
open: RSS 3.6–3.75GB 待受控重启（IT/CFO）；16:08 urgent 未送达；Gmail 额度、飞书时点超时、pending 40 待 IT 清；18:00 档风险。
