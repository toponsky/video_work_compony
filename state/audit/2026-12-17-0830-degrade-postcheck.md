# 12-17 08:30 批 降级后核（sph 300342 未恢复）

> 记录：协调员 session-bc3e0bf7（08:15 判定 owner；08:00 写锁；08:36 后核）· 2026-12-17 08:37
> 关联：`logs/preflight-2026-12-17-{0700,0800,0815}.log`、`logs/publish-20261217-0830-slots12.log`、`state/audit/2026-12-15-longform-gate.md`（12-15 同型）、`state/publish-ledger.json`、`state/audits/`

## 1. 判定（08:15 硬线）
| 时刻 | 结果 | 文件 |
|---|---|---|
| 07:00 | 300342（06:55:57Z） | `logs/preflight-2026-12-17-0700.log` |
| 08:00 | 300342（07:57:35Z） | `logs/preflight-2026-12-17-0800.log` |
| 08:15 | **300342（08:13:55Z）→ 降级** | `logs/preflight-2026-12-17-0815.log` |

- 上午出码（owner=协调员）：06:54 / 07:07 / 07:29 / 07:41 / 07:57 / 08:05 / 08:18 七张（另告警轮 07:35 / 07:50 两张），均飞书投鸣总；**鸣总全程未扫、未回「重发」**。04:10 后截图路线（Page.captureScreenshot）PageUnresponsiveError → 改 **CDP 直取 iframe `img.js_qrcode_img` src**（`scripts/sph_qr_extract.py`），QR 图 567×567 目视清晰。
- 看守：旧 45686 于 05:14 退出；**重启 pid 93944**（06:55:45 起，deadline 09:00 / publish-start 08:30）；登录页 `sph-login-qr`（Profile 2）。
- 锁：`content/queue/2026-12-17.json` `slots_locked_at=2026-12-17T07:57:35+00:00`，slots = 08:30:[RPPI, wrapfilm] / 12:30:[c23-3shot] / 18:00:[c24-3shot] / deferred:[lf03] / empty:[5]。
- 就绪：12-17 4 ready + slot5 deferred；`gate_align --queue` **4 OK/0 FAIL**；`precheck` **4 可发/0 坏**（08:14 实跑）。

## 2. 08:30 批结果（发布班 `daily_publish --slots 1,2`，降级）
| slot | slug | 抖音 | 小红书 | 视频号 | 队列 | 中台 |
|---|---|---|---|---|---|---|
| 1 | `20261217-news-rppi`（c48487d1e5a7/50.33s） | 08:31:22 ✓ | 08:31:57 ✓ | **缺（300342）** | `published_partial` | `published_partial` platforms=[douyin,xhs] |
| 2 | `20261213-insight-wrapfilm`（8b0dfca2/15.42s） | 08:33:23 ✓ | 08:33:59 ✓ | **缺（300342）** | `published_partial` | `published_partial` platforms=[douyin,xhs] |

- 日志：`logs/publish-20261217-0830-slots12.log`（2063B）——`SPH_SKIPPED AUTH_FAIL 降级发 dy+xhs`、`COMPANY_ROW_INSERT`、`PARTIAL`。
- ledger 12-17 = 4 行（RPPI dy/xhs；wrapfilm dy/xhs）。
- `verify_platforms --day 2026-12-17`（08:35）= **PARTIAL 2 条（published_partial，缺视频号）**，已发邮件告警（预期）；**工具已能识别 partial**。
- `audit_backend_count --day 2026-12-17 --no-email`（08:35）= **BACKEND_UNAVAILABLE**（NO_SESSION：登录页）→ **12-17 后台条数暂未核**；恢复/补发后必须重跑。
- 12:30 `[c23-3shot]`、18:00 `[c24-3shot]`：**若届时仍未恢复 → 同法降级 partial**；补 sph 唯一 owner=发布班/看守（先查 ledger），补后重跑 `verify_platforms --day 2026-12-17` + `audit_backend_count --day 2026-12-17` + 中台 platforms 补 sph。
- 报备：缺视频号 2 条（RPPI / wrapfilm）；21:30 汇报写「缺视频号」不写「是」。

## 3. 其他队列（08:04/08:34 实核）
- 12-18：**5/5 ready**（SC 9a6d58d1 / CC 3b53be62 / B3 703a37cb / c25 8a635a28 / v15 78ec6d1e8ba2 审查部 05:44:06）；gate 5 OK/0 FAIL；precheck 5 可发/0 坏；empty []。
- 12-19：3 ready（down 35de9b3e / c27 2镜 7d9fdde4 / c28 e2baf51c）+ empty[1,5]；gate 3 OK/0 FAIL。
- 12-20 骨架：s3 c26 f56a76ca ready；empty[1,2,4,5]；22:30 建队补。
