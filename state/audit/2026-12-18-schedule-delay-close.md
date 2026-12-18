# 调度投递延迟告警（11:13 邮件）收口 · 去重修复 + 重启风暴判据（2026-12-18）

> 本会话（IM，session lead）收到的用户来信：`【视频翻拍公司】调度投递延迟：22 项 >10min（最大 570.3min）`（正文时间 11:13）。
> 关联：`2026-12-18-dsh-oom-schedule-delay.md`（22 项根因=夜间 OOM/llhttp）、`2026-12-18-1045-restart-postmortem.md`（10:50–13:03 重启风暴）、`2026-12-18-email-alert-session-storm.md`（告警邮件→新会话风暴）、`2026-12-18-1045-postrestart-storm.md`。
> 一句话：**22 项是 12-17 21:40–12-18 07:08 停机积压（07:09 补投），不是新故障；11:13 邮件之所以反复出现，是 `check_schedule_delay` 没有按「批次/交付时刻」去重（同题 08:46–14:34 共 13 次），且告警邮件被 DSH 邮件通道当作用户来信新建会话（已另行修复）。本会话修掉去重，并给 `dsh_watch` 加了「重启风暴」判据。**

## 1. 22 项从哪来、为什么反复告警

1. **22 项本身**：12-17 21:38:59 DSH web 堆 OOM，launchd 拉起时又遇 llhttp 9.3→9.5 缺 dylib；直到 12-18 07:08 补兼容软链，07:09:14–07:10:47 一次性补投 31 条 occurrence，其中 22 项 `lastDelivery` 延迟 >10min（60–570.3min）。根因与修复（heap 4096、pin llhttp、dsh_watch）见 `2026-12-18-dsh-oom-schedule-delay.md`。
2. **误复发**：旧 `check_schedule_delay` 每轮只看每个 active 任务的 `lastDelivery` 是否 >10min；只要该任务没有再次交付，同一批 07:09 条目的 `lastDelivery` 永远迟到。`alert()` 默认只按 key「schedule-delay」做 60min TTL → 每过 1 小时再报一遍。08:46–14:34 共发 **13 次**（`state/alerts.log`），其中 11:12:38 与 11:13:24 相隔 46 秒（两次心跳/重启窗口）。
3. **叠加第二批**：10:50:14–13:03:04 的「重启风暴」（`launchctl submit` 一次性重启脚本被 launchd KeepAlive 每 10s 重跑，共 793 次 kickstart / 771 次 start-dsh）又造成 6 项 12:00–12:40 任务迟到（12:30 发布/复盘 31.7min、12:00 补采/登录自检/热点扫描 61.8–62.2min 等）；它们在 13:01–13:02 补投，旧逻辑在 13:33/14:34 又把 22 项旧积压与 6 项新延迟合并重报（28–30 项）。
4. **放大器（另一会话已修）**：告警邮件原先由 `scripts/notify_email.py` 裸发，没有 `Auto-Submitted: auto-generated`；DSH 的 dsh-im 邮件通道把每封告警当用户来信，各新建一个会话（POSTRESTART 72 个、飞书失效 75 个），形成「告警→新会话→更多负载→更多告警」。`notify_email.py` 已加该头（见 `2026-12-18-email-alert-session-storm.md`）；`alert.py` 已加同题去重（见其 15:32 改动与测试）。

## 2. 本会话改动

### 2.1 `scripts/heartbeat.py`：调度延迟按「交付批次」去重（不再每小时重报旧积压）

- 新增 `state/schedule-delay-seen.json`：键 = `title|scheduledAt|deliveredAt`（同一任务的新一轮延迟交付会生成新键，仍会告警）。
- `check_schedule_delay`：
  - 只对 **未见过** 的迟到条目发告警；标题 `调度投递延迟：新增 N 项 >10min（最大 Xmin）`，有旧积压时追加 `；历史积压 M 项已告警`；正文只列新增项。
  - 无新增时只写 `heartbeat.log`：`schedule-delay: 0 新增；历史积压 28 项已告警过（…不重发）`，不告警、不追加 audit。
  - `state/audit/YYYY-MM-DD-schedule-delay.json` 仅在出现新批次时追加，条目带 `new_late / backlog_already_alerted / max_delay_new / max_delay_all`（保留 `late` 全量列表兼容旧读法）。
  - 首次运行若 seen 不存在：从当天已有 audit 的条目做种（那些批次此前已告过），避免上线后再补发一次旧积压。
  - 去重键按批次 hash 区分（`schedule-delay:<hash>`，TTL 6h）；`alert()` 改为返回 bool：**发送异常/未发出不标记 seen，下一轮重试**；成功后写 seen，并保留 7 天。
- 配套测试：`scripts/tests/test_schedule_delay_dedup.py`（6 项：准点不报、首批只报一次、同批静默、新批只报新增、旧 audit 做种、发送失败重试）。

### 2.2 `scripts/dsh_watch.py`：新增「重启风暴」判据

- 旧看守只会在 5 分钟采样点时报「重启了」，且 30min 去重掩盖了持续风暴；本次事故 2h13m 后才被人发现。
- 新增 `restart_storm()`：统计 `~/.dsh/restart.log` 最近 10 分钟 `start-dsh.sh (launchd) start` 次数；**≥4 次** → urgent「DSH 重启循环（10 分钟 N 次）」，正文带 `launchctl list` 中残留的 `dsh.restart/postrestart` 标签、`launchctl remove <label>` 处置、以及「重启只用 `launchctl kickstart -k gui/$(id -u)/ai.dsh.web`，不要 `launchctl submit` 一次性脚本」的提示；0 次时不写噪音。
- 配套测试：`scripts/tests/test_dsh_watch_restart_storm.py`（4 项：只数 10 分钟窗、≥4 报风暴、单次不误报、恰好 4 报）。

### 2.3 其它（不重复改，已由同窗完成并核验）

- `~/dsh-gateway/.env` 的 `DSH_TOKEN` 地雷：另一会话 15:17 已改为 `caddy.env` + compose `env_file`，`start-dsh.sh` 改写 `caddy.env`、README 同步；本会话核验：`.env` 已不存在、`caddy.env` 600、`docker compose config -q` 通过、`bash -n scripts/start-dsh.sh` 通过。（该地雷只在从 `~/dsh-gateway` 作 cwd 手动起 DSH 时触发，是 13:00 那次 rc=1 的原因；风暴主因是 `launchctl submit` KeepAlive。）
- 若未来做受控重启：先确认 `launchctl list | grep -E 'restart-1045|postrestart|submittest'` 无残留，**直接** `launchctl kickstart -k gui/502/ai.dsh.web`；重启后核单实例、`--max-old-space-size=4096`、`restart.log` 只多 1 条 start。

## 3. 验证（2026-12-18）

- 单测：`test_schedule_delay_dedup.py` 6/6；`test_dsh_watch_restart_storm.py` 4/4；原有 `test_dsh_watch_dedupe.py` 6/6；`test_alert_parallel.py` 全过。
- 真实心跳（新逻辑已生效）：
  - 15:35:11 / 15:50:12 / 16:05:13 / 16:20:14 `heartbeat.log` 均为 `schedule-delay: 0 新增；历史积压 28 项已告警过（最大 570.3min，不重发）`；
  - `alerts.log` 自 14:34:30 后**再无**「调度投递延迟」告警（14:34 是旧逻辑最后一次）；
  - `state/schedule-delay-seen.json` 30 键；`state/audit/2026-12-18-schedule-delay.json` 停在 27 个快照（最后 15:20:10，旧逻辑），新逻辑不再每轮追加。
- 真实 `dsh_watch`：16:19–16:34 多轮正常执行；`restart_storm()` 实测最近 10 分钟 0 次（最近 240 分钟 233 次，全部在风暴窗 12:20–12:59），未误报；启动参数有重启风暴提示（测试覆盖 5 次/10min）。
- 当前状态（16:38）：DSH `pid 87118` 已稳定 3h35m；RSS 在 2.5–3.7GB 间摆动（16:24 最高 3.65GB，16:34 2.56GB，16:38 2.98GB）；18:00 档（发布/热点/会计周结）均 active；12:30 档 slot3 已于 15:48:15 published。

## 4. 未结 / 风险

1. **DSH 内存仍逼近 4096 heap**：RSS 多次 >3.2GB（15:37 3698MB、16:08 3611MB），`dsh_watch` urgent 因 30min 去重/Mail+IM 失败未必触达值班。**18:00 前需按 `2026-12-18-restart-inflight-checklist.md` 评估单执行人受控重启**（直接 kickstart；重启前确认无 submit 残留）。
2. **告警可达性**：Gmail 日发信额度 15:02 起耗尽，邮件兜底今天不可用（`notify_email.py` 已加 Auto-Submitted，但额度恢复前发不出去）；飞书/IM 通道曾失败，需值班确认 18:00 前后告警能到人。
3. **旧告警邮件已生成的重复会话**（~147+）由 lead/值班清理；`list_sessions` 禁调、重启后不要全量扫描。
4. `/tmp/dsh-restart-1045.sh` 等一次性脚本已加过期 guard，但仍在 `/tmp`；**任何人不得再 `launchctl submit` 它们**。
5. 12:30 档 slot3 已 published（15:48:15）；slot4/5 仍 ready，等 18:00 批（属正常排期，不是本次故障遗留）。

---
done: `scripts/heartbeat.py` 调度延迟按交付批次去重 + `state/schedule-delay-seen.json` + `scripts/tests/test_schedule_delay_dedup.py`；`scripts/dsh_watch.py` 新增重启风暴判据（≥4 次/10min）+ `scripts/tests/test_dsh_watch_restart_storm.py`；核对 `caddy.env` 网关修复（同窗完成）；本审计。
open: DSH RSS 仍可能 >3.2GB，18:00 前受控重启待值班/CFO 定；Gmail 额度耗尽（邮件兜底不可用）；重复会话清理与告警可达性。
next: 值班/IT 按 checklist 在 18:00 前决定并执行**单次** `launchctl kickstart -k gui/502/ai.dsh.web`（禁止 submit）；恢复邮件额度后按 `2026-12-18-1555-alert-channel-verify.md` 做端到端验证。
