# 发布班 on-call 交接页（2026-12-19 12:00 · D-12 第二批）

> 交：发布班 `8ae86b4b`（08:30 批 owner）｜2026-12-18 19:12 UTC（19:2x 按 CFO 更正）｜给 IT / 开发部 / 值班 / on-call 发布班
> **CFO 更正裁定：每日发布 3 档（08:30/12:30/18:00）不迁 launchd、保留发布班/值班 LLM 判断**（ego 误判→API 重试、真失效降级、REFUSE_TOO_SOON/僵锁、partial note+报备、verify/audit、升级）；**只迁「视频号补采 2→1（12:00 并入 15:30 封账）」+ 备份/成片页归档/看门狗**。
> 本页：发布 3 档的入口/锁/告警/回滚/坑清单（**on-call 照旧=发布班**）+ 12-19 12:00 前配合补采脚本化的交接点（见 §6）。

## 1. 正常日命令（launchd 应封装为同一条链）
```bash
# 08:30 批（slot1+2 同批）｜12:30 批 --slot 3｜18:00 批 --slots 4,5
python3 scripts/daily_publish.py --slots 1,2      # 内含 QC 闸→压片→API 直发→fanout dy/xhs→中台/ledger/queue
python3 scripts/verify_platforms.py --day <YYYY-MM-DD>          # 正式核（发 GAP 邮件）
python3 scripts/verify_platforms.py --day <YYYY-MM-DD> --no-email   # 中途核
python3 scripts/audit_backend_count.py --day <YYYY-MM-DD>       # 后台条数=中台/配对/重复（扫后/晚间）
python3 scripts/collect_video_stats.sh channels                 # 扫后立即补采；12-17 四条 12h 首采重判用
```
- 预核（发前只读）：`preflight_sph.py`（0=OK / **2=LOGIN_REQUIRED 扫码** / 3=EGO_ERR）+ `sph_api_precheck.py`（0=API_OK / 2=登录类 300333/300342 / 1=ego）+ `daily_publish.py --precheck` + `gate_align.py --queue content/queue/<day>.json`。
- 队列调度真相等：`schedule`/`empty_slots` + item `status`（`ready` 才发；`pending`/未签=不发；`deferred`/`empty_slots` 跳过；`published_partial` 只补 sph）。

## 2. 锁 / 幂等 / 防并发（脚本化必须保留）
- **slot 锁**：`state/locks/publish-<day>-slot<N>.lock`（`flock -n`，`daily_publish --slot N` 自动取；`--slots` 批由子进程各自取）。**任何补发/手动发前必须先抢同一把锁**；抢不到=有人在发，不抢跑。
- **ledger 去重**：`state/publish-ledger.json` key=`slug|day|platform`（platform: channels/douyin/xhs）；`fanout_platforms` 与 `publish_all` 都会 `SKIP_DUP`；只补缺的平台，**不重发已成功平台**。
- **queue 回写**：`publish_sph_api --queue` 回写 published；`degrade` 分支由 `_sync_queue_item` 回写（修复 c667f4f）；中台行由 `ensure_company_partial` 自动建/合（968ff19）；`publish_sph_api` 补 sph 时 union 已有平台（21f9a5a）。
- **`--force`**：只用于「同批多条」或明确授权；会绕过 2h 闸与 ALREADY_PUBLISHED → **脚本化不要默认加**。
- **2h 锚**：`last_publish_utc` 只认计划时点（08:30/12:30/18:00）±10min 的发布；**补发/手动不算锚**（79996b6）；到点+10min 应发未发 → heartbeat `check_publish_due` 告警。
- **ego**：用完即关自己前缀（`ego_spaces.py --close --prefix <prefix>`）；`ego_spaces --close` 自动保护在飞前缀（4803e65）；**登录页 `sph-login-qr` 保留**；`youtube-*`/`yt-*` 受保护。

## 3. 告警与分类（唯一出口 `scripts/alert.py`：urgent→飞书+邮件；写 `state/alerts.log`）
| 现象 | 判据 | 处置 |
|---|---|---|
| 真登录失效 | `preflight` rc=2（LOGIN_REQUIRED）/ `sph_api_precheck` rc=2（300333/300342） | **走降级**：dy+xhs + `published_partial` + note + 报备；拉码窗（12:15 硬线）；扫码 owner 出码；**扫后补 sph** |
| ego 误判 | `preflight` rc=3/异常 + `sph_api_precheck`=API_OK | **不降级**：P0 `_ego_api_retry`（等 25s×2 次 API 直发）；成功 `EGO_FALSE_ALARM_RECOVERED`；仍败才降级 |
| 登录失效告警 | 文案「视频号登录失效，发布无法进行」/「缺视频号」 | 先看 `sph_api_precheck`：API_OK=不要叫扫码/不要叫鸣总；不 OK 才扫码 |
| 告警噪声 | `login-ego-unknown` | ego 不可判、API 不 OK：不叫扫码，文案「先跑 sph_api_precheck」 |
| 降级文案硬写 300342 | 实际可能 300333/AUTH_FAIL | 已知缺陷（已报开发部）；队列 note 人工更正为实际码 |
- `preflight_sph` 三态：rc 0 OK / 2 LOGIN_REQUIRED / 3 EGO_ERR；旧文本判据（`"300342" in out` / `"ERROR" in out`）已废（views_12h/heartbeat 已按 rc，119321a/64c9455）。

## 4. 事故/坑清单（必读，按时间）
- 12-15：降级状态未落盘（AUTO_SHRINK 浅拷贝）+ fanout 关登录页（c667f4f/968ff19/21f9a5a 已修）；ego 误判 ×2（c23/c24）→ 2d9a3d8/64c9455/119321a；`state/incidents/2026-12-17-c23|c24-ego-false-degrade.md`。
- 12-16：12:30 c23 未发（2h 锚误把 10:58 补发当锚，REFUSE_TOO_SOON）→ 79996b6；12:00 缺发告警。
- 12-17：c23 首发 ego 失败→降级（非 300342）；12:30 延迟。
- 12-18：sph **300333 真失效**（QR 未扫）→ 08:30 partial×2；**CC dy 首试被并发 precheck 全量清场关闭**（非 ego；4803e65）；B3 迟 3h18m；`state/incidents/2026-12-18-0830-degrade-300333.md` + `2026-12-18-cc-hotpot-dy-task-space-closed.md`。
- 12-17/18：DSH web OOM 重启（`list_sessions` 全量读会话日志致 RSS 3GB+）→ 禁调 `list_sessions`；调度延迟（22:45 档、08:30 前 09:05 延迟）；use 已知 ID/projcache/alerts.log。
- 软规则：`views_12h` 窗口 11.5–14h；`rc!=0` 一律 SKIP 不写 jsonl；`views<100 → 停` **只判长口播+新形式**（新闻/生活真相不判）；12-17 四条 12h=未核（恢复后首采重判）。

## 5. 异常 on-call SOP（脚本化后由告警拉起发布班）
1) 读 `state/alerts.log` 最新 + `logs/publish-*.log` + `state/publish-channels.log` + `state/publish-ledger.json`。
2) 判 `preflight`/`sph_api_precheck`：真失效 → 降级/等码；ego → P0 重试/复检。
3) **partial 补 sph**：`flock -n state/locks/publish-<day>-slotN.lock` 抢锁 → 查 ledger 无 `channels` → `python3 scripts/publish_all.py --slot N --day <day> --platforms sph`（只补 sph+merge；不重发 dy/xhs）→ `verify_platforms --day <day> --no-email` + `audit_backend_count --day <day> --no-email` → queue published/中台 3 平台 → 立即 `collect_video_stats.sh channels`。
4) 未恢复：12:00–12:15 出码窗；12:15 硬线未恢复 → 12:30 批降级；扫后一并补 1/2/3… 所有缺 sph 的 slot。
5) 不重发已成功平台；不重开登录页/不取码（扫码 owner=协调员/值班）；不动 `sph-login-qr`。

## 6. 12-19 12:00 前交接（CFO 更正后：**只迁补采 2→1 + 备份/归档/看门狗；发布 3 档不迁**）

### 6.1 补采脚本化（IT/开发部主导；发布班配合提供现状/锁/告警/回滚信息）
- 现入口：`bash scripts/collect_video_stats.sh channels`（视频号单独采）｜`python3 scripts/collect_retry.py --days 7`（补采+重试）｜`bash scripts/sync-to-pi.sh`（入库→Pi）；采集结果进中台 `/api/company` 的 `views` 与 `updated_at`（12h 快照/判点/日报数据源）。
- 现时点：12:00 UTC + 15:30 UTC 两次 → **迁后合并为 1 次（12:00 并入 15:30 封账）**；12-17 四条 12h「未核」需恢复后**首采重判**（`collect_retry --days 7` 后 `/api/company` updated 需新于判点前 ~30min，否则记未核不写数）。
- 告警：采集失败/登录失效 → 飞书+邮件（`notify_email.py`/`alert.py`）；登录态先 `sph_api_precheck` 区分真失效 300333/300342 vs ego；真失效拉码窗。
- 回滚：停 launchd 采集 job → 恢复原 DSH 定时（12:00 UTC 视频号补采 + 15:30 UTC 封账）→ 手动 `collect_video_stats.sh channels` 验证 `/api/company` updated 更新；保留采集 log 与 Pi sync 结果。
- 验收（12-19 15:30 后）：`/api/company?day=2026-12-19` 的 `views`/`updated_at` 新于 15:30；12h 快照（down 20:30 / c27 00:30 / c28+lf03 06:00）读数新鲜；日报/复盘无 UNVERIFIED 误报。

### 6.2 发布 3 档（**不迁，保留发布班/值班 LLM 判断**）——on-call 照旧
- [ ] DSH 任务保留：`schedule-ed0254cb`（08:30 `--slots 1,2`）、12:30（`--slot 3`）、18:00（`--slots 4,5`）；08:15 预核（如 12-19 `schedule-1a369b35`）、12:05/12:16 类判定任务由发布班挂。
- [ ] 判断点保留：ego 误判→P0 API 重试不降级；真失效→降级 dy+xhs+partial+note+报备+码窗（12:15 硬线）；REFUSE_TOO_SOON/僵锁→查 2h 锚（79996b6）与 flock；partial→补 sph（flock+ledger，只补 sph+merge）；verify/audit/collect；升级 CFO/值班。
- [ ] 回滚：无迁移；若 launchd 误覆盖发布任务 → 恢复 DSH schedule（`~/.dsh/storages/schedule.json` 备份）并核 `schedule.json` 三档任务在册（heartbeat `check_schedules` 会告警缺失）。
- [ ] 首日（12-19）验收：08:15 预核（`schedule-1a369b35`）→ 08:30 `--slots 1,2`（slot1 NO_ITEM 空槽报备、slot2 down 发）→ 12:30 c27 → 18:00 c28+lf03；verify/audit/collect 全绿、0 异常告警。
