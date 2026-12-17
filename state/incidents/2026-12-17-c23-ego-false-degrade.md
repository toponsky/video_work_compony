# 12-17 c23 事故：ego 瞬时失败被误判 NO_LOGIN → 走了降级（视频号缺），非 300342

> 记录：发布班 8ae86b4b｜2026-12-17 13:00 UTC｜关联：`logs/publish-20261217-1230-slot3-manual.log`、`logs/publish-all-2026-12-17-slot3-sph-backfill.log`、`state/queue/2026-12-17.json` slot3 note

## 一、时间线（UTC）
- **12:30:11** 12:30 定时任务启动 `daily_publish --slot 3`（lock pid 47507），被 **2h 间隔硬闸**拦：`REFUSE_TOO_SOON`（10:58:36 早晨 sph 补发被当"上一次发布"，距 12:30 仅 1.52h）→ exit 5，无发布、无告警（后由 heartbeat 12:50:32 检「12:30 档 slot3 应发未发」）。
- **12:50:42** 开发部修 `79996b6`：`last_publish_utc` 只认计划时点（08:30/12:30/18:00）±10min 的发布；补发/手动不算 2h 锚 → c23 可发。
- **12:52:44** 发布班手动 `daily_publish --queue content/queue/2026-12-17.json --slot 3`：
  - API 直发 `publish_sph_api` 失败：`SESSION_FAIL ... ego's nodejs process exited with code 1`（createTaskSpaceResolution）。
  - 回退浏览器前 `preflight_sph` 失败：`ERROR 无法判断登录态 / file not found / buildEgoError`。
  - 脚本据此打印 `NO_LOGIN 所有 profile 均未登录` → 发告警「视频号登录失效，发布无法进行」→ 走降级分支 `SPH_SKIPPED AUTH_FAIL 降级发 dy+xhs`。
  - **dy 12:53:51 / xhs 12:54:29 成功**；queue slot3 = `published_partial`；中台 id 99 先记 partial。
- **12:54:43** 发布班复测 `preflight_sph` **两次均 OK**（视频号已登录）；CFO 12:55 复测也 OK。
- **12:55:49–12:57:14** `publish_all.py --slot 3 --day 2026-12-17 --platforms sph` → **API 直发成功 12:57:13**（clipKey `15078625166687145130`，channels success 12:57:13）；queue slot3 → `published` @12:57:13；中台 id 99 → `published`、platforms `[sph,douyin,xhs]`；ledger `channels success`。
- **12:58–13:00** `verify_platforms --day 2026-12-17 --no-email` = 已发布 3 / 三平台未齐 0 / **ALL_OK**；`audit_backend_count --day 2026-12-17 --no-email` = **后台 3 = 中台 3 / 配对 3 / 重复 0**。
- 12h 时点：c23 从 sph 时刻 **12:57:13** 起算 → **12-18 00:57**。

## 二、根因（与 300342 分开记）
1. **ego 瞬时失败被误判为登录失效**：`daily_publish` 对 API 失败/回退 preflight 非 0 一律打印 `NO_LOGIN` → 直接进降级分支；本次两处失败均为 ego 错误（`SESSION_FAIL` / `ego's nodejs process exited`；`ERROR 无法判断登录态`/`buildEgoError`），**不是** 300342/LOGIN_REQUIRED。真实登录态 12:42/12:54/12:55 均 OK，且同 slot 的 API 在 12:56 补发即成功。
2. **告警/note 硬写 300342**：降级分支文案固定「缺视频号(300342)」，把 ego 抖动记成登录失效（事故账需分开）。
3. 诱因（未完全证实）：12:50 缺发告警后 12:51–12:55 窗口内多路 ego 探测/发布并发 + 机器 load≈6.15/6 核，ego nodejs 进程退出抖动。

## 三、建议修复（交开发部）
1. `publish_sph_api` 失败原因含 `SESSION_FAIL`/`ego's nodejs`/`无法判断登录态`/`buildEgoError` → **不立即降级**：等待 20–30s 重试 1 次（含 preflight 复检），确认 300342/LOGIN_REQUIRED 才走降级。
2. `preflight_sph.py` 给 ego 错误独立退出码（如 3=EGO_ERR，300342=2=LOGIN_REQUIRED），调用方区分；当前两者都非 0 → 一律 NO_LOGIN。
3. 降级 note/告警按实际原因写：`ego-err: SESSION_FAIL/无法判断登录态` vs `300342`，不要再硬编码 300342。
4. 发布/告警/值班的 ego 探测串行或复用会话，降低并发抖动。

## 四、已核结果
- queue slot3 `published` @12:57:13；中台 id 99 `published`、3 平台；ledger 3 行 success（dy/xhs/channels）；clipKey `15078625166687145130`。
- `verify_platforms --day 2026-12-17` = 已发布 3 / 未齐 0 / ALL_OK；`audit_backend_count` = 3=3、配对 3、重复 0。
- 18:00 c24 计划：17:50 preflight + precheck；18:00 `--slots 4,5`（c24 发三平台、slot5 deferred 跳过）；API 直发优先，若遇同样 ego 抖动先复检/重试再决定，不自行降级；18:12 核 verify + audit。

## 追加：18:00 c24 同型第 2 次（2026-12-17 18:07 CFO 报）
- 18:00:36 发「视频号登录失效（preflight 全部失败 NO_LOGIN/AUTH_FAIL）→ 请扫码」；18:02 降级 dy+xhs（c24 partial，缺 sph）
- 18:07:07 CFO 实跑 `sph_api_precheck.py` = **API_OK**；17:40 keepalive sph OK → **登录没失效，是 ego 瞬时失败被硬写 300342**（12:53 c23 同模式）
- 终态：18:08 我复核 queue slot4=published、verify 4/4 三平台齐、audit 4/4/4/0（sph 补回后 published）
- **修（18:11）**：
  - `preflight_sph.py`：ego 无判定 → **重试 2 次**；仍无 → `EGO_ERR` **exit 3**（不写 300342、不叫扫码）
  - `daily_publish.py`：preflight 失败分类 `_ego_only`；ego 类 → 跑 `sph_api_precheck`；**API_OK → 标 EGO_FALSE_ALARM**；告警报文改为「视频号发布通道异常（ego；API 复检 OK，非登录失效）**不叫扫码**」；降级 note 写「缺视频号(ego 误判待复检；API precheck OK)」；真 AUTH/300342 才叫扫码
  - 事故记：本文件第 2 次
