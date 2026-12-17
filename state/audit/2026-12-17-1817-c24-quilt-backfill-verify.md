# 审计 · c24《我妈寄了一床棉被》18:02 缺视频号邮件轮 — 补发终态独立核验

- 时间：2026-12-17 18:17（Europe/Dublin）
- 会话：lead IM `session-c415bcf9`（「补发失效视频号并确认发布队列」）
- 触发：18:02:22 邮件《【缺视频号】20261216-c24-quilt-3shot 已降级发布》（slot=4 `20261216-c24-quilt-3shot`），正文称「视频号 300342 失效，已降级发抖音+小红书，队列标 published_partial；扫码后请补」。
- 结论：**邮件里的「300342 失效 / 请扫码」不成立，无需扫码**。18:00 首发 preflight 全失败系 ego 瞬时失败被误判 NO_LOGIN（今日第 2 次，同 c23）；sph 登录态正常。18:05:55 已 API 直发补 sph 成功，**三平台齐、12-17 4/4 已发**。本会话未重复发布、未出码、未改队列/脚本。

## 1. 时间线（原始证据）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 17:40 | sph keepalive OK | 值班记录 / D-39 |
| 17:50 | c24 双路预核 = preflight OK ｜ API_OK ｜ precheck 1 可发/0 坏 ｜ gate OK | D-20261217-36 ⑥ |
| 18:00:36 | 告警《视频号登录失效，发布无法进行》slot=4（NO_LOGIN/AUTH_FAIL，请扫码） | `state/alerts.log` |
| 18:01:42 | dy 首发成功 | `state/publish-channels.log` / ledger |
| 18:02:21 | xhs 首发成功；队列标 `published_partial` | 同上 / queue |
| 18:02:22 | 邮件《缺视频号 20261216-c24-quilt-3shot 已降级发布》（本会话触发） | 本邮件 |
| 18:02/18:03/18:04/18:07 | preflight 均 OK；18:07:07 `sph_api_precheck` = API_OK（authKey=yes / uin=1420403308 / finder=无云） | D-39；`state/audit/2026-12-17-c23-c24-ego-false-login.md` |
| 18:04:41 | `publish_all.py --slot 4 --day 2026-12-17 --platforms sph` 启动（另一会话执行，非本会话） | `logs/publish-all-2026-12-17-slot4-sph-backfill.log` |
| 18:05:55 | **RESULT sph OK (API)**；clipKey `15078780541639396545`；ledger channels success | `logs/publish-all-2026-12-17-slot4-sph-backfill.log` / `state/publish-channels.log` |
| 18:05:54 | queue slot4 → `published`；中台 id100 → `[sph,douyin,xhs]` `published`（18:06:57 落库） | `content/queue/2026-12-17.json` / `/api/company` |
| 18:09:03 | 更正告警《c24 视频号已补发成功（18:05:55）——18:00 告警系 ego 误判，无需扫码》 | `state/alerts.log` |
| 18:10 | CFO 裁定 D-20261217-39；事故账 `state/audit/2026-12-17-c23-c24-ego-false-login.md` | `state/decisions.md` |
| 18:11 | 闭环记录（verify 4/0、audit 4=4） | D-39 闭环条 |

## 2. 本会话独立复核（18:12–18:17 实跑）

| 检查 | 结果 |
|---|---|
| `verify_platforms.py --day 2026-12-17 --no-email` | **已发布 4 条，三平台未齐 0 条 / ALL_OK 三平台齐** |
| `audit_backend_count`（`state/audits/2026-12-17-backend-count.json`，18:09:13） | 后台 4 = 中台 4 / matched 4 / duplicates [] / unmatched []，**equal=true** |
| ledger（`state/publish-ledger.json`） | c24：dy success 18:01:42、xhs success 18:02:21、channels success 18:05:55 |
| queue slot4 | `published`，published_at `18:05:54`，note 已写真实原因（ego 误判非 300342）+ 12h 时点 |
| 中台 `/api/company` id100 | `platforms=["sph","douyin","xhs"]`、`status=published`、`published_at=18:05:54`（按 D-39 自 sph 补发起算） |
| 中台 note | 本会话 PATCH 补齐三平台时间线 + 真实原因（`PATCH 200`，platforms 未动）：dy 18:01:42 / xhs 18:02:21 / sph 18:05:55 / 12h=12-18 06:05 |
| 复发/重复发布检查 | `publish-all-2026-12-17-slot4-sph-backfill.log` 仅 1 次 sph API 上传（18:04:50–18:05:55）；无 dy/xhs 重发（ledger 无二次写入）；18:02 后无其它 sph 补发进程 |

## 3. 根因与责任边界

- 根因：发布链把「ego 浏览器瞬时失败（SESSION_FAIL / 无法判断登录态）」当「登录失效 300342」，无 API 复检/重试即降级 + 推扫码告警 → 同 c23，今日第 2 次（**非** 12-16 19:17 起的真 300342；后者 10:55 已恢复）。
- 修复令：CFO D-20261217-39（区分 ego vs 300342、重试、API 复检后才判降级、告警文案区分、API 优先）→ 开发部；事故账 `state/audit/2026-12-17-c23-c24-ego-false-login.md`（另见 `state/incidents/2026-12-17-c23-ego-false-degrade.md` 第 1 次）。
- 本会话范围：只做只读核验 + 中台 note PATCH + 缺档账/留痕/本审计；**未重发、未出码、未改队列/脚本/定时任务**。

## 4. 终态与下一步

- 12-17：slot1 RPPI / slot2 wrapfilm / slot3 c23 / slot4 c24 全 `published` 三平台齐；slot5 lf03 deferred；缺档账待补 **0** 条。
- 12h 判点：c23 = 12-18 00:57（sph 12:57:13 起）；c24 = **12-18 06:05**（sph 18:05:55 起）。
- open：① 12-18 06:05 c24 12h 判点；② 开发部按 D-39 修 ego 误判（第 2 次，含 API 复检后再降级）；③ 18:00 发布窗口与 R&D AI label 抢 ego 的排期让路规则落 SOP。
- next：20:35 12h 判点轮读 12-17 c23（及 12-18 早读 c24）；如收到鸣总问「要扫码吗」——回：无需扫码、已补齐。
