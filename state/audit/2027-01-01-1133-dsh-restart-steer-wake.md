# DSH 11:30 提前单点重启 → 11:33 即时 steer 唤醒（2027-01-01，IT）

授权：CFO/值班 01-01 互答（>3.5GB 报；12-25 先例提前；11:30 避 11:00 出码、12:20 预核、12:30 集15、18:00 集16；schedule `5c3156c0-2121-4312-92b7-813ed5d6a613` 11:33 触发）。
范围：只核状态 + steer 发布班/审查部/值班/执行/夜班 + 回执值班/CFO；**未发布、未重渲、未改队列、未额外重启**。

## 1. 重启与进程（11:33–11:42 实核，UTC）
- `ps`：新 **pid=86157**，`lstart=Fri Jan 1 11:31:05 2027`，`--max-old-space-size=4096`，cmd 正常（`--profile web --host 192.168.178.43 --port 3080 --public-url https://dsh.greenislandhomes.ie/`）；旧 pid 21591 已不在。
- `~/.dsh/restart.log` 尾部：`=== 2027-01-01T11:31:05Z start-dsh.sh (launchd) start ===`；`=== 2027-01-01T11:33:20 dsh_watch: restart detected 21591->86157 ===`。
- 2205 脚本审计（`state/audit/2026-12-18-2205-restart.log`，脚本 LOG 硬编码到 12-18 路径）：
  - 11:30:00 start，`CHECKS_OK (no busy)`，**pre-restart RSS=3068MB**；
  - 11:31:31 `restart-dsh rc=0`（kickstart -k gui/502/ai.dsh.web，旧 pid=21591 → 新 pid=86157）；
  - 11:31:40 POST `pid=86157 has4096=yes rss=1675MB`，`preflight=OK 视频号已登录（明天无云）`，armed 正常（建队列 01-01 22:30、今晚生产单 01-01 20:00、每日发布 01-02 08:30、20:35 01-01 等）；
  - 11:31:47 `RESULT OK`；job 自卸（`launchctl list` 已无 `dsh-restart-1130`；仅 `dsh-restart-0115b` 20:15 槽在册）。
- **11:30 首槽成功，11:40 备用槽未触发**（job 跑完即 bootout，无重复重启）。
- dsh_watch：11:33:20 `ALERT urgent DSH web 重启了（pid 21591 → 86157）`；11:33:25 / 11:38:25 内存 normal 告警被 suppress。

## 2. RSS
| 时刻 | RSS | 说明 |
|---|---|---|
| 10:27（重启前峰值） | 3583 MB | >3.5GB 触发本次提前重启 |
| 11:30（pre-restart） | 3068 MB | 脚本记录 |
| 11:31:40（post） | 1675 MB | 脚本记录 |
| 11:34 | 2664 MB | IT 实核（会话恢复中） |
| 11:38:25 | 3159 MB | dsh_watch 采样（normal 告警 suppress，未到 3200 urgent） |
| 11:41–11:43 | 3040–3062 MB | IT 实核，波动 |
| 11:43:25 | 2565 MB | dsh_watch 采样（回落） |
| 11:43–11:46 | 2442–2966 MB | IT 实核；11:46:38 = 2952MB |
- 未破 3.5GB 报告线；已过 2.6G normal 线，距 3.2G urgent 一步（watch 会告警）。按 CFO/值班口径：**>3.5GB 即报**；IT 本时段不再主动重启。
- 11:33 `list_sessions` 仍被 L1 RSS_GUARD（>2.4G）禁调 → 用已知 session ID + `session_projcache/sessions/*.json` 核状态（不影响 steer）。

## 3. 五会话 steer（11:35 发送，delivery=steer，5/5 delivered）
| 会话 | sessionId | messageId | 回执/状态 | 回执摘要 |
|---|---|---|---|---|
| 发布班 | 8ae86b4b-38d1-4fc2-a09e-beee4d963109 | 6ed540f2-3983-43c6-8f0d-b876014b5ebe | delivered → **turn 192 completed**（已回） | 11:35 实核 preflight OK/API_OK、看守 85634 在跑；12:20 实时判 → 12:30 集15 三平台 or 降级 dy+xhs+partial；12:30 发后报一行；18:00 集16 同判（17:50 预核 + 18:10 后核）；01-01 集14 published 三平台（verify ALL_OK） |
| 审查部 | 9a82955c-c225-4f93-a412-37e699116332 | d2ae134c-57f4-49f4-ba38-de91596c664f | delivered → **turn 34 在跑**（11:46 复核 mtime 11:44:35、seq 22044；回执 pending，长 turn/等 wait_agent） | 待回；指令：12:30 集15 后核/签、12h 补核、wait_agent≤10min |
| 值班 | 3f5b4323-83b9-4e2f-a600-7b10625dc6dd | 7b2a5bd0-8d82-4cb0-b26f-ee9f79e681c5 | delivered → **turn 251 在跑**（11:46:10 复核 seq 36673；回执 pending） | 待回；指令：盯 12:20/12:30 链路；sph 11:00 出码后 TTL 续 |
| 执行 | dc0f1373-4aa6-4f1e-b271-23b7f5c5e72b | d7cd61d7-a661-4921-869e-017f0527c459 | delivered → **turn 447 completed**（已回） | 01-01 08:30 集14 仍 ALL_OK；**重启把其 19:50 起渲定时清掉 → 已重设**（19:50 跑 `/tmp/e0102_chain.sh` 渲集17→集18；保底：20:00 未见起渲可 `nohup bash /tmp/e0102_chain.sh`）；另设 12:40 只读核集15、18:00 核集16；不重渲/不改队列 |
| 夜班 | 17db9628-48ee-4ba2-8c2a-1271a815b34d | 95a329c2-bf43-4831-bc9c-37b4d60bcb14 | delivered → **turn 10 在跑**（11:46:33 复核 seq 4231；回执 pending） | 待回；指令：继续当前链路；不重渲/不改队列 |
- 12-30 先例：执行/审查部/夜班三家 steer；本次新增 发布班、值班（按 11:33 提醒）。
- 已知副作用：DSH 重启会清掉会话内的延时/定时（执行 19:50 起渲定时被清，已重设；后续重启需提醒执行/值班复核 19:50/20:00 起渲是否在）。

## 4. sph 状态
- 11:33（重启后核对）：`python3 scripts/preflight_sph.py` → `OK 视频号已登录（明天无云）`（旧登录 TTL 到 **11:38**）。
- **11:39–11:42 连测 3 次：`LOGIN_REQUIRED 视频号登录态失效，需要扫码`** → 旧登录 11:38 到期、11:00 出码未扫/未落住（看守 11:31:19/11:34:29 `WATCH 待扫`；QR 10:57 仍在）。
- 看守 `sph_login_recover.py` pid **85634** 在跑（deadline 2027-01-02T09:00 / publish-start 2027-01-02T08:00）；`state/locks/sph-login-owner.lock` 已 closed（expires 2027-01-01T10:57:54）。
- 影响与预案（发布班 11:35 口径）：**12:20 预核按实时判**——preflight OK → 12:30 集15 三平台；仍 LOGIN_REQUIRED/300342 → 集15 **降级 dy+xhs（必发）+ partial + note + 报备**；18:00 集16 同判。11:41–11:42 巡检已报值班/CFO。

## 5. 回执（值班 + CFO）
- 值班 `3f5b4323` 报告（messageId `7054331e-1447-4f43-997c-0d4fb1ccf8f3`，11:42）：**queued**（值班 turn 251 忙，11:46 仍未回；wake 已 delivered 并进入 turn 251）。
- CFO `096f6879` 报告（messageId `739f29e7-59a4-4134-add3-ea1dd7ac7352`，11:42）：**delivered → turn 305 completed**；CFO 回执：已记 handover——11:30 首槽成功（pid 86157/4096、11:40 未触发、RSS≈3047 峰 3159<3.5、5/5 steer delivered）；sph 11:41 起 LOGIN_REQUIRED → **请鸣总扫码**；12:20 预核实时判 → 12:30 集15（未扫成降级 dy+xhs+partial+报备）；18:00 集16 同口径；01-02 08:30 集17 需扫成；21:30 日报｜22:30 建队｜23:00 重扫；**无待办**。

## 6. 检查与下一步
```
done: state/audit/2027-01-01-1133-dsh-restart-steer-wake.md（本文件）；核 pid=86157/RSS/restart.log/preflight；5 会话 steer 全部 delivered（发布班/执行已回，审查部/值班/夜班 turn 在跑至 11:46）；报值班（queued）+CFO（delivered，已回「无待办」）
open: sph 11:38 后 LOGIN_REQUIRED（11:00 码未扫；看守 85634 在；12:20 预核定 集15 三平台/降级；CFO 已请鸣总扫码）；RSS 2.4–3.16G 波动（<3.5G，破 3.5 再报）；审查部/值班/夜班回执 pending（turn 仍在跑，非未唤醒）；值班报告 queued 未读；11:40 备用槽未触发（已自卸，无需停）
next: 12:20 预核看 preflight：OK→12:30 集15 三平台，LOGIN_REQUIRED→降级 dy+xhs+partial+报备；16:00 后复核 RSS 与 19:50 起渲定时（执行已重设，20:00 未见起渲按保底 `nohup bash /tmp/e0102_chain.sh`）；值班回执后按其 12:20/12:30 链路推进；若 RSS 破 3.5G 按 CFO/值班 01-01 口径即报
```
