# 告警去重 / 兜底邮件分类修复（2026-12-18 17:00，lead session-0b8f3cc7）

> 触发：本会话收到 13:04 的告警兜底邮件《【视频翻拍公司】!! 飞书通道失效》，标题《10:45 重启后核对异常》（正文 `IM 投递 3 个目标；DSH age=17s…Connection refused`）。
> 关联：`2026-12-18-1045-restart-postmortem.md`（重启风暴根因）、`2026-12-18-email-alert-session-storm.md`（邮件→会话风暴）、`2026-12-18-1630-feishu-fallback-duplicate-closure.md`（本邮件的只读收口）。

## 1. 结论

1. **「飞书通道失效」是误报**。本邮件产生于 10:50:14–13:03:04 的 DSH 重启风暴：`notify_im` 投递走本机 `http://192.168.178.43:3080`（DSH 自己），DSH 被 `launchctl submit` 保活的 `kickstart -k` 每 ~10s 踢掉一次，3 个目标（含 1 飞书）都是 `Connection refused`，启动窗口 120s 重试耗尽 → `alert.py` 发兜底邮件。飞书侧正常：13:01/13:02 `IM=ok`、14:31 直投 `200 {"sent":true}`（其他会话实测）；16:13 一次 502 是 DSH 高负载下 15s axios 超时，16:17 复投 200。
2. **真正放大器**：同题告警无限重复 + 每封告警邮件被 dsh-im 邮箱通道当作用户来信新建一个 DSH 会话。10:51–13:03 共 96 条《10:45 重启后核对异常》urgent；告警邮件建会话：72 个《10:45…》+ 75 个《!! 飞书通道失效》。详见两个复盘。
3. **本会话落地的加固（`scripts/alert.py`）**：
   - 同类告警去重：同级别 + 同标题，**urgent 10 分钟 / normal 30 分钟**只发一次（`--no-dedupe` 关闭，`--dedupe-min N` 覆盖）；状态文件 `state/alert-dedupe.json`（flock 原子读写，7 天自动过期）。
   - 兜底邮件分类：IM 失败原因是 **DSH 不可达**（`Connection refused` / `DSH age=无进程` / `[Errno 61]`）或 IM+MAIL 都失败时，不再补发「!! 飞书通道失效」（主告警邮件已独立送达/已不可达）；只有 DSH 正常、IM 因飞书侧原因失败时才补发，且**兜底邮件本身 10 分钟最多一封**。
   - 保持 09:24 修复：IM 与主邮件并发，不互相拖慢。
4. **与其他会话修复互补**：`notify_email.py` 加 `Auto-Submitted: auto-generated`（根断邮件→会话回路，15:15）；`dsh_watch.py` 加重启风暴检测（≥4 次/10 分钟）；`~/dsh-gateway/.env`→`caddy.env`；`/tmp/dsh-restart-1045.sh` 过期 guard；`scripts/dsh_postrestart_check.py`。本会话未动这些文件、未重启 DSH、未改配置/队列/发布。

## 2. 改动与验证

| 文件 | 改动 | 备份 |
|---|---|---|
| `scripts/alert.py` | 新增 `STATE/DEDUPE_URGENT_SEC/DEDUPE_NORMAL_SEC/FALLBACK_COOLDOWN_SEC`、`_dedupe_check()`、`_unrecord()`、`dsh_unreachable()`；`main()` 加入去重、兜底分类与冷却；新增 `--no-dedupe`、`--dedupe-min` | `scripts/alert.py.bak-20261218-alertstorm`（= 改前版本） |
| `scripts/tests/test_alert_parallel.py` | 保留 A–C，新增 D（DSH 不可达不补发）、E（同题去重）、F（兜底冷却）；测试隔离 `a.STATE` 到临时目录 | `scripts/tests/test_alert_parallel.py.bak-20261218-alertstorm` |

验证（2026-12-18 17:00，本机）：
- `python3 -m py_compile scripts/alert.py scripts/tests/test_alert_parallel.py` 通过
- `python3 scripts/tests/test_alert_parallel.py`：**A–F 6/6 PASS**（`ALL ALERT TESTS PASSED`）
- `python3 scripts/tests/test_dsh_watch_dedupe.py`：6/6 PASS；`test_dsh_watch_restart_storm.py`：4/4 PASS（回归别人改动，均未破坏）
- `test_notify_im_retry.py`：存在**既有的时序抖动**（PASS 7 要求 `0.5 <= dt`，实测偶发 0.46s）；与本改动无关，未动其代码。

## 3. 实况与遗留（17:00）

- DSH：pid **87118**（13:03:15 起，`--max-old-space-size=4096`，单实例）；RSS **3.6–3.8GB**，逼近 4GB 上限；受控重启由 IT/CFO（28adf745 / 9d95e6d2）定，本会话未重启。
- **Gmail 日发信额度耗尽**（`550 5.4.5`，15:02 起）：邮件兜底今日不可用；15:07/15:37/16:08 内存 urgent 均 `IM=fail MAIL=fail`。飞书侧在高负载下偶发 15s 超时（16:13 一次 502，16:17 复投 200）。
- 邮件→会话风暴已停（14:37 后无新告警会话；`notify_email` Auto-Submitted 生效）；`dsh-email` 仍有 pending 旧告警（16:36 实测 25 封）待清，回放风险未完全消除。
- 12:30 slot3 已 `published`（15:53）；18:00 档（slot4/5）在表。
- 告警可观测性缺口：IM+MAIL 均失败时仅落 `alerts.log` / `dsh-watchd.out`，Owner 侧无触达；建议加第三兜底（本地系统通知 / 独立发信账号 / 额度告警）。

## 4. 建议（交 IT/CFO/值班）

1. 16:00–18:00 间按 `2026-12-18-restart-inflight-checklist.md` 查在飞后由**唯一执行人**单次 `launchctl kickstart -k gui/$(id -u)/ai.dsh.web`（勿 `submit`）；重启后核 4096/单实例/看守/lock/18:00 armed。
2. IT 清理 `dsh-email` pending 旧告警邮件，或评估跳过带系统通知特征的来信。
3. 告警额度：Gmail 日额度耗尽落审计/告警，或改用独立发信账号；normal 告警改合并日报。
4. 保留 `alert.py` 去重窗口参数，按值班体验调整（当前 urgent 10min / normal 30min）。

done: `scripts/alert.py` 加入同类告警去重 + DSH 不可达/双失败不补发兜底 + 兜底冷却；`scripts/tests/test_alert_parallel.py` 扩到 6 用例全过；`state/alert-dedupe.json` 清掉测试残留；本审计。
open: DSH RSS 3.6–3.8GB 待受控重启（IT/CFO）；Gmail 额度耗尽、旧告警 pending 25 封、IM+MAIL 双失败无第三兜底。
next: IT/CFO 定重启窗口并执行；额度恢复后复测告警邮件（带 Auto-Submitted）不建新会话；按需清 pending。
