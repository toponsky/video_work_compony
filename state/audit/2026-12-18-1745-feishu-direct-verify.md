# 「!! 飞书通道失效」本会话独立核验与收口（2026-12-18 17:45）

> 本会话：lead（email 轮，13:34 建；触发邮件 `【视频翻拍公司】!! 飞书通道失效`，正文 `DSH age=14s ... 3 目标 Connection refused`，标题 `10:45 重启后核对异常`）。
> 定位：这是 10:45 重启风暴期间 13:01–13:04 生成的延迟回放兜底邮件之一，与 `2026-12-18-1045-restart-postmortem.md`、`2026-12-18-1628-feishu-fallback-email-closeout.md`、`2026-12-18-1705-feishu-fallback-email-verify.md` 同源。本文件只记本会话 16:47–17:45 的独立实测和最新状态，不重复根因复盘。

## 1. 结论

1. **飞书通道本身正常，不是飞书故障。** 16:47 管理 RPC `connection.status` = `connected` / `长连接运行正常`；16:59、17:05 单目标直投 `tgt_c61839c36c32e771` 均 `HTTP 200 {"sent":true}`（17:05 耗时 10.4s，偏高但成功）。本条已向鸣总飞书直投收口（含「16:59 单目标直投验证成功」说明）。
2. **13:04 那封「飞书通道失效」是 DSH 启动窗口连接被拒造成的误报**：10:45 一次性重启脚本被 `launchctl submit` 保活重跑 794 次，DSH 3080 端口在启动窗口不可达（`DSH age=14s`，3 目标全 `Connection refused`）；不是飞书凭据/长连接/目标配置问题。
3. **15:07/15:37 之后 IM 失败的真正短板是邮箱目标，不是飞书**：
   - 17:05 直接投递 2 个邮箱目标：`tgt_13268e761fe9ddf5` 44.6s → `HTTP 502 delivery-failed`；`tgt_ddbd78837e1e50b2` 49.4s → `HTTP 502 delivery-failed`。
   - 17:07 `notify_email.py` 直发：`550 5.4.5 Daily user sending limit exceeded`（ssl465 / starttls587 均失败）；Gmail Sent 停在 14:40:41（当日至此 517 封）。
   - `notify_im.py` 语义为「3 目标全部成功才算成功」→ 邮箱目标 502 会把整条记为 `IM=fail`，日志上看起来像飞书也坏了。
4. **IM 全链路已恢复**：`dsh-watchd.out` 17:11 起为 `IM=ok MAIL=fail`（17:10 urgent 内存告警经飞书+2 邮箱目标均发出；直发 SMTP 主告警仍因 Gmail 额度失败）。**今天只有直发邮件兜底不可用，飞书可用。**
5. **16:48 的一次全目标 502 是时点性抖动**：当时 `notify_im.py` 3 目标均 `HTTP 502 delivery-failed`；16:59/17:05 单目标直投恢复 200。与 DSH 高负载（RSS 3.6–3.9GB、CPU 100–145%）下的飞书 token 接口 15s 超时一致，不是通道配置故障。

## 2. 最新状态（17:19–17:45 实测）

- **DSH**：`pid=87118`，13:03:15 起，单实例，`--max-old-space-size=4096`；17:45 etime 04:41:57，RSS **3.64GB**（17:30 峰值 3.93GB），CPU 110%；`restart.log` 无新 start。17:10 urgent 内存告警已 `IM=ok MAIL=fail` 送达（飞书侧可达）。**OOM 风险仍在，未受控重启。**
- **邮件积压**：`state.json` 17:19 `pendingMessages=12`（16:47 为 40）、`deferred=138`、`sessions=517`；16:40 后仅 2 个新会话。旧告警回放接近清空，无新告警邮件会话（`Auto-Submitted` 生效）。
- **视频号/发布**：13:41 已恢复；slot1/2/3 published（slot3 15:48 补发）；18:00 档在表。

## 3. 本会话动作

- 只读核验 + 两次飞书单目标直投（16:59 探针、17:05 收口说明；均 `200 {"sent":true}`）；直接测了 2 个邮箱目标与 `notify_email.py`，确认 Gmail 额度耗尽。
- **未改任何配置/脚本/队列，未重启 DSH**（也未改 `notify_im.py`/`alert.py` 等会被其他会话并发编辑的共享文件）。
- 落盘：本文件；`state/alerts.log` 追加收口行。

## 4. 仍开放（与既有审计一致）

1. **P0 OOM/18:00 发布**：17:30 RSS 3.93GB，17:45 仍 3.64GB；18:00 发稿在即，受控重启用**单一执行人**直接 `launchctl kickstart -k gui/502/ai.dsh.web`（严禁 `launchctl submit`），避开 17:50 预检/18:00 发布，或等到 18:40 齐发核对后；本会话未执行。
2. **Gmail 日额度**：今日直发主告警/兜底不可用；需专用发信账号/中继或降 normal 邮件量；额度恢复后按 `2026-12-18-email-alert-session-storm.md` 做端到端验证。
3. **`notify_im.py` 未按目标分类**：建议返回每目标明细，`alert.py` 仅在**飞书目标**失败时补发「!! 飞书通道失效」，避免邮箱额度问题再误报飞书。
4. **旧告警邮件** pending 12 消化中；`/tmp` 一次性脚本未清。

done: 新增本审计；飞书单目标直投 2 条均 200 sent:true（16:59/17:05）；确认邮箱目标 502 + Gmail 550 额度耗尽；alerts.log 追加收口。
open: DSH RSS 3.6–3.9GB / 18:00 前受控重启待唯一执行人；Gmail 日额度；notify_im 目标语义；pending 12。
next: 值班/CFO 定重启时机；IT 修 notify_im 按目标分类；Gmail 额度恢复后复测。
