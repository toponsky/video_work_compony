# DSH 22:05 单点重启 → 22:07 即时 steer 唤醒（2026-12-30，IT）

授权：CFO/值班 2026-12-30 21:47（schedule `f519a864-1d94-457d-88cb-b3b1953d42cf` 22:07 触发）。
范围：只核状态 + steer 执行/审查部/夜班 + 回执值班/CFO；**未发布、未重渲、未改队列、未额外重启**。

## 1. 重启与进程（22:07:18 实核，UTC）
- `ps`：新 **pid=30268**，`lstart=Wed Dec 30 22:06:40 2026`，`--max-old-space-size=4096`，cmd 正常（`--profile web --host 192.168.178.43 --port 3080 --public-url https://dsh.greenislandhomes.ie/`）。
- `~/.dsh/restart.log` 尾部：`=== 2026-12-30T22:06:40Z start-dsh.sh (launchd) start ===` + `=== 2026-12-30T22:06:50 dsh_watch: restart detected 18298->30268 ===`（旧 pid 18298 → 新 30268）。
- 2205 脚本审计（`state/audit/2026-12-18-2205-restart.log`，脚本 LOG 硬编码到 12-18 路径）：
  - 22:05:00 start，`CHECKS_OK (no busy)`，pre-restart RSS=2214MB；
  - 22:07:12 `restart-dsh rc=0`（kickstart -k gui/502/ai.dsh.web，旧 pid=18298 → 新 pid=30268）；
  - 22:07:21 POST pid=30268 has4096=yes rss=1003MB，`preflight=LOGIN_REQUIRED`，armed 正常；
  - 22:07:28 `RESULT OK`。
- preflight 无需 kickstart 补做（重启已成功，不 loop）。

## 2. RSS
| 时刻 | RSS |
|---|---|
| 22:07:21（重启后） | 1003 MB |
| 22:07:18（IT 首核） | 1380208 KB ≈ 1348 MB |
| 22:15 | 2944676 KB ≈ 2876 MB（峰值 2.94G） |
| 22:16:36 | 2674740 KB ≈ 2612 MB |
| 22:17:25 | 2925 MB |
| 22:19:09 | 2976 MB |
| 22:20:11 | 3150 MB（本时段峰值，仍未到 3.2G urgent） |
| 22:20:41 | 2790 MB |
| 22:21:11 | 2740 MB |
- 已过 2.6G normal 预警线（dsh_watch 阈值 2600/3200MB），未到 3.2G urgent；重启后随会话恢复在 2.6–2.9G 波动。22:08 `list_sessions` 曾因 RSS>2.4G 被 L1 RSS_GUARD 临时禁调（不影响会话 steer）。
- 待观察：若 >3.2G 由 dsh_watch 告警，按值班/CFO 决定是否再加一次低峰重启；IT 本时段不再主动重启。

## 3. 三会话 steer（22:09 发送，delivery=steer，均 delivered）
| 会话 | sessionId | messageId | 回执 | 新 turn | 被重启打断的 turn |
|---|---|---|---|---|---|
| 执行 | dc0f1373-4aa6-4f1e-b271-23b7f5c5e72b | 1c6f9a3d-12ab-44bd-8fa1-8739d0902f3a | delivered / admitted | openTurn=436 | 435 interrupted |
| 审查部 | 9a82955c-c225-4f93-a412-37e699116332 | 200de487-a159-4115-9a80-79f7d9df2daa | delivered / admitted | openTurn=32 | 29–31 interrupted |
| 夜班 | 17db9628-48ee-4ba2-8c2a-1271a815b34d | cfa3cf97-ed84-425c-a7db-acbaeaad2463 | delivered / admitted | openTurn=9 | —（前一 turn 8 completed） |

- 22:15–22:17 实核：三会话 projcache mtime 均在更新（执行 22:15:58 / 审查部 22:15:25 / 夜班 22:17:22），turn 在跑 → 唤醒生效。
- 发送内容：
  - 执行：检查集14 送审，未成重发；继续集15/16 装/送（22:15–22:30 送审）；22:45 出码、23:00 重扫归值班；附 sph 登录失效提示。
  - 审查部：继续在线；22:15–22:30 集14/15/16 送审到后逐条核/签（22:50–23:30，01-01 08:15 前可补）；日报已落盘。
  - 夜班：继续集15/16 装/送/夜班链路；不重渲/不改队列。
- 未对上述三家以外的会话发 steer（值班/CFO 仅发回执报告）。

## 4. sph 状态
- `python3 scripts/preflight_sph.py` → `LOGIN_REQUIRED 视频号登录态失效，需要扫码`（exit 2，属真 300342 类，非 EGO_ERR/SESSION_FAIL）。
- **非本次重启新增**：20:16 重启后核对同样为 `LOGIN_REQUIRED`。
- 值守：`sph_login_recover.py` pid 9880 在跑；`state/locks/sph-login-owner.lock` expires `2026-12-31T09:20:00+00:00`；自动出码每 10min。
- 影响：22:45 出码/23:00 重扫及 01-01 08:30 发布前若未扫码 → 01-01 三平台降级 dy/xhs + partial + 报备（已有预案）。

## 5. 回执
- 值班 `3f5b4323`（messageId 53a04fb8-ffd3-4731-9b6b-4a11799051e8）：22:17 发送时值班正忙（openTurn=249；246–248 aborted）→ **queued**，22:21 复核仍 queued，待其当前 turn 结束送达。
- CFO `096f6879`（messageId c58df64d-f3cc-414b-a904-3c534e169cb0）：**delivered**，已进入 turn 272 并 completed（22:19 实核）。

## 6. 检查与下一步
```
done: state/audit/2026-12-30-2207-dsh-restart-steer-wake.md（本文件）；核 pid=30268/RSS/restart.log/preflight；三会话 steer delivered 且 turn 已续（436/32/9）；回执 CFO 已送达并由 turn 272 处理、值班 queued（openTurn 249 忙）
open: RSS 峰值 3.15G（>2.6G 预警，未到 3.2G；22:21 回落 2.74G，须继续观察）；sph LOGIN_REQUIRED 未扫码（看守 9880 在跟）；值班回执仍排队
next: 值班读完回执后按 22:30 建队/22:45 出码推进；22:45 前若 sph 仍未扫码按预案降级报备；23:00 重扫；若 RSS 再破 3.2G 由 dsh_watch 告警，值班/CFO 定是否 23:10–23:20 低峰再重启并由 IT 再 steer
```
