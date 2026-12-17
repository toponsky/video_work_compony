# grep 硬扫看门狗（D-20261217-42，owner=IT）

## 交付
- 脚本：`scripts/grep_watch.py`
- 常驻：LaunchAgent `~/Library/LaunchAgents/ai.videostats.grep-watch.plist`（`KeepAlive=true`、`RunAtLoad=true`，`--loop --interval 30 --alive-note --kill`）→ 30s 一轮；日志 `state/audit/grep-watchdog.log`，stderr `state/audit/grep-watchd.err`
- 状态：**已启用 kill 模式**（先 dry-run 10 分钟再切）：20:02:22 `ALIVE mode=kill pid=93021`
- 熔断：1 小时内最多杀 5 个，超了写 `BREAKER` 并转 log-only

## 只杀「硬扫」特征（全部满足）
1. 可执行 `grep` / `egrep`，且带递归（`-r`/`-R`/`-rl`…或 `--recursive`）
2. 目标含 `.` / `./` / `content` / `content/` / 仓库根绝对路径
3. **没有任何** `--include*` / `--exclude*` / `-I` / `--binary-files`
4. `etime > 90s` 且 `pcpu > 60%`
5. `cwd` = 仓库根 或 `content/` 子树（用 lsof 取 cwd）
→ SIGTERM，2s 后仍在则 SIGKILL；日志字段：pid/ppid/etime/pcpu/cwd/父进程/cmd

## 绝不碰（实测 + 单测）
`dsh` / `node` / `ego*` / `ffmpeg` / `rg` / 非递归 grep / 带 `--include`、`-I`、`--exclude` 的 grep / 目标不在仓库根或 content 的 grep / cwd 不在仓库的 grep / 测试桩（路径含 `grep-watch-test`，自测用 `--allow-test` 放开）。
`find` 只记（`FIND_LOG`）不杀（误杀面大，先观察；带 `-maxdepth/-name/-path/-prune` 等有边界的不记）。

## 验证证据
1. **单测**：18 个分类用例（allow include/exclude/-I/rg/非递归/别的 cwd/etime、pcpu 不足/仓库外/find 有边界等）全过（1 个自造重复期望已剔除）；见 `python3 - <<` 测试输出。
2. **dry-run 10 分钟**：19:51:47–20:01:52，`ALIVE mode=dry-run` 两条，`DRY_IGNORE` 仅 1 条（= 我自己的测试桩 pid 91539，etime=01:56 pcpu=100 cwd=仓库根），**无误杀**、`KILLED=0`。→ 20:02 切 kill。
3. **live kill**：测试桩（`/tmp/grep-watch-test/grep -rl x .`，pcpu 98.5%）→ `KILLED pid=93099 ppid=93097 etime=00:11 pcpu=98.5 cwd='…/视频翻拍公司' reason=hard_scan`，进程已消失；测试目录已删。
4. 日志：`state/audit/grep-watchdog.log`

## 回退 / 手工
- 临时转 dry-run：删 plist 里 `<string>--kill</string>` → `launchctl unload && launchctl load -w …`（或直接 `launchctl bootout gui/$(id -u)/ai.videostats.grep-watch` 停掉）
- 手工单轮：`python3 scripts/grep_watch.py --once`（dry）/ `--once --kill`（真杀）
- 误杀申诉：看 `state/audit/grep-watchdog.log` 的 `KILLED` 行（含 ppid/父命令），可按 pid 追发起方（已解决 12-17 审计里「未定位发起方」的问题）

## rg 已装（2026-12-17 20:51）
- 路径：`/usr/local/bin/rg`，版本 **ripgrep 14.1.1**（rev 4649aa9700）；`rg --version` 正常
- 安装方式：`brew install ripgrep` 被另一条 brew（python 编译）占锁，改为官方 release 二进制 `ripgrep-14.1.1-x86_64-apple-darwin` 解压放到 `/usr/local/bin/rg`（brew 版本同源，稍后 brew 空闲可再 `brew install ripgrep` 覆盖）
- AGENTS.md §8 的「优先 rg」现在可用；rg 默认跳过二进制、速度远快于 grep，正是防硬扫所需
- 验证：`rg -l '20261216-c24-quilt-3shot' . --glob '*.md'` 毫秒级返回；rg 不在 grep 看门猫的 kill 名单内
