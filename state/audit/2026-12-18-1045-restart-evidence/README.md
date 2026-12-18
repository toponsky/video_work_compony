# 2026-12-18 10:45 重启事故 · 证据归档

- 归档人：lead（session-86f83ba0，11:18 邮件《10:45 重启后核对异常》轮）
- 归档时间：2026-12-18 15:43 UTC
- 来源：`/tmp`（易失；`/tmp/dsh-restart-1045.sh`、`/tmp/dsh-postrestart-1045.sh` 已 `chmod -x`，且重启脚本已被加防重跑 guard）。
- 本目录仅作证据留存，**不要执行其中脚本**，更不要再用 `launchctl submit` 提交它们。

## 文件清单

| 文件 | sha256 前 16 位 | 说明 |
|---|---|---|
| `dsh-restart-1045.orig.sh` | `ae4d403f003088ee` | 执行人 da742135 写的原始一次性重启脚本（sleep 到目标时刻 → kickstart 一次；自身无循环） |
| `dsh-restart-1045.sh` | `ae4d403f003088ee` | 本会话 15:1x 首次复制到的版本（与 orig 相同，guard 前） |
| `dsh-restart-1045.guarded.sh` | `3fd2cd52a48a2dd3` | 另一会话 15:21 加「过期 >120s 拒绝执行」guard 后的版本 |
| `dsh-restart-1045.log` | `f1010c38315c668f` | 793 次 kickstart 循环日志（首 10:50:14，末 13:03:04） |
| `dsh-postrestart-1045.sh` | `82ac19ff9e3afba8` | 执行人写的一次性核对脚本（OLD=61906 硬编码；watcher 查 sph_login_recover） |
| `dsh-postrestart-1045.log` | `e923e11c1799cff8` | 100 轮核对输出（10:50:14–13:02:58） |
| `post-restart-check-1045.log` | `2cdbd55d0f0e3e27` | 9d95e6d2 的 postrestart-check 输出（10:50:30 `watcher: alive(pid=69065)`） |
| `dsh_manual.log` | `1b4d2554df1bf1ca` | 13:00–13:03 手动恢复过程日志（含 cwd 错误与 86189 手动启动） |
| `dsh-submittest.out` | 见文件 | 恢复期间对 `launchctl submit` 行为的 840 轮测试输出（另一会话产物） |

## 关键计数（归档时实查）

- `dsh-restart-1045.log`：`restart script start` **794** 行、`kickstart gui` **793** 行、`Could not find service` **25** 行；约 10s 一轮（= `ThrottleInterval` 默认 10s）。
- `web-3080.log`：`dsh web: listening` **787** 行；`DSH_TOKEN` .env 报错仅 **1** 次（13:00:21，pid 84815，手动从 `~/dsh-gateway` 启动）。
- 自动核对：**100** 轮 = OK **4** / `FAIL_NO_4096` **66** / `FAIL_WATCHER_DEAD` **30**；10:50:31–13:02:58。
- `state/alerts.log`：「10:45 重启后核对异常」告警 **96** 条（另有 1 条 15:00 收口行）。
- `~/.dsh/restart.log`：风暴窗 10:50:14–12:59:15；13:00:21 `exit rc=1 pid=84815`；13:03:15 `start` 后无新行。

## 看护 69065 生命期（更正点）

`state/sph-login-recover.log` 显示 10:46:13 `#154` 起连续有 `preflight rc=2 / 看守中`，直到 12:14:23 `#402`；随后：

```
2026-12-18T12:15:03 WATCH_RESULT=still_auth_fail（到点仍未扫码，未补发；登录页保持打开）
2026-12-18T12:15:03 LOCK expired（看守结束）
```

旁证：`post-restart-check-1045.log` 10:50:30 `watcher: alive(pid=69065)`；`2026-12-18-1045-restart.md` 10:50–12:14:30 各轮均 `看守 69065=69065`，12:16:32 才首次 `DEAD`。

**结论**：69065 是 12:15 deadline 正常收工 + 12:16 cleanup，**不是** 10:50 首次 kickstart 被杀；12:16 之后的 `FAIL_WATCHER_DEAD` 是核对 job 循环到看守下班后仍继续查的误报。12:30 档未发是扫码未在 12:15 前完成（登录态未恢复）的另一条线，与看守是否被杀无关。

## 根因一句话

一次性重启/核对脚本被 `launchctl submit` 提交，而 `launchctl submit` 的语义是**保活**（`man launchctl`："also tells launchd to keep the program alive in the event of failure"）→ 重启脚本每 ~10s 重跑一次 `launchctl kickstart -k gui/502/ai.dsh.web`，DSH 在 10:50:14–13:03:04 被连续杀 **793** 次；`FAIL_NO_4096` 是对刚被下一轮踢掉的短命 node 做 `ps` 的竞态误判（`--max-old-space-size=4096` 一直在）；`FAIL_WATCHER_DEAD` 是 12:15 后看守正常到点。

## 关联文件

- `state/audit/2026-12-18-1045-restart-postmortem.md` — 主复盘（时间线、影响、修复建议）
- `state/audit/2026-12-18-1045-restart.md` — 100 轮原始自动核对 + §9 收口
- `state/audit/2026-12-18-1045-restart-verify.md` — 独立核验（如已生成）
- `state/audit/2026-12-18-restart-inflight-checklist.md` — 已追加「launchctl submit 会复跑」安全须知
- `state/audit/2026-12-18-1355-runaway-grep-kill.md`、`2026-12-18-email-alert-session-storm.md` — 次生事件（告警风暴/失控 grep）
