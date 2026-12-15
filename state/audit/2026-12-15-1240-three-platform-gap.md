# 2026-12-15 12:40「三平台未齐」告警处置（lead，本会话 session-59c12738）

> 告警邮件：`Subject: 【视频翻拍公司】三平台未齐 2026-12-15`（12:40 定时核对发出，约 12:41 入站）
> 条目：`20261214-c21-snow`、`20261215-insight-whiteshoes`、`20261215-news-gas`，均「缺 视频号」
> 触发：`schedule-d2e42a8b`（三平台齐发核对 08:40/12:40/18:40）12:40:06 投递 → `session-c9e25502` 运行 `scripts/verify_platforms.py` → 发邮件 → 本会话。
> 本会话定位：只读核验 + 留痕 + 回报；不发布、不写 lock、不改队列/中台/脚本。

## 1. 结论

1. **告警属实，非误报、非中台回写空窗**：3 条均为 `published_partial`，只缺视频号；抖音、小红书均已成功。
2. **根因 = 同一场视频号登录失效（300342）**：12-14 22:39 起延续至今（12:46 preflight 仍 `ERROR 300342`），非脚本漏发、非中台漏写。
3. **为何现在 3 条**：08:30 批 slot1 `news-gas` / slot2 `whiteshoes` 已降级；12:30 批 slot3 `c21-snow` 在 12:15 最后窗口未恢复后于 12:32:27 降级 → 12:40 定时核对抓到 3 条。
4. **视频号从未提交**：3 条 ledger 只有 douyin/xhs success、无 `channels` key；发布日志 `AUTH_FAIL 300342 → SPH_SKIPPED`；中台 id 88/89/90 为 `published_partial`、`platforms=[douyin,xhs]`。扫码后补发属首发，不是重复条。
5. **处置**：保持既有 owner 与看守；本会话只读核验 + 留痕 + 回报。当前活码由 12:30 预检失败轮 `session-501d34b3` 12:42:06 出/投（124206）；12:46:14 现截仍 LIVE，交付副本 `~/.dsh/im/sph-qr-124616.png`（同 sha）。
6. **12-14 已三平台齐**（`verify_platforms --day 2026-12-14 --no-email` → ALL_OK / exit 0），本告警不含 12-14 已发布条目；`c21-snow` 是 12-15 12:30 发布的 12-14 内容，按发布日计入 12-15。

## 2. 逐条事实（12:46 快照）

| 项 | `20261215-news-gas`（slot1） | `20261215-insight-whiteshoes`（slot2） | `20261214-c21-snow`（slot3） |
|---|---|---|---|
| queue (`content/queue/2026-12-15.json`) | `published_partial`，08:31:55 | `published_partial`，08:34:25 | `published_partial`，12:32:27 |
| 抖音（ledger） | success 08:31:55 | success 08:34:25 | success 12:32:05 |
| 小红书（ledger） | success 08:37:58 | success 08:34:48 | success 12:32:26 |
| 视频号（ledger） | **无 channels key** | **无 channels key** | **无 channels key** |
| 中台 `/api/company` | id 88 partial `[douyin,xhs]` | id 89 partial `[douyin,xhs]` | id 90 partial `[douyin,xhs]` |
| 发布失败记录 | `AUTH_FAIL 300342` → `SPH_SKIPPED` | `AUTH_FAIL 300342` → `SPH_SKIPPED` | 12:30 批前 preflight 300342 → 降级 |

- `python3 scripts/verify_platforms.py --no-email`（12:42 实跑，只读）：`PARTIAL 3 条`、`2026-12-15 已发布 3 条，三平台未齐 3 条`、三条均 `缺 视频号`、**EXIT 2**；与邮件正文逐字一致。
- 12-15 队列 slot4 `20261214-c22-scale88`、slot5 `20261215-dance-rabbit-mei-v14` 均 `ready`（18:00 批，未受影响，需 17:45 前恢复）。
- `state/audits/2026-12-15-backend-count.json` 仍为 `unavailable`（05:28 `NO_SESSION`）；补发后必须重跑后台条数核对。

## 3. 现场（12:46）

- **登录**：`scripts/preflight_sph.py` → `ERROR 自检接口返回 300342`（12:46:22 实跑）。
- **owner**：`state/locks/sph-login-owner.lock` → `session-9e9cdf91`，expires `18:20:00+00:00`（12:34 后结束连续盯码，后续按 12:40 心跳 / 17:45 复检 / 18:00 批触发）。
- **唯一看守**：pid **79681** 存活（`--deadline 2026-12-15T18:15 --publish-start 2026-12-15T08:30`）。
- **活码（12:46 时）**：`~/.dsh/im/sph-qr-124206.png` = `content/sph-qr.png`（12:42:06 出，t=1797338505728，567×567，sha256 `4c52637ec81dbf5720ce99af9d3ecc1df5fb42bd2a5164013859a5cc83041fb4`，12:30 预检失败轮 `session-501d34b3` 出/投）；12:46:14 `--snap --deliver` 复核同码仍 LIVE → `~/.dsh/im/sph-qr-124616.png`（同 sha）。
- **续码（12:49，本会话）**：12:49:17 现截发现 124206 已过期 → 自愈重载登录页(t=1797338957324) → **12:49:38 新活码 `~/.dsh/im/sph-qr-124938.png` = `content/sph-qr.png`（567×567，sha256 `e50243d8d41421c4add09f9068bb171440e8378ae0846fadb62b3c4e0df45722`，read_image 清晰 LIVE，约 12:54–12:55 到期）** → 12:50 飞书直投（图 `om_x100b7d27368750a0df2403780a` / 文 `om_x100b7d2736ad3930df16a19d34`）+ IM 登记 + lock/login-health 记 qr_served。**以 124938 为准；124206 及更早全部作废。单张约 5–6 分钟，过期回「重发」。**
- **12:40 这封不是重复**：08:44（2 条）→ 09:06 手工复跑（2 条）→ **12:40 定时（3 条，新增 c21-snow）**；下一告警点 **18:40**（若 17:45 前未恢复且 18:00 批也降级，将报 5 条）。

## 4. 扫码后自动链路与后核（不改代码）

1. `sph_login_recover.py` 20s 看 URL / 180s preflight 发现恢复 → `republish()` 对队列所有 `published_partial`（当前 3 条）逐条 `publish_all --slot N --platforms sph --day 2026-12-15` → 成功写 queue `published` + 中台 `[sph]` + ledger `|channels=success` → `finalize_pi` 合并 dy/xhs → `[sph,douyin,xhs]` + `published`。
2. 只补视频号，不进 dy/xhs 循环 → 不会重复发抖音/小红书；sph 自带 ledger skip/后台同标题查重/slot 锁。
3. 失败：publish_all 发 urgent；看守记 fail 仍 exit 0 不重试 → 需人工 `python3 scripts/publish_all.py --slot N --platforms sph`（先查 ledger）。
4. **后核必做**（owner/发布班）：`preflight_sph.py` OK → ledger 3 条 `channels` success → queue `published` → `/api/company` id 88/89/90 `[sph,douyin,xhs]` + `status=published` → `verify_platforms.py --day 2026-12-15`（应 ALL_OK / exit 0）→ `audit_backend_count.py --day 2026-12-15`（补发后重跑；news-gas title/short 前 10 字不同，需人工确认后台 2 条各 1 条）→ `collect_retry.py --days 7` 补采。
5. 另：12-14 后台条数补核归协调员（`session-bc3e0bf7`）；12-15 补发后由后核会话重跑。

## 5. 暴露面与时间线

- **17:45 前恢复** → 18:00 批 slot4/5 正常三平台；未恢复 → `daily_publish` 降级 dy+xhs + `published_partial` + 飞书 + 中台 partial 行，18:40 verify 再告警（届时 5 条 partial）。
- **18:15 后**扫码无自动补发（看守到点退出）；若 12:30 前扫码、之后再次失效需新看守。
- 12:40 核对于 12:30 批降级后运行，覆盖 08:30 + 12:30 三批，共 3 partial。

## 6. 分工

- `session-9e9cdf91`（owner）：登录页/扫码恢复、总后核。
- `session-501d34b3`（12:30 预检失败轮）：12:42:06 出码 124206、飞书+IM 投递；扫后复核 slot3 sph。
- `session-6a8a7868`（12:32 失效后补发轮）：补发链路跟进。
- 本会话（`session-59c12738`，12:40 三平台未齐轮）：只读核验、审计留痕、回报；不重复出码/发布/改队列。

## 7. 留痕与边界

- 本会话未发布、未写 owner 字段、未改 queue/中台/ledger/脚本/定时任务；只执行 `verify_platforms --no-email`（只读）、`preflight_sph.py`（只读）、`sph_login_recover.py --snap --deliver`（12:46 现截同码 124206 → 124616；12:49 现截发现过期 → 自愈重载出新码 124938）。
- 写入：本文件；`state/alerts.log` 闭环条；`state/login-health.log` qr_served 条；`state/locks/sph-login-owner.lock` 追加 `qr_served_*` 记录（owner 仍 9e9cdf91，未改 owner/expires）；飞书直投 124938；`dsh_im_return_file` 登记 124938。
- `state/audit/2026-12-15-0907-three-platform-gap.md`（09:06 同类告警）；`state/audit/2026-12-15-0900-sph-watch-expired-handoff.md` §十四（12:30 批降级与续码）。

## 8. 后续状态（13:25–13:28，owner 确认轮）

- **owner（9e9cdf91）13:25 确认**：124938 约 12:54 过期 → `501d34b3`（12:59 保活轮）12:56:52 出 125652（sha256 `01735057…`）→ 13:03:48 出 130348（sha256 `f6946158…`，约 13:08:48 过期）；均已补记 lock + login-health + alerts + night-watch。**当时无有效活码**；preflight 13:22 仍 300342；3 条 partial 未补；看守 79681 存活（deadline 18:15）；lock owner=9e9cdf91、expires 18:20。
- **13:25:13 自动续码（待补记 → 已由站会 lead 投递）**：看守 `--snap` 于 13:24:51 现截发现旧码过期 → 自愈重载(t=1797341091796) → **13:25:13 新活码 132514**（`~/.dsh/im/sph-qr-132514.png` = `content/sph-qr.png`，sha256 `47010b8d1adc9fb8…`，567×567，read_image 清晰，约 13:30–13:31 到期）；`state/login-health.log` 13:27:40 已记 `QR_DELIVERED lead(站会/IM)`（已转鸣总）。**以 132514 为准，130348 及更早作废。**
- **本会话 13:25–13:28 只读复核（未取码/未发布/未改队列/中台/看守）**：preflight 13:26:50 仍 `ERROR 300342`；`verify_platforms --no-email` 仍 `PARTIAL 3` / `3 GAP 缺视频号` / EXIT 2（news-gas、whiteshoes、c21-snow）；queue slot1/2/3 仍 `published_partial`，slot4/5 `ready`；看守 pid 79681 存活；lock owner=9e9cdf91、expires 18:20。
- **按 owner 指示本会话结束，不重复取码**。后续：13:40 保活心跳自动续码；鸣总回「重发」由 owner 20 秒内现截；扫后看守自动补 slot1/2/3 + finalize，后核 4 项（ledger `channels` / Pi `[sph,douyin,xhs]` / `verify_platforms --day 2026-12-15` / 重跑 `audit_backend_count --day 2026-12-15`）+ `collect_retry --days 7`。
- 暴露面不变：**17:45 前未恢复 → 18:00 slot4/5 同降级（届时 5 partial / GAP 5，21:30 汇报「缺视频号」）**；18:15 后扫码无自动补发。
