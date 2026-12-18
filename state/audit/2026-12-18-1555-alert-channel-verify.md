# 「!! 飞书通道失效」告警邮件核对 + 当前通道/内存状态（2026-12-18 15:55）

> 本会话：lead（`session-406d1483-dd11-4207-83d7-84c8e538b1a4`，email 轮，13:30 建）。
> 触发邮件：`From/To: yimingliu0216@gmail.com`；主题《【视频翻拍公司】!! 飞书通道失效》；
> 正文 `发送失败：IM 投递 3 个目标；DSH age=15s，启动窗口内重试上限 120s；bot-not-connected 可延至 60s`
> + 3 个目标 `连接失败: [Errno 61] Connection refused（可重试）`；标题「10:45 重启后核对异常」。
> 关联：`2026-12-18-1045-restart-postmortem.md`（根因/收口，session-28adf745）、`2026-12-18-1038-feishu-503-bot-not-connected.md`。

## 1. 结论

1. **飞书通道本身没坏。** 这封「!! 飞书通道失效」是 `alert.py` 在 **IM 投递失败**时的兜底邮件（不是飞书 bot 故障）。
   当时（12:48–12:58）DSH web 正处在 10:50:14–13:03:04 的「重启风暴」里（一次性重启脚本被 `launchctl submit` 保活、每 ~10s 重跑一次 kickstart，共 793 次，见 postmortem）：
   - `3080` 端口反复处于「刚被 kickstart 杀掉 / 尚未 listen」→ `notify_im` 3 个目标全部 `Connection refused`；
   - 兜底走 `notify_email.py` 直连 Gmail SMTP（不经过 DSH）→ 发成功 → 邮件通道于 13:28 建本会话；
   - `DSH age=15s` 对应的是每 ~10s 被换掉的短命 node，不是 DSH 正常运行时的年龄。
2. **13:03:15 起已恢复稳定**：`ai.dsh.web` = pid **87118**（单实例，`--max-old-space-size=4096`），`restart-1045` / `postrestart-1045` 两个 transient job 均不在 `launchctl list`；`~/.dsh/restart.log` 之后无新 start。
3. **15:10 实测飞书可用**：直投 `tgt_c61839c36c32e771` → `HTTP 200 {"sent":true}`（5.5s）。本会话 15:10 已发一条「通道核对」到鸣总飞书。
4. **但告警通道目前是「半残」状态（新发现）：**
   - **Gmail 当日发送限额用尽**：`notify_email.py` 直发返回 `550 5.4.5 Daily user sending limit exceeded`（ssl465/starttls587 均失败）。
   - **dsh-im 的 2 个邮箱目标（`tgt_13268e761fe9ddf5` / `tgt_ddbd78837e1e50b2`）走同一 Gmail → `HTTP 502 delivery-failed`**；只有飞书目标（`tgt_c61839c36c32e771`）成功。
   - **高负载下飞书 API 偶发超时**：`web-3080.log` 出现 16 次 `tenant_access_token/internal` 请求 `timeout of 15000ms exceeded`（另有 DeepSeek 模型列表 5s 超时）；空闲时 curl 直连 open.feishu.cn 约 0.9s，16:06 飞书直投耗时 11.5s。→ 15:07/15:37/16:08 的 urgent 是否实际抵达飞书**无法从日志确认**。
   - `notify_im` 的语义是「3 个目标全部 sent:true 才算成功」→ 14:51 起 `dsh_watch` 每次告警都显示 `IM=fail MAIL=fail`；其中 2 个邮箱目标必败（502），飞书目标在正常时可达、高负载时可能超时；`alert.py` 旧逻辑还会因此补发「!! 飞书通道失效」兜底邮件（现在直发邮件也会 550，15:32 后改为 IM/MAIL 均失败时只留档、不补发）。
   - 影响：**「飞书失效」兜底邮件在 Gmail 限额恢复前发不出去**；`normal` 级告警还会继续消耗本已用尽的额度；`IM=fail` 不能直接等同于「飞书没送到」。

## 2. 当前内存状态（15:53 实测）

- pid 87118：RSS **3386MB**（etime 2:49:49，CPU 115%，load 3.87/4.23/4.76）。
- 15:07 首次 `urgent DSH web 内存逼近上限`（3271MB）；15:37 再次 urgent（**3698MB**）；15:43 峰值 **3717MB**；之后回落到 3386MB。
- 15:12–15:48 的 8 次「内存逼近上限」因 30min 去重被 `ALERT_SUPPRESS`；15:07、15:37、16:08（去重窗口过期后）三次 `alert.py` 均为 `IM=fail MAIL=fail`；按 §1.4，邮箱侧确定未达，飞书侧无法从日志确认（16:06 本会话直投已送达）。
- 阈值 3200MB 已多次越线，heap 上限 4096MB；16:14 曾回落到 1228MB（GC/会话结束），16:19 又回到 3589MB；load 已从 10+ 回落到 4 左右。重启与否按 postmortem §7 建议由值班/IT 在低峰期定；本会话不自行重启。

## 3. 本会话动作（只读 + 通道验证）

- 15:10 飞书直投 `tgt_c61839c36c32e771` 验证 → `200 {"sent":true}`。
- 15:45 探测 2 个邮箱目标 → 均 `HTTP 502 delivery-failed`；`notify_email.py` 直发 → `550 5.4.5`。
- 16:06 经飞书向鸣总补发一条「通道 + 内存 + Gmail 限额」状态说明（仅飞书目标，`200 {"sent":true}`，11.5s；此时 RSS 3.85GB）。
- **未重启 DSH、未改 `start-dsh.sh` / `dsh_watch.py` / `alert.py` / `notify_im.py`**（`.env→caddy.env` 与 `Auto-Submitted` 已由其他会话改好）。

## 4. 建议

1. **Gmail 限额**（今日 10:50–13:03 告警风暴 + 兜底邮件把日额度打满）：换发件账号 / 改用 SMTP 中继；限额恢复前不要依赖邮件；降低 `normal` 级邮件量。
2. **告警聚合语义**：`notify_im` 目前「3 目标任一失败 = 整条失败」，会把「邮箱目标 502」误报成「飞书通道失效」。建议区分 per-target 结果：飞书成功即 IM 成功，失败目标单独列出；`alert.py` 只在「飞书目标失败」时才发「!! 飞书通道失效」。
3. **内存**：RSS 3200–3717MB 区间波动；如做受控重启，按 postmortem 用单执行人直接 `launchctl kickstart -k gui/502/ai.dsh.web`（**禁止 `launchctl submit`**），重启后立即恢复扫码看守并核 16:15/16:30/17:30/18:00 任务；重启前按 `state/audit/2026-12-18-restart-inflight-checklist.md` 核在飞。
4. 根因防复发按 `2026-12-18-1045-restart-postmortem.md` §5 落实（submit 禁令、核对去竞态、看守恢复、单执行会话、告警去重）。

done: 飞书直投验证通过；邮箱目标/直发邮件 550 限额定位；15:56 飞书补发状态；本审计落盘。
open: Gmail 限额（需换账号/降量）；`notify_im` 部分成功误报（建议改）；RSS 高位（受控重启待定）。
