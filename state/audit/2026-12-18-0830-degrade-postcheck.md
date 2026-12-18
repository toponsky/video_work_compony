# 12-18 08:30 批 降级后核（sph 300333/LOGIN_REQUIRED 未恢复）

> 记录：协调员 session-bc3e0bf7（07:20 接 owner；08:00 写锁；08:15 判定；08:35 后核）· 2026-12-18 08:36
> 关联：`logs/preflight-2026-12-18-{0800,0815}.log`、`logs/publish-20261218-0830-slots12.log`、`state/audit/2026-12-17-0830-degrade-postcheck.md`（同型）、`state/sph-missing.md`

## 1. 判定（08:15 硬线）
| 时刻 | 结果 | 文件 |
|---|---|---|
| 08:00 | **LOGIN_REQUIRED**（值班 08:04 tee，250B；08:03:29 复核同） | `logs/preflight-2026-12-18-0800.log` |
| 08:15 | **LOGIN_REQUIRED**（08:13:49Z，我 tee）→ 降级 | `logs/preflight-2026-12-18-0815.log` |

- **12-18 真失效**：`preflight` = `LOGIN_REQUIRED 视频号登录态失效，需要扫码`；`sph_api_precheck = API_FAIL 300333`（非 ego 误判；07:10 值班已确认）。
- **出码（owner=协调员 07:20 起；单点出码）**：值班 07:11:56（sha 549589d3）→ 我 07:19:04（c849dcf2）→ 07:31:18（2b9523f0）→ 08:05:02（2ac348c3）→ 08:11:43（33488883，08:11:50 飞书）→ 08:18:17（da25e20f，08:18:24 飞书）；另 9d95e6d2 08:05:59（9cd42140）一张已轮换作废。**鸣总全程未扫、未回「重发」**；`QR 图 567×567 目视清晰`（CDP iframe QR 直取，`scripts/sph_qr_extract.py`）。
- 看守：25853（07:12 起；deadline 09:00 / publish-start 08:30）；lock owner 07:18:50 由值班经理 db051b1d 交协调员 bc3e0bf7（expires 09:00）。
- 锁：`content/queue/2026-12-18.json` `slots_locked_at=2026-12-18T08:13:49+00:00`；slots = 08:30:[SC, CC] / 12:30:[B3] / 18:00:[c25, v15] / empty:[]。
- 就绪：12-18 **5/5 ready**（SC 9a6d58d1 / CC 3b53be62 / B3 703a37cb / c25 8a635a28 / v15 78ec6d1e8b）；precheck 5 可发/0 坏；gate 5 OK/0 FAIL。

## 2. 08:30 批结果（发布班 `daily_publish --slots 1,2`，降级）
| slot | slug | 抖音 | 小红书 | 视频号 | 队列 | 中台 |
|---|---|---|---|---|---|---|
| 1 | `20261217-news-seniorcycle`（9a6d58d1/48.21s） | 08:31:20 ✓ | 08:31:59 ✓ | **缺（300333）** | `published_partial` | `published_partial` [douyin,xhs] |
| 2 | `20261217-insight-cc-hotpot`（3b53be62） | 08:34:17 ✓（首试 ego Task space 失败→重试成功） | 08:33:31 ✓ | **缺（300333）** | `published_partial` | `published_partial` [xhs,douyin] |

- 日志 `logs/publish-20261218-0830-slots12.log`（2483B）：SC `SPH_SKIPPED AUTH_FAIL`→`PARTIAL`；CC xhs 成功后 dy 首试 `DY_RESULT ok:false Task space does not exist`→重试 08:34:17 成功（`COMPANY_ROW_INSERT` 后 GET-merge 补 douyin）。
- ledger 12-18 = 4 行（SC dy/xhs；CC dy/xhs）。
- `verify_platforms --day 2026-12-18 --no-email` = **PARTIAL 2 条（均只缺视频号）**；中台 2 行 `published_partial`。
- `audit_backend_count --day 2026-12-18 --no-email` = **BACKEND_UNAVAILABLE**（NO_SESSION：登录页）→ **12-18 后台条数未核**；恢复/补发后必须重跑。
- 12:30 `[B3 c27-3shot 703a37cb]`、18:00 `[c25 8a635a28 + v15 78ec6d1e8b]`：**若届时未恢复 → 同法降级 partial**；补 sph 唯一 owner=发布班/看守（先查 ledger，只补 sph）；补后 `verify_platforms` + `audit_backend_count` 重跑 + 中台 platforms 补 sph + collect 补采。
- 报备：缺视频号 2 条（SC / CC）；21:30 汇报写「缺视频号」不写「是」。

## 3. 其他队列（07:18/08:36 实核）
- 12-19：4 ready（down 35de9b3e / c27 2镜 7d9fdde4 / c28 e2baf51c / lf03?）+ empty[1]（按值班 07:14 实核：4 ready + empty[1]；s8 见 night-watch）。
- 12-20：3 ready（blanket / c26-3shot f56a76ca / lf04）+ empty[1,4]。
- 12-21/12-22：各 3 ready + empty[1,2]（详见 night-watch 07:14 节）。
- 12-17 收口：4/4 `published`、sph 10:57:28/10:58:36/12:57:13/18:05:55 全补、中台 4/4 platforms=[sph,douyin,xhs]、ledger 12 行 → 三平台齐（12-17 20:56 audit 有结果；12-18 07:10 因登录失效写 unavailable）。
