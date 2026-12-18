# 「!! 飞书通道失效」处置（2026-12-18 10:19 告警 → 10:46 尾轮）

> 触发：10:19:25 urgent「DSH web 内存逼近上限」（RSS 3289MB）的 IM 投递，飞书目标 `tgt_c61839c36c32e771` 返回 `HTTP 503 bot-not-connected`；`alert.py` 按兜底逻辑补发「!! 飞书通道失效」邮件 → 本会话 `session-0c5f51a0`（10:20 起）。
> 同窗：`ea746d68`（10:19 urgent 主会话，10:26 起卡在 `list_sessions`）、`da742135`（10:04 normal 会话；10:43 起为 10:45 受控重启唯一执行人）、`bf38f703`（CFO）、`9d95e6d2`（值守/扫码看守）、`2a2b5d5c`（10:39:49 normal 内存告警新会话）。
> 本会话范围：飞书 503 事故的核验、补投、重试逻辑修复与交接。**未重启 DSH**（由 `da742135` 按 CFO 规则执行）。

## 1. 结论

1. **飞书通道没有坏。** 10:19:25 是「飞书长连接重连窗口」：当时 DSH 处于高负载（10:19 RSS 3289MB、CPU 100–450%；10:26 2911MB/112%，10:34 3258MB/327%，10:38 3310MB/118%，10:43 2949MB/103%），Feishu ws 断开并进入 Lark SDK 自动重连（`web-3080.log` 重启后唯一新增的 `[ws] reconnect`，位于 `[启动] ws client ready` 之后；`reconnectNonce` 随机退避最长 ~30s）。`multi-bot-controller.sendProactiveText` 在 `!isConnected(connectionStatus(runtime))` 时返回 503 `bot-not-connected`。
2. **已恢复并补投**：10:33:53 / 10:33:57 / 10:34:02 三次 `connection.status` 均为 `connected`、health=`healthy`（「长连接运行正常」）；**10:38 直投 `tgt_c61839c36c32e771` → `200 {"sent":true}`**（补投 10:19 漏掉的 urgent 告警）；10:39:49 下一轮 watcher 告警 `IM=ok MAIL=ok`。
3. **影响面**：10:19 的 IM 投递共 3 个目标 = 1 飞书 + 2 邮箱。2 个邮箱目标 `sent:true`（主告警邮件已送达），**只有飞书私聊漏了**；因此 `alert.py` 发出「!! 飞书通道失效」兜底邮件并新建了本会话。**没有丢告警**：主告警邮件 10:19 已送达，飞书 10:38 补投。
4. **缺口**：`notify_im.py` 在 DSH 非启动窗口只重试 ~8s（10:19:25 起约 3 次尝试），而飞书 ws 重连（随机退避 ≤~30s + 重连尝试）常超过 8s → 重连期间投递必失，被误报成「飞书通道失效」。09:24 的 404 修复只覆盖 DSH **启动窗口**（etime<300s），覆盖不到**运行期 ws 重连**。
5. **已修**：`notify_im.py` 新增 `BOT_RECONNECT_RETRY_SEC=60`：非启动窗口遇到 `HTTP 503 bot-not-connected` 时，把重试总截止时间延到 now+60s（每条消息只延一次）；其他 401/404/5xx 仍 8s 快速失败。`alert.py` 无需改（`send_im` 超时 180s > 60s；邮件并发先发）。
6. **未改**：飞书凭据/配置/投递目标、dsh-im 插件、`alert.py`、`dsh_watch.py`、DSH 参数均未动；没有对飞书做 reconnect/重绑（连接本来就正常）。

## 2. 时间线（Europe/Dublin = UTC）

| 时间 | 事件 | 证据 |
|---|---|---|
| 10:19:25 | `dsh_watch` urgent「DSH web 内存逼近上限」RSS 3289MB → `alert.py` 并发发 IM(3 目标)+邮件 | `dsh-watch.log`、`dsh-watchd.out` |
| 10:19:25–:33 | 飞书目标 `tgt_c61839c36c32e771` `HTTP 503 bot-not-connected`，老进程 8s 快速重试耗尽；2 个邮箱目标 `sent:true` | 本会话收到的兜底邮件正文（`IM_FAIL 失败目标 1/3`） |
| 10:19:47 | `dsh-watchd.out`：`IM=fail MAIL=ok` / `WARN 飞书发送失败，已补发邮件并记录` | `state/audit/dsh-watchd.out` |
| 10:19:47–10:20 | 主告警邮件建会话 `ea746d68`（10:19）；兜底邮件建本会话 `0c5f51a0`（10:20） | `~/.dsh/sessions/--Users-yimingliu-.dsh-im--/` |
| 10:24:48 | watcher 下一轮：urgent 被 30min 去重压制；RSS 3223MB | `dsh-watch.log` |
| 10:26 | `ea746d68` 起卡在 `list_sessions`；CFO 改派 `da742135` 为 10:45 唯一执行人（10:34 左右） | 同窗会话记录 |
| 10:33:53–10:34:02 | `connection.status` ×3：`connected` / `healthy` | 本会话 RPC 探针（`/api/dsh-im/feishu`） |
| 10:38 | 直投飞书 `tgt_c61839c36c32e771` → `200 {"sent":true}`（补投 10:19 告警） | 本会话投递结果 |
| 10:39:49 | watcher normal「内存偏高」2990MB → `IM=ok MAIL=ok`（飞书正常）；新建 `2a2b5d5c` | `dsh-watchd.out`、sessions |
| 10:45– | `da742135` 按 CFO 规则执行 10:45 受控重启（10:40 复核 2950MB >2.8GB） | 同窗记录；本会话未参与 |

> 补充：10:19 前后 `web-3080.log` 重启后段（pid 61906，line 6099+）仅 1 条 `[ws] reconnect`（line 6137），无 `FATAL/OOM`；重启后无新崩溃。该 `reconnect` 即 10:19 前后飞书长连接断开重连。Lark SDK 在 `reconnect` 后成功时只打 debug 级 `reconnect success`，info 级不回显，故日志只看到 `reconnect` 一行。

## 3. 根因链

DSH 高负载（RSS 3.2–3.5GB / CPU 100–450%，`list_sessions` 等放大）→ 飞书长连接心跳/事件循环受影响断开 → Lark SDK 自动重连（随机 `reconnectNonce` ≤~30s）→ 期间 `sendProactiveText` 返回 503 `bot-not-connected` → `notify_im` 老进程 8s 快速重试在重连完成前耗尽 → `alert.py` 兜底「飞书通道失效」+ 新建会话。

与 09:24 的 404 不同：那次是 DSH 刚重启、投递路由未就绪（启动窗口）；这次是 DSH 运行中飞书 ws 断开重连（运行期）。两次都表现为「飞书投递失败」，但修复点不同、均已覆盖。

## 4. 改动与验证

| 文件 | 改动 | 备份 |
|---|---|---|
| `scripts/notify_im.py` | 新增 `BOT_RECONNECT_RETRY_SEC=60`；`send()` 在非启动窗口、遇到 `HTTP 503 bot-not-connected` 时把总截止时间延到 now+60s（只延一次），其他可重试错误仍 8s；verbose 行标注该上限；docstring 记录本次事故 | `scripts/notify_im.py.bak-20261218-feishu503`（= `git show HEAD:` 版本） |
| `scripts/tests/test_notify_im_retry.py` | 新增 3 个用例：老进程 503 重连窗口内重试成功、一直 503 到延长上限才失败、老进程 404 仍快速失败；mock 支持 503 `bot-not-connected` | `scripts/tests/test_notify_im_retry.py.bak-20261218-feishu503`（= `git show HEAD:` 版本） |

验证（2026-12-18 10:45 左右）：
- `python3 -m py_compile scripts/notify_im.py scripts/tests/test_notify_im_retry.py` 通过
- `python3 scripts/tests/test_notify_im_retry.py`：8/8 PASS（`ALL NOTIFY_IM TESTS PASSED`）；PASS 6 `posts=6`（第 3 轮连上）、PASS 7 延长到 ~0.6s 才失败、PASS 8 老进程 404 仍 ~0.3s 快速失败
- `python3 scripts/tests/test_alert_parallel.py`：3/3 PASS
- `python3 scripts/tests/test_dsh_watch_dedupe.py`：6/6 PASS
- 线上：10:38 直投 `200 {"sent":true}`；10:39:49 `IM=ok MAIL=ok`；10:33–10:34 `connection.status` 连续 connected/healthy

## 5. 交接 / 待办

1. **10:45 受控重启**：执行人 `da742135`（CFO 10:34 改派）。本会话不执行、不重复 `kickstart`。重启后 `dsh_watch` 的「重启了」告警落在启动窗口（etime<300s）→ `notify_im` 走 120s 重试；若飞书此时仍在启动窗口，也在 120s 覆盖内。
2. **告警降噪（建议 CFO/Owner 定）**：10:39:49 的 normal「内存偏高」又建了一个新会话 `2a2b5d5c`；每封告警邮件建完整 agent 会话本身就是负载源。建议：normal 级内存告警不建会话（只 IM/留档），或固定值班会话；urgent 再建。上次 10:20 审计已提，本轮未改。
3. **负载根因**：`@ryuu-64/dsh-session-tools` 的 `list_sessions` 遍历 ~2452 个会话读全日志 → 拖垮 DSH（IT/`ea746d68` 均卡在此）。飞书 ws 重连是高负载的次生现象；根治在会话治理/插件优化，不在飞书。
4. **未做**：未重启、未改 `alert.py`/`dsh_watch.py`/插件/凭据/目标；未做 heap snapshot。10:45 重启后的最终状态以 `da742135`/`9d95e6d2` 的记录为准。

done: 核验飞书通道正常并补投 10:19 告警（10:38 `{"sent":true}`）；`scripts/notify_im.py` 加 `BOT_RECONNECT_RETRY_SEC=60`；测试新增 3 用例并全过；本审计落盘。
open: 10:45 受控重启最终结果（da742135）；normal 告警建会话降噪待 CFO/Owner 定；`list_sessions` 负载根因在 IT/CFO。
next: 重启后核对 `dsh_watch` 重启告警是否 `IM=ok`（验证 warm 重试）；若再次出现 503 且 60s 内未恢复，看 `state/audit/dsh-watchd.out` 的 `IM_FAIL` 与 `[ws] reconnect` 时间。
