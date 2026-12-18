# 「调度投递延迟：22 项 >10min（最大 570.3min）」12:30 告警轮收口（lead，email 轮）

> 触发：`state/alerts.log` 2026-12-18T12:30:22+00:00 urgent《调度投递延迟：22 项 >10min（最大 570.3min）》；
> 邮件落本会话 `session-b5e2f0a0`（14:02 建；12:30 的告警邮件走到 14:02 才进邮箱）。
> 关联：`2026-12-18-dsh-oom-schedule-delay.md`（OOM 根因/IT 修复）、`2026-12-18-1045-restart-postmortem.md`（重启风暴）、`2026-12-18-email-alert-session-storm.md`（告警→会话风暴）、`2026-12-18-1555-alert-channel-verify.md`（通道）、`2026-12-18-1535-mail-im-alert-gap.md`（邮件积压）。

## 1. 结论

1. **告警数字属实，但 12:30 这一轮 22 项全部是 12-17 夜间的历史积压，不是 12:30 新延迟。** `check_schedule_delay` 扫每个任务 `lastDelivery`（无时间窗）：22 项 scheduledAt 全在 12-17 21:40–12-18 06:10，delivered 07:09–07:10（DSH web 12-17 21:38:59 堆 OOM → 07:08 软链修复后批量补投）；**12:30 批当时（12:31:08 快照）0 项延迟**。
2. **12:30 批确有真延迟，13:01–13:02 才投出（22.1–62.2min）**，原因 = 12:20–13:03 的重启风暴（10:50 一次性重启脚本被 `launchctl submit` 保活重跑 793 次；13:03:15 起 pid 87118 稳定，见 postmortem）。受影响 6 项：每日复盘 31.7 / 每日发布-12:30 31.7 / 视频号补采 61.8 / 三平台齐发核对 22.1 / 发布前登录自检 62.2 / 热点扫描 62.2。
3. **重复告警是设计缺陷，已由并行 lead 15:27 修**：旧逻辑对同一批历史积压每小时重复告警（今天 08:46–14:34 共 13 条《调度投递延迟》），每封告警邮件 → 一个新会话 → 推高宿主内存（见 storm 审计）。新逻辑按 `(title, scheduledAt, deliveredAt)` 去重 + 批次 key（6h TTL）+ 发送失败不标 seen；本会话 16:15 直接调 `check_schedule_delay` 实测 `schedule-delay: 0 新增；历史积压 28 项已告警过（最大 570.3min，不重发）`；**14:34 之后无新《调度投递延迟》**（15:35 的是 12:30 旧告警邮件回放，不是新告警）。
4. **告警影响已收口**：
   - 12:30 复盘/补采：13:01:42/45 补投后执行，`reviews/data-2026-12-18.md` / `reviews/benchmark-2026-12-18.md` 于 13:01:45/46 落盘（报告已标数据时效：视频号 21.5h、小红书 32.0h 过期，不代表实时）。
   - 12:30 slot3（B3 `20261216-c27-dogtable-3shot`）：12:30 任务 13:01:43 才投（LATE +31.7min），发布会话 `31dd110f` 核到 slot3 仍 ready、按 LATE 规则判断中被 13:03 重启打断 → 未发 → 13:49 / 14:49 两次《12:30 档 slot3 应发未发》urgent；**15:48:16 视频号 / 15:48:52 抖音 / 15:49:18 小红书三平台发出**，队列现 `published`（迟到 3h18m；补发由发布侧/值班执行，本会话未发布）。
5. **宿主仍未脱险**：16:34 pid 87118 etime 3h31m / RSS 3.67GB（15:37 起多次 >3.2GB「逼近上限」，heap 上限 4096MB）；受控重启由 IT/CFO 按 `2026-12-18-restart-inflight-checklist.md` 决定。**告警通道半残**：Gmail 日发信额度耗尽 → 邮件直发/2 个邮箱目标 502，仅飞书可达；15:07/15:37 两次内存 urgent 的邮件侧均未送达（详见 1555 审计）。

## 2. 证据

| 时间 | 事实 | 来源 |
|---|---|---|
| 12:30:22 / 12:31:08 | 告警 22 项；12:31:08 快照 22 项 scheduledAt 全 <12:00、delivered 07:09–07:10 | `state/alerts.log`、`state/audit/2026-12-18-schedule-delay.json` |
| 13:01:42–13:02:12 | 6 项 12:00–12:40 任务补投（22.1–62.2min） | `~/.dsh/storages/schedule.json` lastDelivery |
| 13:33:50 / 14:34:30 | 30 项 / 28 项（22 旧 + 6 新）；14:34 后无新《调度投递延迟》 | `state/alerts.log` |
| 15:27 | `scripts/heartbeat.py` 去重落地；`state/schedule-delay-seen.json`（15:20:10 种入 28 项，现 30 key） | `git diff`、`state/schedule-delay-seen.json` |
| 15:33 | `scripts/tests/test_schedule_delay_dedup.py` 6 用例；本会话复跑 6/6 PASS | 测试输出 |
| 16:15:41 | 直接调 `check_schedule_delay`：`0 新增；历史积压 28 项已告警过（最大 570.3min，不重发）` | 本会话 |
| 15:48:16–15:49:18 | slot3 三平台 success；队列 `published` | `state/publish-channels.log`、`content/queue/2026-12-18.json`、`state/publish-ledger.json` |
| 16:34 | pid 87118 / RSS 3,673,684KB；12-18 队列 1–3 published、4–5 ready（18:00 档） | `ps`、queue |

## 3. 本会话动作 / 边界

- 只读核验 + 复跑去重测试 + 直接调 `check_schedule_delay` 验证；写本审计；`state/alerts.log` 追加收口行。
- **未**重启 DSH；**未**改 `heartbeat.py` / `alert.py` / `notify_email.py` / `notify_im.py`（去重与 Auto-Submitted 由并行 lead 落地）；**未**发布、未改队列/ledger/决策。
- 未调 `list_sessions`、未全盘 grep（避免再次推高内存）。

## 4. 未完成 / 风险（请裁）

1. **宿主 OOM 风险未解除**：RSS 3.4–3.83GB 震荡、heap 4096；是否/何时受控重启由 IT/CFO 定（单执行人、禁 `launchctl submit`、按 checklist；重启补投前先处理邮件 pending）。
2. **告警通道**：Gmail 额度恢复前邮件兜底不可用；`notify_im` 仍「3 目标全成功才算 IM 成功」→ 邮箱 502 会把飞书成功误报成「飞书通道失效」。建议按 1555 审计改 per-target 语义 + `alert.py` 同标题冷却。
3. **邮件 pending（53 封，15:32 数据）**：回放成新会话的风险仍在（1535 审计），建议清空/跳过该批。
4. 12:30 slot3 迟到 3h18m，是否计入复盘/是否报鸣总由 CFO 定（本会话只报事实）。

done: 本审计落盘；`state/alerts.log` 追加 16:36 收口行；复跑去重测试 6/6、实测 `0 新增`；核验 slot3 三平台已发、复盘/补采已落盘。
open: 宿主 RSS 3.67GB 待受控重启；Gmail 额度 / 邮件 pending 回放 / `notify_im` 语义待 IT；slot3 迟到是否报鸣总待 CFO。
next: IT/CFO 在 16:15/16:30/17:30/18:00 档前按 checklist 定受控重启；18:00 档（slot4 c25 + slot5 v15）照发；告警通道按 1555 审计改 per-target 语义。
