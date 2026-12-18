# 「飞书通道失效」误报复盘（2026-12-18 09:23–09:29）

- 告警：`【视频翻拍公司】!! 飞书通道失效`（由 `alert.py` 兜底邮件发出；本会话即由该邮件触发）
- 结论：**飞书通道没有坏**。09:23:55 的告警在 DSH web 刚重启的启动窗口内立即调 `notify_im.py`，dsh-im 投递接口/适配器尚未就绪 → 同一次调用里 3 个目标（1 飞书 + 2 邮箱）全部 HTTP 404；约 1 分钟后恢复。09:28 实测 `{"sent":true}`，09:29 起告警 `IM=ok MAIL=ok`。
- 影响：09:23 的重启告警只靠邮件送达 + 一封「飞书通道失效」兜底邮件；09:24/09:29 的告警邮件各触发了 DSH email 会话（共 4 个会话，其中 1 个空会话），是 RSS 976MB→2.86GB 的诱因之一（另一会话在查）。

## 时间线（Europe/Dublin，= UTC）

| 时间 | 事件 | 证据 |
|---|---|---|
| 09:23:02 | IT 受控重启 DSH web：pid 32781 → 61906；`start-dsh.sh`（launchd）启动 | `~/.dsh/restart.log`、`~/dsh-gateway/web-3080.log` |
| 09:24:00 | 新进程抓到 token 写入 `.env`（**距启动 58 秒**，说明启动耗时约 1 分钟） | `~/dsh-gateway/.env` mtime |
| 09:23:55 | `dsh_watch`（每 5 分钟）检测到 pid 变化 → `alert.py` urgent `DSH web 重启了（pid 32781 → 61906）` | `state/audit/dsh-watch.log` |
| 09:23:55 | `notify_im.py` 对 3 目标均失败：`tgt_c61839c36c32e771`、`tgt_13268e761fe9ddf5`、`tgt_ddbd78837e1e50b2` → `HTTP Error 404: Not Found` | `state/audit/dsh-watchd.out`：`IM=fail MAIL=ok`、`WARN 飞书发送失败…`；本会话收到的邮件正文 |
| 09:24:53–54 | 两封告警邮件被 DSH email 集成接收并各建会话（主告警 + 兜底邮件） | `~/.dsh/sessions/--Users-yimingliu-.dsh-im--/session-ccee107a…`、`session-1ebf4135…` |
| 09:28:26 | 实测 `POST /api/dsh-im/delivery/messages` → `200 {"sent":true}`；`GET` → `405`（路由已挂载） | 本次排查命令 |
| 09:29:01 / 09:29:06 | 后续两条告警发送：`IM=ok MAIL=ok` | `state/audit/dsh-watchd.out` |
| 09:34:11 | `dsh_watch` 下一轮：pid=61906 rss=2468MB，alerts=0（不再重复「刚重启」） | `state/audit/dsh-watch.log` |

## 根因

1. **直接原因**：`notify_im.py` 只尝试一次；DSH web 启动窗口内（进程启动 ~1 分钟内）dsh-im 的 `/api/dsh-im/delivery/messages` 路由/bot 适配器未就绪，返回 404（`dsh_watch` 的重启检测恰好在进程 age 53s 时触发，比 token 落盘早 5 秒）。
2. **为什么误判为「飞书通道失效」**：`alert.py` 把 IM 返回非 0 一律当作「飞书失效」并补发兜底邮件；而 `notify_im.py` 的 3 个目标含 1 个飞书 + 2 个邮箱，**全部 404** 其实指向 dsh-im 侧未就绪，不是飞书平台故障。配置/凭据/目标均未改动，约 1 分钟后同一接口即恢复正常。
3. **放大因素**：`dsh_watch` 的 `elif et < 600` 分支在重启后 10 分钟内每轮都报「刚重启」，09:29:01 又产生一条误报（本会话已顺手修复，见下）；告警邮件进入 DSH email 集成后每个邮件各起一个 agent 会话，叠加内存压力（由 `session-332921e8…` 跟进）。

## 已落地修复

| 文件 | 改动 | 备份 |
|---|---|---|
| `scripts/notify_im.py` | ① 可重试错误（401/404/408/5xx/连接失败；永久错误 422/400/409/415 不重试）在 DSH 启动窗口（进程 age<300s）内重试至 `--wait`（默认 120s，间隔 3s）；老进程/无进程只做 8s 快速重试，不拖慢真故障告警；② 只有**全部**目标 `sent:true` 才返回 0（任一失败 → alert.py 兜底邮件并带失败明细）；③ 失败明细带 HTTP 码与 `unknown-bot` 等错误码 | `notify_im.py.bak-20261218-feishu404` |
| `scripts/alert.py` | ① IM 与邮件**并发**发送：IM 在启动窗口重试时邮件不被拖慢；② `send_im` 子进程超时 120→180s | `alert.py.bak-20261218-feishu404` |
| `scripts/dsh_watch.py` | ① `notify()` 里 `alert.py` 子进程超时 90→210s（否则重试会被掐断）；② **修重复「刚重启」误报**：pid 变化告警后记录 `restart_alerted_pid`，随后 10 分钟内的轮次不再走 `elif et < 600` 重复告警；该分支只用于首次见到年轻进程的补报（与 a6ea 会话约定由本会话改，其确认只读不碰该文件） | `dsh_watch.py.bak-20261218-feishu404` |
| `scripts/tests/test_notify_im_retry.py` | mock dsh-im：启动窗口 404→重试成功、到 wait 截止失败、老进程快速失败、422 不重试、部分失败→False | 新增 |
| `scripts/tests/test_alert_parallel.py` | 验证 IM 失败时主邮件并发先发、兜底邮件、成功路径、info 路径 | 新增 |
| `scripts/tests/test_dsh_watch_dedupe.py` | 验证重启告警状态机：pid 变化报一次、10 分钟内不重复、空状态首次补报一次、再换 pid 再报一次 | 新增 |

## 验证

- `python3 scripts/tests/test_notify_im_retry.py`：5 项全过（`ALL NOTIFY_IM TESTS PASSED`）
- `python3 scripts/tests/test_alert_parallel.py`：3 项全过（主邮件 +0.00s 先发、总耗时 0.70s）
- `python3 scripts/tests/test_dsh_watch_dedupe.py`：6 项全过（`ALL DSH_WATCH DEDUPE TESTS PASSED`）
- `python3 scripts/dsh_watch.py --once --no-email` 实跑：`pid=61906 etime=13:26 rss=2661.0MB alerts=1`（仅「内存偏高 normal」且被 30min 去重压制；无「刚重启」重复）
- 线上接口：09:28:26 `POST` → `{"sent":true}`；`GET /api/dsh-im/delivery/messages` → `405`
- 线上告警：09:29:01 / 09:29:06 `IM=ok MAIL=ok`
- 3 目标实查：飞书目标 09:28 探针 `{"sent":true}`；Gmail `[Gmail]/Sent Mail` 只读实查——09:29:02/09:29:07 发往 `yimingliu0216@gmail.com`、09:29:03/09:29:08 发往 `bailimin21@gmail.com` 均有 dsh-im email 目标的 `DSH 消息`（`tgt_13268e761fe9ddf5` / `tgt_ddbd78837e1e50b2`）；09:23:55 无对应发送（当时全 404）
- `dsh_age_sec()` 实测 723s（>300s，非启动窗口 → 快速重试路径）；`load()` 读到 3 目标 / endpoint `http://192.168.178.43:3080`
- 语法检查：`python3 -m py_compile notify_im.py alert.py dsh_watch.py` 通过

## 未完成 / 后续

- ~~`dsh_watch` 重复报「刚重启」~~：已在 `dsh_watch.py` 修复并加 `test_dsh_watch_dedupe.py`（见上表）；09:29:01 那条是修复前的最后一条误报。
- **内存**：09:29:06 `RSS 2856MB` 本条采样真实，09:34 回落到 2468MB、09:36 又到 2661MB（>2600 线，被 30min 去重压制）；告警邮件每封触发一个 agent 会话（09:24/09:29 共 4 个），是否给告警邮件建会话加白名单/去重由 `session-332921e8…` 评估。
- **根因在第三方插件**：dsh-im 启动时投递路由先于通道适配器就绪（或未就绪就返回 404），本次以客户端重试兜底；若频繁发生可上报插件方。
- **建议的长期项**：`dsh_watch` 可对「计划内受控重启（如 IT 的 04:30 / 09:20 窗口）」区分告警级别，避免每次重启都 urgent 打扰（需 Owner/IT 定规则）。
