# 12:16 告警《10:45 重启后核对异常》独立复核（lead · session-95f9abfd，17:43）

> 邮件：`POSTRESTART_EXECUTOR：result=FAIL_WATCHER_DEAD；new=50911；heap=none；RSS=0MB；watcher=DEAD；详见 state/audit/2026-12-18-1045-restart.md 与 /tmp/dsh-postrestart-1045.log`
> 对应原始记录：`state/audit/2026-12-18-1045-restart.md` §8 **12:16:32** 轮（第 90 轮；`alerts.log` 618 行 12:16:33）；与 28adf745 复盘、86f83ba0/d5be4990 更正结论一致。

## 1. 这封邮件是什么

- 12:16:32 时点：old pid 61906 → **new=50911**，`看守 69065=DEAD`，`lock expires=12:15:03`，`heap=none / RSS=0 / etime=?` → 判 `FAIL_WATCHER_DEAD`。
- **不是新一轮故障**，是 10:50:14–13:03:04「重启风暴」末段的一轮自动核对：
  1. `launchctl submit` 提交的一次性脚本被 launchd 保活（退出后每 ~10s 重跑，实测及 `man launchctl`）：`/tmp/dsh-restart-1045.log` **793 次 kickstart**；`~/.dsh/restart.log` 窗内 **772 次 start**；DSH 一直「刚起就被杀」。
  2. 核对脚本也被同一机制重跑 **100 轮**（OK 4 / FAIL_NO_4096 66 / FAIL_WATCHER_DEAD 30）；`heap=none, RSS=0` 是 `ps` 采样撞上进程被杀/换 pid 的竞态，**不是 4096 参数丢失**（新进程实测均带 `--max-old-space-size=4096`）。
  3. 看守 69065 是独立 LaunchAgent，**10:50–12:14 共 70 轮核对均 `69065=69065`**，`state/sph-login-recover.log` 持续 `看守中` 到 12:14:23，**12:15:03 `WATCH_RESULT=still_auth_fail` + `LOCK expired（看守结束）`** 才按 deadline 正常退出；12:16:30 cleanup 后核对脚本仍硬编码 `pgrep -f sph_login_recover.py`、不看 deadline → **12:16 起 30 轮 `FAIL_WATCHER_DEAD` 为到点误报，不是看守被杀**。
  4. 每次失败都 `alert.py` urgent 且无去重 → 96 封同题告警（10:51:04–13:02:58）→ 邮件→会话通道在 DSH 恢复后补投出上百个 agent 会话，叠加内存/负载。

## 2. 已恢复/已落地（复核）

- DSH：**13:03:15 起 pid 87118**（`--max-old-space-size=4096`，单实例，cwd `~`），`web-3080.log` 13:00 后 **0 条 FATAL/OOM**；`launchctl list` 无 `restart-1045/postrestart-1045/submittest` 等残留 submit job；`/tmp/dsh-restart-1045.sh` 已移除。
- 业务：13:37 视频号扫码恢复；13:38–13:41 补发 slot1/2；slot3 `20261216-c27-dogtable-3shot` 15:48 补发 `published`；17:43 `preflight_sph` = OK。
- 防复发（他会话已落地，本次复核接受）：`alert.py` 同题去重 + DSH 不可达不误报「飞书失效」；`notify_email.py` 加 `Auto-Submitted: auto-generated`（dsh-im `email-runtime` 按 auto-submitted 头忽略自动邮件，已核源码）；`dsh_watch.py` 重启风暴检测；`heartbeat.py` 调度延迟按批次去重；`start_sph_login_watch.sh` 退出自删 job；`restart-dsh.sh` 90s 节流；`.env`→`caddy.env`；新 `scripts/dsh_postrestart_check.py`（await 稳定、deadline 判看守、风暴检测、单条告警）；清单/复盘已更新。

## 3. 本次回归验证（17:2x 实跑）

- `test_alert_parallel.py`、`test_dsh_watch_restart_storm.py`、`test_dsh_watch_dedupe.py`、`test_schedule_delay_dedup.py`、`test_notify_im_retry.py` **5/5 全过**；`py_compile`（alert/dsh_watch/heartbeat/notify_email/dsh_postrestart_check）OK。
- 独立复现 `launchctl submit`：3 次运行/26s（每次新 pid、ppid=1）→ KeepAlive 结论成立；测试 job 已 remove、临时文件已清。

## 4. 17:43 实况与遗留风险

- pid 87118，etime 4:40，**RSS 3.63GB**（17:41 dsh_watch urgent 3498MB；15:00 后长期 3.2–3.9GB 震荡，未 OOM）；`dsh_watch` 正常每 5min 记录。
- **约 88 个 13:00–13:40 由告警邮件补投产生的会话仍在跑**（多为同题重复核对），是当前内存/CPU 主因。
- 建议：18:00 发布过后若仍 >3.5GB，由**单一执行人**直接 `launchctl kickstart -k gui/502/ai.dsh.web` 受控重启（**绝不 `launchctl submit`**；先 `launchctl list | grep` 核无残留；重启后核 4096/单实例/看守/18:20 lock）；对存量重复告警会话做一次清理/归档。本会话未重启、未改脚本、未发布。

done: 本复核文件；`state/alerts.log` 追加 12:16 轮收口行；实跑 5 组回归 + submit 语义复现。
open: DSH RSS 3.2–3.9GB 高位 + ~88 个告警补投会话；是否低峰受控重启待值班/CFO 定（单执行人）。
next: 18:00 发布后由值班评估重启窗口；IT 落实 `list_sessions` 禁调/会话归档；下次重启按新核对脚本执行。
