# 2026-12-15 18:03「三平台未齐」告警处置（lead，本会话 session-6ef44665）

> 告警邮件：`Subject: 【视频翻拍公司】三平台未齐 2026-12-15`（约 18:03 入站，本会话 18:03:52 起）
> 邮件列出 4 条：`20261214-c22-scale88`、`20261214-c21-snow`、`20261215-insight-whiteshoes`、`20261215-news-gas`，均「缺 视频号」
> 本会话 = 该邮件唤起的 IM 告警会话，工作目录 `~/.dsh/im`；定位：**只读独立核验 + 留痕 + 回报 + 现截活码交付**；不发布、不写 lock、不改队列/中台/ledger/脚本、不另起看守。

## 1. 结论

1. **告警属实，非误报、非中台回写空窗**：12-15 当天 5/5 条均为 `published_partial`，**只缺视频号**；抖音、小红书全部 `success`。邮件里的 4 条只是发送时点（slot4 降级后、slot5 完成前）的快照。
2. **第 5 条后来才落**：`20261215-dance-rabbit-mei-v14`（slot5）18:05:04 抖音 / 18:05:29 小红书成功，18:05:29 队列回填 `published_partial`；**18:03 的邮件天然抓不到它**。18:40 定时核对（`schedule-d2e42a8b`）应按 5 条报；若 18:40 报 4 条需查 API 时点。
3. **根因 = 同一场视频号登录失效（300342）**（12-14 22:39/22:40 起延续；12-15 18:51 实跑 preflight 仍 `ERROR 自检接口返回 300342`），非脚本漏发、非中台漏写。整天 3 批（08:30/12:30/18:00）均按 `degrade_on_sph_fail` 降级到 dy+xhs。
4. **视频号从未提交**：5 条 ledger 均只有 douyin/xhs `success`、无 `channels`（sph）key；`state/publish-channels.log` 无这 5 条的 channels success；发布告警为 `NO_LOGIN / AUTH_FAIL` + `【缺视频号】…已降级发布`。→ 扫码后补发属**首发**，不是重复条。
5. **补发链路已有 owner，不由本会话执行**：`state/sph-pending-2026-12-15.md`（值班经理 18:42）——**当班值守（值班经理 db051b1d，18:37–23:30）→ 22:30/23:30 建队班 → 12-16 08:00 preflight**。看守 79681 已于 **18:15:06 到点退出**（`WATCH_RESULT=still_auth_fail`，LOCK expired），18:15 后扫码**无自动补发**，必须手动补。
6. **补发就绪**：5 条 `publish_all --slot N --platforms sph --day 2026-12-15 --check-only` 全部 **GATE PASS OK**（18:52 实跑，未开浏览器）；final/qc 齐、fails=[]。
7. **日历影响**：21:30 经营汇报应写「缺视频号 5 条」（不写「三平台齐/是」）；22:30/23:30 建队班把 `state/sph-pending-2026-12-15.md` 5 条清单带入 12-16 队列 note + 交接；12-16 08:00 preflight 接手。12-14 当天 `ALL_OK 三平台齐`（0 条缺口）。

## 2. 逐条事实（18:50–18:52 快照）

| slot | slug | 标题 | 发布日/时间 | 抖音 | 小红书 | 视频号 | 中台 id / status / platforms |
|---|---|---|---|---|---|---|---|
| 1 | `20261215-news-gas` | 你家一年烧多少气？中位数 7,438 度，十年最低 | 12-15 08:31:55 | success 08:31:55 | success 08:37:58 | **缺（无 key）** | 88 / published_partial / `[douyin,xhs]` |
| 2 | `20261215-insight-whiteshoes` | 白鞋洗完别暴晒 | 12-15 08:34:25 | success 08:34:25 | success 08:34:48 | **缺（无 key）** | 89 / published_partial / `[douyin,xhs]` |
| 3 | `20261214-c21-snow` | 一箱雪 | 12-15 12:32:27 | success 12:32:05 | success 12:32:26 | **缺（无 key）** | 90 / published_partial / `[douyin,xhs]` |
| 4 | `20261214-c22-scale88` | 永远是八十八 | 12-15 18:02:41 | success 18:02:18 | success 18:02:40 | **缺（无 key）** | 91 / published_partial / `[douyin,xhs]` |
| 5 | `20261215-dance-rabbit-mei-v14` | 我一转身就够妖娆吧 | 12-15 18:05:29 | success 18:05:04 | success 18:05:29 | **缺（无 key）** | 92 / published_partial / `[douyin,xhs]` |

- 5 条 final 均存在（18.3M / 15.9M / 11.2M / 11.3M / 15.2M）；`qc.json` 均 `fails=[]`、human 签核在（news-gas 签核未绑 sha，属当日早班旧口径，补发闸以 `--check-only` GATE PASS 为准）。
- 失败证据（`state/alerts.log`）：18:00:52 `slot=4 … 发布前 preflight 全部失败（NO_LOGIN / AUTH_FAIL）`；18:02:41 `【缺视频号】20261214-c22-scale88 已降级发布`；18:03:55 `slot=5 … NO_LOGIN / AUTH_FAIL`；18:05:29 `【缺视频号】20261215-dance-rabbit-mei-v14 已降级发布`。
- 见证：`logs/preflight-2026-12-15-1745.log` 仍 `ERROR 300342`；`state/sph-login-recover.log` 18:00:37 / 18:03:50 preflight 均 300342；18:15:06 `WATCH_RESULT=still_auth_fail`。

## 3. 只读核验命令与结果

- `python3 scripts/verify_platforms.py --day 2026-12-15 --no-email` → `PARTIAL 5 条` / `2026-12-15 已发布 5 条，三平台未齐 5 条` / 5 条均 `缺 视频号` / **exit 2**。
- `python3 scripts/verify_platforms.py --day 2026-12-14 --no-email` → `ALL_OK 三平台齐` / exit 0。
- `curl -s http://192.168.178.132:8080/api/company` → 12-15 5 行，id 88–92 均 `published_partial`、`platforms=[douyin,xhs]`。
- `state/publish-ledger.json` → 5 条 × douyin/xhs 各 1 条 success，无 channels key。
- `state/audits/2026-12-15-backend-count.json` → `status=unavailable`（05:28 `NO_SESSION`，计划内登录失效窗口）；**补发后必须重跑 `audit_backend_count.py --day 2026-12-15`**（21:55 例行核对会覆盖）。
- `python3 scripts/preflight_sph.py`（18:51）→ `ERROR 自检接口返回 300342`。
- `publish_all.py --slot 1..5 --platforms sph --day 2026-12-15 --check-only` → 5/5 `GATE PASS OK`。

## 4. 现场 / 活码 / 分工

- **看守**：pid 79681 已退出（18:15:06）；`state/locks/sph-login-owner.lock` 原 owner `session-9e9cdf91`、expires 18:20（已到期）；**无自动补发**。
- **活码**：18:47:11 重载出码 `~/.dsh/im/sph-qr-184711.png`（sha256 `1f39b3fd…`，约 18:52:11 到期），由 18:40 保活告警轮（lead）已飞书直投 + IM 投给鸣总；18:49:14 / 18:51:22 两度现截同码。**过期后由在盯会话（18:40 保活轮 / 18:03 slot=5 告警轮）重载续码；本会话 18:53 复核并现截新码交付（见 §6）。**
- **分工**：18:40 保活告警轮负责扫码保温/出码；18:03 slot=5 告警轮同样在盯；**补发唯一 owner = 当班值守（值班经理 db051b1d）**，扫后按 `state/sph-pending-2026-12-15.md` 补 5 条 sph + 中台回写 + verify + backend count；本会话不重复出码/不发布。
- **扫后必做（owner 链）**：先查 ledger（防重）→ `publish_all --slot N --platforms sph --day 2026-12-15`（只补 sph，不进 dy/xhs 循环 → 不重复发抖音/小红书）→ `verify_platforms --day 2026-12-15` 期望 `ALL_OK` / exit 0 → 中台 `[sph,douyin,xhs]` + `published` → `audit_backend_count --day 2026-12-15` → 四要素（sph URL/时间/sha/证据）留痕。
- **时间线风险**：若 20:00/21:40 双检（`schedule-964b71c9` / `schedule-7ae57a73`）仍 300342 → 当晚不再出码，07:00 preflight 再检；22:30 建队班接 5 条清单；23:30 夜班/12-16 08:00 preflight 接手。21:30 汇报写「缺视频号 5 条」。

## 5. 边界

- 本会话未发布、未写 lock、未改队列/中台/ledger/脚本/定时任务/看守；只跑只读命令（verify/preflight/publish_all --check-only）+ 现截活码（`--snap --deliver` 只在过期时自愈重载）+ 本文件 / `state/alerts.log`（+ `state/login-health.log` 活码条）。

## 6. 本会话活码交付（18:53 补记）

- 18:53 实核：preflight 仍 300342；18:47:11 的 184711 已过期（约 18:52:11）。为给鸣总一张可扫的码，按既有口径 `--snap --deliver` 现截/自愈重载 → 见 `state/alerts.log` 18:53 条与 `state/login-health.log` 对应 QR 条（以该条 sha256 为准）。
- 以最新一条 `sph-qr-*.png` 为准；此前所有码作废。仍 300342 → 扫后由补发 owner 手动补 5 条 sph，不重复发 dy/xhs。
