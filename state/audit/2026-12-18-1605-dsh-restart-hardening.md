# DSH 重启加固落地复核（2026-12-18 16:05）

> 触发：本会话收到 11:14 邮件《【视频翻拍公司】10:45 重启后核对异常》（`POSTRESTART_EXECUTOR：result=FAIL_NO_4096；new=1694；heap=none；RSS=0MB；watcher=69065`）。
> 关联：`2026-12-18-1045-restart-postmortem.md`（根因复盘）、`2026-12-18-1045-restart.md`（100 轮原始核对）、`2026-12-18-restart-inflight-checklist.md`、`2026-12-18-email-alert-session-storm.md`。
> 本会话：lead（邮件轮）。**只读复核 + 记录；未重启、未改 DSH/队列/发布。**

## 1. 结论

1. **邮件告警本身是风暴伴生误报**：`FAIL_NO_4096` = 核对脚本 `ps -o` 竞态（抓到的 pid 已被下一轮 `kickstart -k` 杀掉），不是 heap 参数丢失；`watcher=69065` 在 11:14 时点**仍存活**，`FAIL_WATCHER_DEAD` 首次出现在 12:16:32，与 watched deadline 12:15 + `cleanup-1215` 12:16:31 完全吻合（**不是 10:50 被杀**）。
2. **根因**（28adf745 复盘，已复核）：10:46 用 `launchctl submit` 提交一次性重启脚本 `ai.dsh.restart-1045`，而本机 `launchctl submit` = 保活（`man launchctl`）；脚本目标时刻已过、无循环，被 launchd 每 ~10s 重跑，**793/794 次** `kickstart -k`（10:50:14–13:03:04），DSH 两小时「刚起就被杀」；13:03:12 三个 transient job 被 `launchctl remove`，13:03:15 pid 87118 恢复。
3. **15:17–15:22 加固已落地并复核通过**（`.env` → `caddy.env` + `env_file`；`start-dsh.sh` 不再写 `.env`；`restart-dsh.sh` 统一 kickstart + 90s 节流）：见 §2。这关闭了 postmortem 15:00 时点「`.env`/submit 尚未改脚本」的 open 项。
4. **当前 16:05 实况**：`ai.dsh.web` 单实例 pid 87118（`--max-old-space-size=4096`，etime 3:02，RSS **3.83GB**，已过 3.5GB 提前线；15:37 urgent 已发、之后 30min 去重）；12:30 slot3 已 published；无 `ai.dsh.*-1045` 残留 job。
5. **未验证/遗留**：新 `start-dsh.sh` → `caddy.env` → `docker compose` 路径尚未经过一次真实重启；postrestart 核对脚本竞态仅归档未改；Gmail 日额度耗尽（见 alert-storm 审计）；RSS 3.8GB 的受控重启决策在 28adf745/9d95e6d2/值班/CFO。

## 2. 15:17–15:22 加固清单与复核

| 项 | 现状（16:05 实测） | 复核结果 |
|---|---|---|
| `~/dsh-gateway/.env` | 已不存在（原先 54B `DSH_TOKEN`，13:03 写入） | `stat` ENOENT ✓ 旧「cwd=gateway 手起撞 bootstrap-only 报错」根因消除 |
| `~/dsh-gateway/caddy.env` | 54B，mode 600，mtime 13:03:54（当前 token） | 仅存 token；DSH 不读 ✓ |
| `docker-compose.yml` | caddy 服务由 `environment: DSH_TOKEN=${DSH_TOKEN:-}` 改为 `env_file: ./caddy.env`；备份 `docker-compose.yml.bak-20261218-envfix` | `docker compose config` 输出 `DSH_TOKEN: <redacted>` 1 处 ✓ |
| `scripts/start-dsh.sh` | 15:18：只写 `caddy.env` + `docker compose up -d caddy`；仍保留 `--max-old-space-size=4096`；备份 `start-dsh.sh.bak-20261218-envfix` | `bash -n` 通过 ✓ |
| `scripts/restart-dsh.sh` | 15:22：统一 `launchctl kickstart -k gui/$(id -u)/ai.dsh.web`；90s 节流（`/tmp/dsh-last-restart`）；验新 pid + API 401 + 抓 token；备份 `restart-dsh.sh.bak-20261218-envfix` | 脚本存在、语法通过（`set -uo pipefail`）✓ |
| 运行中 Caddy token | `docker inspect dsh-caddy`：`DSH_TOKEN` 前 8 位 `ZoLi38fM` | 与 `caddy.env` 前 8 位一致 ✓ |
| transient job | `launchctl list` 无 `ai.dsh.restart-1045` / `ai.dsh.postrestart-1045` / `ai.dsh.submittest` | ✓（13:03:12 已 remove） |
| `/tmp/dsh-restart-1045.sh` | 已加过期 guard（>120s REFUSE，`FORCE_RESTART_1045=1` 才覆盖）；原件归档 `state/audit/2026-12-18-1045-restart-evidence/` | 15:21 实测 REFUSE ✓ |
| `ai.dsh.web` | `launchctl print gui/502/ai.dsh.web`：running、pid 87113（node 87118）、runs=1、last exit=(never exited) | 单实例、4096 堆 ✓ |

## 3. watcher 69065 时间线（更正旧说法）

- `state/audit/2026-12-18-1045-restart.md` 100 轮：**70 轮 `看守 69065=69065`**（10:50:31–12:14:30），**30 轮 `DEAD`**（12:16:32–13:02:58）。
- `/tmp/post-restart-check-1045.log`：10:50:30 `watcher: alive(pid=69065)`。
- `/tmp/cleanup-launchd-1216.log`：12:16:31 `bootout+rm ai.videofanpai.sph-login-recover`（CFO 12:15 deadline 计划清理）。
- 结论：69065 在 10:50 风暴中**存活**；`FAIL_WATCHER_DEAD` 是 12:16 计划清理后的过期判据误报（postrestart 脚本把「看守在」写成硬条件、未按 deadline 判 N/A）。12:15 前登录态未恢复属另一场 300333 业务问题（13:41 已由 9d95e6d2 扫码恢复）。

## 4. 未做 / 边界 / 风险

1. **未重启 DSH**；RSS 3.83GB（16:05）接近 4096 堆上限。下次 OOM/受控重启会首次实走新 `start-dsh.sh`；重启后需核：`docker inspect dsh-caddy` token == 新日志 token 前 8 位、新 pid 带 4096、`restart.log` 单 start、无重复进程。
2. `start-dsh.sh` 仍未 `cd "$HOME"`；`.env` 已删，旧风险消除，但建议加一行防御（手动从 gateway 目录跑时）。
3. postrestart 核对脚本的竞态口径（`ps -o` 取空 = 进程已换，不是 FAIL_NO_4096；pid 稳定 ≥60s 再判；看守按 deadline）**未落到通用脚本**，原脚本已归档。
4. `alert.py` 同题去重未改（本会话未动）；Gmail 日额度耗尽，邮件兜底今日不可用。
5. 12:30 slot3 已 `published`（15:50 核）；调度延迟 28 项、18:00 档按其他会话口径跟进。

done: 新增本复核；向 postmortem 追加 §8、向 checklist 追加 16:05 加固补记；实况/证据如上。
open: 新启动路径未端到端演练；RSS 3.8GB 待受控重启；核对脚本竞态与 alert 去重待 IT。
next: 值班/CFO 定 17:30 前低峰重启窗口（避开 17:50/18:00/18:40）；重启后按 §4.1 核 token/4096/单实例。
