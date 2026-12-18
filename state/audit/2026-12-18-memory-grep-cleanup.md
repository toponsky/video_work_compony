# 2026-12-18 内存 / ego 窗口 / 失控 grep 清理

- 触发：鸣总 14:00 指令「控制内存使用，及时关闭 ego lite 不用的窗口」
- 时间：2026-12-18 14:10–14:57｜执行：lead（session-9d95e6d2）

## 现场
- load average 14:16 = 12.34 / 11.41 / 10.84；dsh node RSS 2741→3115MB；ego lite 13 processes ≈315MB。
- 14:16 起发现多条 `grep -rl/-rIl` 失控扫描（各 56–98% CPU，etime 40s–14min）：会话查 DSH 重启/postrestart/list_sessions 根因时，从 `/Users/yimingliu`、`~/.dsh`、`/private/tmp` 等大目录递归扫；**多数带 `--exclude-dir`/`--include` 或 cwd=家目录** → `scripts/grep_watch.py` 判据（仅 cwd=仓库根/content、目标 `.`/content、且无 --exclude/--include/-I）抓不到。
- ego space：14:16 残留 2 个（hermes-dsh-brief 498、sph-login-qr 499）；14:22 复查 0 个（14:15 清扫 / 14:16 cleanup 已收）；14:56 残留 1 个 `sph-stats-company 516`（采集在途，保留）。

## 动作
1. kill 14 条失控 grep（36511/39010/54939/60555/61334/64019/64900/66057/68061/70908/73773/79187/7060/11877）；记 `state/audit/grep-watchdog.log`。
2. 未动 ego lite 本体；不用的 space 已 0（sph-stats-company 采集在途保留）。
3. 结果：load 12.34 → 6.51（14:56）；dsh RSS 3115 → 2756MB。

## 建议（已告 IT/CFO）
- grep-watchdog 扩判据：cwd 或目标含 `/Users/yimingliu/.dsh`、`/Users/yimingliu`（家目录）、`/private/tmp`，etime>120s、pcpu>60% 也杀；仍不碰 rg/dsh/node/ego/ffmpeg。
- 各会话调查类搜索统一 `--include='*.md' --include='*.json'` 或限目录，勿扫家目录/.dsh 全树；查询会话优先 projcache/已知 ID。
- ego 窗口：登录恢复后立即 `ego_spaces.py --close --keep ...` 或 sweep；发布/采集在途前缀自动保留。
