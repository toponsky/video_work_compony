# 《!! 飞书通道失效》/ 标题《10:45 重启后核对异常》邮件轮 · 收口（2026-12-18 17:38）

> 本会话：lead（`session-c3f0c01f-8524-4a75-88f2-05dab084fea3`，email 轮，14:04:32 建）。
> 触发邮件：`From/To yimingliu0216@gmail.com`，主题《【视频翻拍公司】!! 飞书通道失效》，正文「发送失败：IM 投递 3 个目标；DSH age=13s，启动窗口内重试上限 120s；bot-not-connected 可延至 60s」，3 目标首次均 `连接失败: [Errno 61] Connection refused（可重试）`；标题：`10:45 重启后核对异常`。
> 权威关联：`2026-12-18-1045-restart-postmortem.md`（根因）、`2026-12-18-1045-postrestart-storm.md`（风暴取证）、`2026-12-18-email-alert-session-storm.md`（邮件→会话放大与修复）、`2026-12-18-1307-feishu-fallback-firsthand.md`（13:02:58 轮第一手时点）。
> 本会话动作：只读核验 + 1 次飞书直投补送；未重启、未改脚本/配置/队列。

## 1. 结论

1. **飞书通道未坏。** 本邮件是 `alert.py` 在 IM 投递失败（DSH 本地 3080 不可达）时补发的兜底邮件；不是飞书 bot 掉线。
2. **本封来自 10:50:14–13:03:04「重启风暴」**：一次性重启脚本被 `launchctl submit` 保活、每 ~10s 重跑并 `kickstart -k`，共 793 次；期间 DSH 反复被杀、3080 不监听 → `notify_im` 对 3 目标 `Connection refused`，120s 启动窗口重试耗尽 → 兜底邮件。正文 `DSH age=13s` 对应彼时刚被 kickstart 的短命 node（风暴中任意一轮；无法仅凭 age 唯一精确到分钟，机制与 13:02:58 轮相同）。
3. **迟到 1 小时是因为邮件积压**：风暴期间 DSH 收不了信；13:03:15 恢复后，dsh-im 邮箱通道 14:04 / 14:24–14:28 分批回放旧告警邮件（14:04 批 7 封，年龄 13–16s，含本封），每封被当用户来信新建会话。当日同类重复会话约 170 个（《10:45 重启后核对异常》72+、《!! 飞书通道失效》75+），推高 load/RSS，是本次事故的次生放大器。
4. **当前（17:36）**：飞书正常 —— 本会话 16:19 直投飞书 `tgt_c61839c36c32e771` 返回 `HTTP 200 {"sent":true}`（5.27s）；16:39 urgent 内存告警 `IM=ok`。**但 OOM 风险仍高**：DSH pid 87118 单实例（13:03:15 起，`--max-old-space-size=4096`）RSS 3.55GB（17:22 峰值 3925MB，超 3.2 urgent / 3.5 提前线）；**18:00 发布档临近，受控重启时机待 IT/CFO 定**。
5. **今日 email 兜底不可用**：Gmail 日发信额度 15:32 起耗尽（`550 5.4.5`），14:51 起多轮 `MAIL=fail`；今日告警只剩飞书 + 日志。飞书侧 16:13 曾 `HTTP 502 / 15s token 超时`，16:17 复投成功（`notify_im.py` 17:32 在改目标分类 / 邮箱次通道失败不再整条判 fail）。

## 2. 已落地修复（他会话，本会话只读复核）

| 修复 | 落点 | 效果 |
|---|---|---|
| 禁止一次性 `launchctl submit`；重启用单次 `kickstart -k`；`/tmp/dsh-restart-1045.sh` 加过期 guard；`start-dsh.sh` 写 `caddy.env` | 重启风暴根因 | 不再每 10s 踢 DSH |
| `notify_email.py` 加 `Auto-Submitted: auto-generated` + `X-Auto-Response-Suppress: All` | 15:14，止住告警邮件→新会话 | 告警邮件不再被邮箱通道建会话；人收信/回信不受影响 |
| `alert.py` 同题去重（urgent 10min/normal 30min）+ DSH 不可达/IM+MAIL 双失败不补发「飞书通道失效」+ 兜底 10min 冷却 | 15:32 起，17:23 加固 | 96 条同题告警/兜底邮件不再重演 |
| `dsh_watch.py` 重启风暴检测/去重 | 15:26 | 不再按旧判据刷告警 |
| `notify_im.py` 目标分类（邮箱次通道失败不整条判 fail） | 17:32 在改 | 飞书成功不再因邮箱额度耗尽被报成 IM 全失败 |

## 3. 本会话动作与证据

- 只读核验：`state/im-channel` 对应 `xhs-flow/config.json`（1 飞书 bot + 2 邮箱目标，均走本地 `3080/api/dsh-im/delivery/messages`）、`notify_im.py`/`alert.py`/`notify_email.py`、`/tmp/dsh-postrestart-1045.log`、`/tmp/dsh-restart-1045.log`、`~/.dsh/restart.log`、`~/dsh-gateway/web-3080.log`、`dsh-watch*.log/out`、`state/alerts.log`、`state/audit/*`、邮箱 `state.json`。
- 通道探针：`POST /api/dsh-im/delivery/messages`（`bot_83e6…` + `tgt_c61839c36c32e771`）→ 200 `{"sent":true}`（16:19，5.27s；飞书 token API 16:09 三次 200/0.9s）。
- **补投**：因 16:08 内存 urgent 告警 `IM=fail MAIL=fail` 仅留档，16:19 向飞书直投「DSH web 内存逼近上限 3.61–3.77GB + 根因/现状/待决」简报，返回 `{"sent":true}`。
- 未做：重启/kickstart/kill、改脚本/配置、发布、`list_sessions`、全盘 grep（仅限目录/`--include`）。

## 4. 交接

done: 核验本封=重启风暴期兜底邮件、非飞书故障；16:19 飞书直投补送内存告警风险（sent:true）；本审计落盘；`state/alerts.log` 追加收口行。
open: ①DSH RSS 3.5–3.9GB 待 IT/CFO 定受控重启（**18:00 前 1h 内避免反复踢**；重启前看 `pendingMessages`（17:36=5），按 `2026-12-18-restart-inflight-checklist.md`；禁止 `submit`）；②Gmail 日额度耗尽，今日 email 兜底不可用；③`notify_im.py` 目标分类改动待验证；④旧告警邮件 pending 5 封待排空；⑤飞书 token 偶发 15s 超时（16:13 502）建议调大超时/加重试。
next: 值班以 `2026-12-18-1045-restart-postmortem.md` 为准，不再立案；18:00 档发布照常；重启后核 pid/4096/看守/lock/armed。
