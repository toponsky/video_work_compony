# sph 12-21 23:4x 再次掉线：根因核查（IT，2026-12-22 00:30）

## 结论：TTL≈24h 到期，不是「扫后未稳」/无新根因
- 最后一次成功恢复：**2026-12-20T23:39:32**（`state/sph-login-recover.log`：落 `/platform` → 23:39:38 preflight rc=0 → `LOGIN_RECOVERED`，LOCK expired 23:39:41）。**不是 12-21 23:39**（值班口径把日期记成 12-21；日志是 12-20）。
- 之后一直正常到 **12-21 21:40**（launchd `preflight-2140` rc=0；20:24 keepalive sph OK）。→ 12-21 23:4x 掉（`platform-keepalive.log` 00:24:40 `sph AUTH_FAIL 300342`；heartbeat 23:49「QR 旧」；preflight 00:27 LOGIN_REQUIRED）。
- 间隔 12-20 23:39 → 12-21 23:4x ≈ **24h0x** → 与 TTL≈24h 一致；**不是扫码未确认/扫后短命**（该次扫码后整整活了 24h）。同前：12-19 10:55 恢复 → 12-20 15:46 掉 ≈ 28h?（另日记录；差异或在 TTL 浮动/风控）。本次证据链指向「登录态约 24h 到期」。
- 当前：值班看守 pid 77803（deadline 12-22 09:00）；00:27:17 出码（`content/sph-qr.png` 72036B sha 2aa972ee…）已飞书投鸣总；09:00 前未扫 → 08:15 预核/08:30 语音按 CFO 降级链（dy+xhs+partial+报备）。

## 修复（已落，2026-12-22 00:30）
- `scripts/heartbeat.py` `check_sph_qr_old`：告警标题**带动作**并标看守状态；
  - 07:00–10:00：`07:00 出码窗未出新码（QR 仍是旧码）→ 需出码`
  - 其他时段：`sph 登录失效：QR 仍是旧码（无新码）→ 需出码`（23:49 夜间仍写「07:00 出码窗」的误读已修）
  - 正文加 `看守=在跑/无（看守未起）→ 请看守/人立刻出新码并飞书投鸣总（旧码已过期，扫了也不落）`
  - 冒烟：`check_sph_qr_old(quiet=True)` 运行 OK（去重抑制，未重复发）；`py_compile` OK。

## 复盘建议（未擅改，等 CFO/值班批）
1. **看守自动出码 + 飞书投递**：`sph_login_recover` 每轮（~90s）：preflight 仍失效 且（QR mtime >5min 或上次投递 >10min）→ 调 `REOPEN/iframe 直取`（`scripts/sph_qr_extract.py`）→ `scripts/feishu_qr_send.py` 投鸣总；**节流**（≥10–15min 一次、deadline 后停、每次留 audit）；**不自动扫码/不点确认**；预计 1–2h 可落。
2. **失效 alert 统一带「动作+码龄+看守状态」**（本次已先改 23:49 那条；keepalive/preflight 标题也可带「→ 出码」）。
3. **TTL 主动检**：已有 08:00/12:00/14:00/17:30/21:40 preflight（launchd）+ 21:40/04:00 keepalive；TTL≈24h → 可考虑在「上次恢复时间 + 22h」加一次提醒（避免夜间掉线无人知）。
4. 12-21 23:4x 掉线**无人自动提醒出码**，直到 00:27 值班发现；上述 1/3 可解。

## CFO 2026-12-22 10:15 批的落地（10:30，IT）
1. **看守自动出码（10–15min 节流）**：`scripts/sph_login_recover.py` 新增 `auto_send_code()`；`check_loop` 失效时（url=login 或 preflight≠0）每 **600s**：QR 码龄>120s → `reopen_login()`（ifeame 直取新码）→ `qr_expired` 校验 → `feishu_qr_send.py` 投鸣总（图+文，文本含时间/大小/sha/动作）+ 记 `state/sph-login-autosend.json`；`--no-auto-send` 可关、`--auto-interval` 可调；**不自动扫码/不点确认**。
   - **实测**：10:27:19 新看守（LaunchAgent `ai.videostats.sph-login-watch`，pid 15730，deadline 12:40/publish-start 12:30；替换 nohup 9817，DSH 重启不杀）→ 10:27:41 新码 72546B sha c4e37c31 → **AUTO_SEND rc=0 ok=True**（image msg 0 success / text msg 0 success）。
2. **恢复后 22h TTL 提醒**：`sph_login_recover` 恢复成功即写 `state/sph-login-recovered.json`；`heartbeat.py` 新增 `check_sph_ttl`（每 15min）：age≥22h 且 preflight OK → normal 飞书提醒「约 2h 后到期，请提前出码/扫码」，每轮只提醒一次（`reminded_for`）。
3. **每日 23:00 主动重扫**：新 launchd `ai.videostats.job.preflight-2300`（`preflight-2300`；失败 → urgent「视频号登录失效（23:00 主动检）→ 请出码」）；**29 个 launchd job**（含 08:00/12:00/14:00/17:30/21:40/23:00 preflight）。
- 现状：sph 仍 LOGIN_REQUIRED；10:27 新码已投鸣总；未扫 → 12:30 s3 条1 按降级链 dy+xhs+partial+报备；扫后看守自动补 sph。
