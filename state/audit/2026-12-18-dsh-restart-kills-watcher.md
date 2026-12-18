# 12-18 DSH 受控重启杀掉后台看守（nohup/PPID=1 也没保住）· 复核记录

- 时间：2026-12-18 09:23–09:53（都柏林）｜记录：lead（session-9d95e6d2）
- 事实：
  1. 09:23:02 DSH 受控重启（旧 dsh pid 32781 → 新 pid 61906，RSS 从 ~2.1GB 起）。
  2. 重启前在跑的看守 `sph_login_recover.py --deadline 2026-12-18T12:15`（pid 52375，**PPID=1**，`nohup ... &` 起）**09:23:02 随重启被杀**：`pgrep -fl sph_login_recover` 09:51 为空；`state/sph-login-recover.log` 停在 `09:23:02 #54 看守中 url=login`；`state/login-health.log` 停 09:22:51。
  3. **结论：DSH 重启会杀无保护后台看守；nohup + 重挂 PPID=1 不够**（重启大概率按进程组/服务域清理子进程）。`ego lite` 是独立进程：`sph-login-qr` space 196 重启后仍在，登录页仍开着（url=login）。
- 修复（已验证）：
  - 改用独立 **LaunchAgent**：`~/Library/LaunchAgents/ai.videofanpai.sph-login-recover.plist`
    - Label `ai.videofanpai.sph-login-recover`；ProgramArguments `/usr/local/bin/python3 scripts/sph_login_recover.py --deadline 2026-12-18T12:15 --publish-start 2026-12-18T08:30`；WorkingDirectory 仓库根；`RunAtLoad=true`、`KeepAlive=false`；stdout/stderr → `/tmp/sph-recover-launchd.log`
    - **坑**：launchd 环境没有交互 shell 的 PATH → 首试 `FileNotFoundError: 'ego-browser'`（在 `~/.local/bin/ego-browser`）。已加 `EnvironmentVariables → PATH=/Users/yimingliu/bin:/usr/local/bin:/opt/homebrew/bin:/Users/yimingliu/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin`。
    - 启动：`launchctl bootout gui/502/ai.videofanpai.sph-login-recover 2>/dev/null; launchctl bootstrap gui/502 <plist>`（**uid=502**，不是 501）；验证 `launchctl print gui/502/ai.videofanpai.sph-login-recover` → `state=running pid=69065`；`recover` 日志 09:51:54 起、09:52:01 #1 preflight rc=2 url=login。
  - 12:15 到点后需 `launchctl bootout gui/502/ai.videofanpai.sph-login-recover` 并清理 plist（固定 deadline；`RunAtLoad` 会在下次登录误跑旧窗）。
- 重启前后状态：`sph-login-qr`(196) 在、登录页 url=login；09:52:01 preflight rc=2（300342/LOGIN_REQUIRED）；API 300333。
- 新活码（09:52:32）：`content/sph-qr.png` 71,113B / sha `8d188eb9…` / QR_SRC `091JUq7u13NfHa1Y`；`~/.dsh/im/sph-qr-095245.png`；09:52 `feishu_qr_send` 成功（图 `om_x100b7d6469ea38b4c154c8cd72` / 文 `om_x100b7d6469f0a0b0dd72ee0294`）。
- 待办 / 建议（IT 侧）：
  1. 以后凡「受控重启 DSH」：先 `pgrep -fl 'sph_login_recover|sph-last|guard'` 记下；重启后立刻 `pgrep` 核对；看守统一走 LaunchAgent（或 setsid 独立会话），不再用 nohup。
  2. 重启前 1 分钟若有人在扫码窗口，先确认 login 页与 space 是否需要保留（`state/locks/sph-login-owner.lock` 的 `expires` 保 `sph-login-qr` 空间不被清扫关掉）。
  3. 其他长跑后台（如 `grep` 看门狗等）同样要 LaunchAgent/setsid 化，避免重启被杀。
- 相关：`state/login-health.log` 09:53 `WATCHER_RESTART+QR`；`state/locks/sph-login-owner.lock` 09:52 追加块。
