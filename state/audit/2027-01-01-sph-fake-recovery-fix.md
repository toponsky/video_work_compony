# sph 看守「假恢复」根因与修复（2027-01-01 11:15，IT）

## 现象（假 alert + 看守自退，TTL 未变）
- **3 次** `视频号登录已恢复` 实为假：**12-25 23:01:18**、**12-31 23:00:47**、**01-01 10:57:54**（另 12-26 12:07 待复核；`state/alerts.log` L1214/L1809/L1835）。
- 例（01-01 10:57）：`10:57:45 看守起 → 10:57:51 preflight LOGIN_OK（旧登录 12-31 11:38+24h 前仍有效）→ LOGIN_RECOVERED 进入补发 → 10:57:54 无待补发 → LOCK expired`；`recovered_at` 仍 **12-31T11:38:15**（未刷新，未误续 TTL）。
- 根因：`check_loop` 任何一次 `preflight rc==0` 就 `return True` → 看守起时旧登录仍有效 → 误判真恢复 + 假 alert + 看守退出；同日 23:00:44 同款（12-31 11:38 有效）。

## 修复（`scripts/sph_login_recover.py`，commit 见下）
1. `check_loop` 新增 `saw_invalid`：**只有「本轮见过 preflight 失效(rc!=0)后转 OK」或「页面跳离登录页」才算真恢复**；起手 preflight OK（无失效/无跳离）→ 记 `WATCH 待扫`，**不判恢复、不 alert、不退看守**。
2. `main` 确认门：`LOGIN_RECOVERED` 后再次 **实测 preflight OK**（`RECOVER_NOT_CONFIRMED` 则继续看守、不写/不报/不退）；写 `recovered_at` 并核对 **变化**（`RECOVER_CONFIRMED old→new`）；`recovered_at` 未变化记 WARN。满足「recovered_at 变化 + 新 preflight 实测 OK」才补发+alert。
3. 自动出码判据改以 preflight 为准（`last_rc != 0`），避免旧登录仍有效时（url=login）每 10min 误出码。
4. 自测（mock，不改真登录）：旧登录有效(url=login, rc=0) → **不判恢复**（A）；先失效后 OK → True（B）；页面跳离 → True（C）；`py_compile` OK。

## 现状/配合
- 11:14 实核：**无 `sph_login_recover` 进程**（值班说的 83759 已不在；旧 bug 假恢复后自退）→ **11:30 DSH 重启不会杀到看守**；如 11:40 要重起看守，用 LaunchAgent/nohup 均可（launchd 出码/采集 job 不受 DSH 重启影响）。
- sph 11:13 preflight OK；`recovered_at` 仍 12-31T11:38:15（TTL 11:38）→ 值班 11:40 核：OK→三平台保/手补 recovered_at；LOGIN_REQUIRED→再出码+12:30/18:00 降级报备。
- 11:30 DSH 重启（`ai.videostats.dsh-restart-1130`，11:40 备用）；11:33 自动 steer（`schedule-5c3156c0`）发布班/审查部/值班/执行/夜班。
