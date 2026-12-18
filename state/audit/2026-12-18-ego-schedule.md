# ego 错峰与 space 保护（2026-12-18，开发部；D-20261218-01⑤④）
## 事实
- R&D `yt_metrics.py` 手读 space（`youtube-12h`/`yt-*`）与采集/发布 space（`videostats-youtube`/`sph-check`/`sph-apipre`/`sph-login-qr`）撞车：07:11/07:13/07:19 建 space 立即失效、`yt_metrics` 两次 rows=0、07:26 读到一半 space 消失 → 与「全局 `--close --keep sph-login-qr` 清零所有 agent space」一致。
## 错峰口径（建议，转 IT/R&D 确认）
1. **采集/发布窗口优先**：每小时的 采集/发布 时段（整点前后 ±5min：05:00/08:30/12:30/18:00 及每小时 keepalive 等）R&D 不建 space。
2. **R&D 读点**：23:58 / 02:03 / 02:11 / 15:45 / 00:10（错开整点采集）；单次 ~40–90s；读完即 `finish({keep:[]})`。
3. **冲突时 R&D 让路**；采集完成后 2min 再读。
4. **space 前缀保护**：`youtube-`/`yt-` 纳入「在飞前缀保护」（或只清 `sph-*`/`dy-pub-*`/`xhs-*`/`publish*`）；全局 `--close` 不得清 R&D 手读 space。
5. 必要时 R&D 用**独立 snapshot 文件**（不在共享 space 里读写）。
## owner
- 错峰调度：开发部（口径）/ IT（清理逻辑）/ R&D（读点）
- 生效：2026-12-18 起；R&D 下一次读点（15:45）按此执行
