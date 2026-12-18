# 10:45 重启后核对异常 · 11:51 告警轮独立复核（2026-12-18 17:25）

> 本会话：lead（session-a478f95a，11:51 邮件轮，`new=31005`）。
> 权威复盘：`state/audit/2026-12-18-1045-restart-postmortem.md`（已含 §9 事实更正、§10 加固复核）；原始记录：`state/audit/2026-12-18-1045-restart.md`（§8 共 100 轮）。
> 本会话：**独立只读核验 + 1 处告警去重加固**（风暴标题固定）；未重启 DSH、未改发布/队列。

## 1. 对 11:51 这封告警逐项核对

| 告警字段 | 实查（本会话独立取证） | 判定 |
|---|---|---|
| `result=FAIL_NO_4096` | `--max-old-space-size=4096` 一直生效（首发新 pid 81790 与最终 87118 均带；13:03 后无新 start）；失败轮里核对脚本先用 `ps \| head -1` 记下 NEW、再 `ps -p NEW` 时，该进程已被下一轮 `kickstart -k` 杀掉 → 拿到空 → `heap=none/RSS=0` | **误报**（`ps` 竞态，非参数丢失） |
| `new=31005` | 风暴中短命实例之一（11:51:20 记录；前后每 ~10s 换一个 pid）；最终稳定实例是 **87118**（13:03:15 起） | 风暴中实例，非最终实例 |
| `heap=none；RSS=0MB` | 同上，`ps -o -p` 取空 | **误报** |
| `watcher=69065` | 11:51 时点**仍存活**：`1045-restart.md` §8 中 `看守 69065=69065` 连续 **70 轮**（10:50:31–12:14:30）；`/tmp/post-restart-check-1045.log` 10:50:30 `alive(pid=69065)`；`sph-login-recover.log` 12:14:23 #402 仍在看守，**12:15:03 到 deadline 正常退出**（`WATCH_RESULT=still_auth_fail` + `LOCK expired`） | 正常；**不是** 10:50 被杀 |
| 后续 30 轮 `FAIL_WATCHER_DEAD`（12:16:32–13:02:58） | 旧核对脚本硬编码 `pgrep -f sph_login_recover.py`、不看 deadline；`cleanup-1215` 12:16:31 按计划 bootout 看守后必然判 DEAD | **到点误报**（旧口径缺陷） |
| `lock expires=12:15:03`、`armed 12:30=False` | 时间已过 12:30 的必然结果；12:30 档确因 DSH 停机未能按点发 | 预期 + 真实后果 |

**结论**：11:51 这封告警是「重启风暴期间」的伴生误报；真实故障是风暴本身，真实损失是 DSH 10:50:14–13:03:04 不可用、12:30 档迟发（15:48:15 已补发）。旧记录中「首次 kickstart 连带杀看守 69065」已由 postmortem §9 与主审计 §9/§10 更正。

## 2. 根因与恢复（与 postmortem 一致，本会话复核）

- `launchctl submit` 在本机是 **KeepAlive**（`man launchctl`："keep the program alive"）；`ai.dsh.restart-1045` 于 10:50:14–13:03:04 被每 ~10s 重跑，**793/794 次** `kickstart -k`（10s = launchd 节流）；同批 `ai.dsh.postrestart-1045` 重跑 100 轮，`ai.dsh.submittest` 840 次；三 transient job 于 **13:03:12** 被 `launchctl remove`，**13:03:15** launchd 起 **87118** 稳定至今。
- 触发链：执行人 da742135 错过 10:45 窗口 → 10:47 用 `launchctl submit` 提交一次性 restart/postcheck 脚本 → 首次 kickstart 把自身会话打断（turn aborted），无人 `remove` → 保活循环。
- 伴生放大：96 封同题告警 + 飞书兜底 → 告警邮件被当用户来信建重复会话（15:48 实查 166 个含该告警文本）→ 13:18 load 44.9、RSS 冲 3.8GB。已由 `notify_email.py` 加 `Auto-Submitted` + `alert.py` 去重等修复。
- 发布：12:30 slot3 `20261216-c27-dogtable-3shot` 于 **15:48:15** 补发（`publish-channels.log`：channels 15:48:16、douyin 15:48:52、xhs 15:49:18）；17:14 核队列 1/2/3 `published`、4/5 `ready`，18:00 任务 4 项在表。

## 3. 修复与本次独立验证（17:15–17:28）

1. **回归测试全过**（本会话复跑）：`test_dsh_watch_restart_storm.py` 4/4、`test_dsh_watch_dedupe.py` 6/6、`test_alert_parallel.py` A–F 6/6、`test_notify_im_retry.py` 8/8、`test_schedule_delay_dedup.py` 6/6；相关 `.py` `py_compile` 通过。
2. **Caddy token 一致性**（`.env`→`caddy.env` 加固）：`web-3080.log` 当前 token 前 8 位 `ZoLi38fM` == `caddy.env` == `docker inspect dsh-caddy` 的 `DSH_TOKEN`；`docker compose config` 能解析 `DSH_TOKEN`；`~/dsh-gateway/.env` 已不存在。
3. **无残留/无循环**：`launchctl list` 无 `restart-1045`/`postrestart-1045`/`submittest`；`~/.dsh/restart.log` 13:03:15 后无新 start；`/tmp/dsh-restart-1045.sh`（过期 guard）与 `/tmp/dsh-postrestart-1045.sh`（`EVENT_CLOSED` guard）均已防重跑。
4. **新核对器**：`scripts/dsh_postrestart_check.py`（16:39）覆盖 ps 竞态（一次取 pid+cmd+rss）、看守 deadline 感知、10min≥4 次 start 判 `FAIL_RESTART_LOOP`、单次运行最多一条告警；`py_compile` + `--help` 通过。
5. **本会话加固（已入库，HEAD 含「标题保持固定」）**：`scripts/dsh_watch.py` 风暴告警标题固定为 `DSH 重启循环（最近 10 分钟）`，次数移到正文——原标题含 `len(starts)`，会让 `alert.py` 的 `level|title` 去重每轮失效、风暴期间每 5 分钟一封；同步更新 `scripts/tests/test_dsh_watch_restart_storm.py`（断言精确标题 + 正文含次数），回归 PASS。
6. **17:28 实况**：`ai.dsh.web` 单实例 **pid 87118**（13:03:15 起，etime 04:24，`--max-old-space-size=4096`）；RSS 3.47–3.89GB 波动（V8 GC）、CPU ~100%；`dsh-watch` 17:26 记 3469MB；18:00 四项在表。

## 4. 仍开放（非本告警遗留；需值班/IT/CFO/发布侧）

1. **DSH 内存高位**：RSS 3.4–3.9GB / heap 4096，17:10 再出 urgent；18:00 前是否由**单一执行人**受控重启（直接 `launchctl kickstart -k gui/502/ai.dsh.web`，**严禁 `launchctl submit`**；避开 17:50/18:00/18:40）由 IT/CFO 决定；若 OOM，launchd 会自动拉起（带 4096，无循环）。
2. **Gmail 日额度耗尽**（`550 5.4.5`）：今日邮件兜底不可用，只剩飞书+日志；额度恢复后需端到端验证 `Auto-Submitted` 告警邮件不再建会话。
3. **`notify_im` 语义**：邮箱目标失败被记成整条 `IM=fail`（飞书实际可达），待修。
4. **调度延迟 28 项**收口（值班/其他会话）；新 `start-dsh.sh → caddy.env` 路径需下一次真实重启端到端验证（本次已核静态一致）。

done: 独立复核 11:51 告警（FAIL_NO_4096/看守均定性误报）、复核根因与恢复、复跑 5 组回归+token/残留/队列实测；`dsh_watch.py` 风暴标题固定（去重生效）+ 测试同步；新增本审计。
open: DSH RSS 3.4–3.9GB 待单一执行人决策；Gmail 额度；notify_im 语义；调度延迟 28 项；新启动路径待一次真实重启验证。
next: 值班/IT 在 17:30 前决定是否受控重启并核对 18:00 发布；IT 结束前把 `dsh_postrestart_check.py` 提交入库并评估给 `restart-dsh.sh` 接线。
