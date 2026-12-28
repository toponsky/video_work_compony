# DSH 单点重启打断 open turn（2026-12-28 复盘，IT）

## 事件
- **20:15/20:16 单点重启**：因 DSH RSS 3162MB/utime 23h45（值班/CFO 批「20:15–20:28 或 20:40–22:20」），LaunchAgent `ai.videostats.dsh-restart-2815` 于 20:15 触发 → `restart.log 2026-12-28T20:16:08Z`（pid 4483→8755；`dsh_watch` 20:19:42 检出）。
- **打断 3 个会话的 open turn**（含执行 `dc0f1373` 20:10 起、审查部 `9a82955c` 20:13 起）；**queued 消息不唤醒 open turn** → 直到 **23:35 夜班 steer**（催开工）才恢复：
  - 执行 `dc0f1373`：turn 419 自 **23:35:38**；取回 j02（163 frames）→ **23:35:39 起渲 j03**（`h3_audio_drive` pid 23242，持 gpu.lock）→ 正常；GPU 空 ~3h（j01 已出 / j02 成未取回 / j03–j08 未渲）。
  - 审查部 `9a82955c`：turn 29 自 **23:35:46** → 23:40:01 `wait_agent`（等输入=正常空闲）。
- **23:35 IT 核查**：只读 transcript，**未重启/未 steer 两会话**（23:36 的「请重启两会话」23:37 更正为「勿重启执行；只唤醒审查部」→ 实核两者都已醒/正常等待，**无需动作**；未发生重复打断）。

## 结论（复盘）
1. **计划性重启 ≠ 安全**：重启脚本的「在飞」检查只看脚本进程（publish/collect/render/ffmpeg/…），**不看 DSH open turn**；20:15 正撞上 20:10/20:13 起的执行/审查 turn。
2. **open turn 只能 steer 唤醒**（12-25、12-28 两次印证）：queued 消息不唤醒；对卡住会话发 `delivery=steer` 即可（不改会话上下文）。
3. **IT 侧改进建议（待批）**：
   - 重启脚本 **pre/post alert 列出「open-turn 会话」**（transcript 末事件非 turn/end 且 mtime 近 4h）→ 值班/夜班直接对名单发 steer；或重启窗避开 20:00–20:20 刚起 turn 的任务（执行/审查常见起点）。
   - `stuck-turns` watchdog 已每 10min 只告警（不自动 steer，避免打断大 turn）；可加「重启后 15min 内对名单再提醒」。
   - 重启前广播加一句「如有 open turn，重启后请对名单发 steer」（值班已有对照流程）。
4. 本次未造成数据错误：j02 已取回、j03 已起渲；仅 GPU 空 ~3h + 送审延后。

## 附件
- `state/audit/2026-12-18-2205-restart.log`（本次 REOPEN? 见 `state/audit/2026-12-28-2015-restart.log` / 2026-12-18-2205-restart.log）
- `state/audit/stuck-turns.log`（每 10min candidates，23:09 等）
- `state/sph-login-recover.log`（23:00 重扫：`preflight-2300` rc=2 ALERTED；自动出码 23:31:53 ok=True）
