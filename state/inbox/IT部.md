
## 2026-12-07 09:26
GPU 互斥闸（方案 A）上线：tela 与 ComfyUI 串行，先抢 state/gpu.lock；tela_run.py 与 11 个 ComfyUI 脚本已接入；并发撞显存的问题按此处理。

## 2026-12-10 08:26 · 回复 鸣总 四问（#21–#24）

### #21「default 是 last 24 hours」
- 结论：`/pulse` 默认就按「发布时间 ≤ 24 小时」筛；点「不限」= `hours=0` 显式关闭，「近 3 天」= `hours=72`。
- 证据：`app/src/pages/Pulse.tsx` 里 `sp.get("hours") ?? "24"`；接口 `/api/pulse?hours=24`，响应带 `filter.kept/total`；提交 `2ff3db3`（默认 24h）、`ee4e016` + `b5c464e`（筛选 + 先筛池再取前 5）。部署 health 5/5。
- 下一步：顶部「每日总结分析」和「什么样的视频容易火」仍是全天口径；要不要跟 24h 一致，你一句话我就改。

### #22「谁负责视频发布」
- 结论：**IT 执行发布**；「这条能不能发」由审查角色提议、开发经理审批（G5 签核），方向和开号归 鸣总。
- 证据：`company/01-org.md` 决策权矩阵「成片是否可发 → 提议审查角色 / 审批开发经理 / 执行 IT」；`roles/it.md`；`scripts/daily_publish.py` 里 QC 闸门 + 发布 + 中台登记三件事都在 IT 脚本里。
- 下一步：发布失败/漏发找我；内容不合格找开发部。

### #23「今天的发布情况」
- 结论：今天 12-10 排 **4 条 / 3 次**：09:00 同批 slot1+2（`20261210-insight-chopping` + `20261210-dance-rabbit-mei-v7b`）、12:30 slot3（`20261210-c12-door`）、18:00 slot4（`20261210-mv-mingtian`）；另 12:00 抖音双发 MV《人间疾苦》。
- 证据：`content/queue/2026-12-10.json` 4 条 ready；发布任务 `schedule-b028cc1c` / `48461f8f` / `4b124d61`；抖音 `schedule-fa8cdc7d`。09:00 由调度器自动同批，**不手动发**。
- 下一步：09:00 后回报两条 clipKey；12:00 抖音回报链接与 video id。

### #24「company 每天几点更新」
- 结论：**条目在发布当刻出现**（09:00 / 12:30 / 18:00）；**数字**（播放/点赞/完播）每天主要刷新三次：05:10（05:00 采完后）、21:30、21:50；12:00 和 15:30 的视频号补采**不写** company 表。
- 证据：`scripts/collect_retry.py` 采完即跑 `sync_company.py`；21:30 经营汇报第一步也是 `sync_company.py`；`scripts/daily_publish.py` 发完立刻登记中台。
- 下一步：要白天数字也跟上，我在 12:00/15:30 补采后各加一句 `sync_company`（几秒、无额外成本），你说一声。

## 2026-12-11 18:45 · 18:00 档三平台补齐（IT 执行）

- 事件：18:00 批次只发了视频号（`20261210-c-b2-charger` 18:01、`20261211-dance-rabbit-mei-v8` 18:02），抖音/小红书未发；18:40 `verify_platforms.py` 发出「三平台未齐」告警邮件。
- 处理：18:42–18:44 用 `scripts/publish_platform.py` 补齐 2 片 × 抖音/小红书共 4 条，全部 `ok:true`（dy stage=verify；xhs found_in_manager=true）。中台 platforms 已回写 `["sph","douyin","xhs"]`，`verify_platforms.py --no-email` 输出 `ALL_OK 三平台齐`（当日 6 条全齐）。
- 证据：`logs/publish-20261211-1840-threeplat-backfill.log`；`state/publish-ledger.json` 4 条 success；`state/publish-channels.log` 18:43:15 / 18:43:40 / 18:44:18 / 18:44:43 四条；ego 残留 space 0。
- 根因：视频号由 08:30/12:30/18:00 三个定时任务跑 `daily_publish.py` 自动发；**抖音/小红书没有对应定时任务，靠人工事后补**，18:00 档漏了这一步。
- 下一步（需 CFO/Owner 批）：把 dy+xhs 补发并入三批发布任务，或加一个批次后 20 分钟的兜底任务，否则每天仍可能漏。

## 2026-12-13 22:10 · 心跳「发布失败」误报修复（`scripts/heartbeat.py`）

- 触发：22:08:15 心跳再发 urgent「最近 2 小时有发布失败」，内容为 22:03:52 `dance-rabbit-mei-v10 channels failed`×2；但同条视频号 22:05:10 已重试成功（台账 success、后台已见），属误报。
- 根因：`check_publish_fail()` 只扫最近 2h 含 `FAIL/error` 的日志行，不看同 slug+平台之后是否已 success → 一次瞬时失败的 failed 事件会在 2h 内反复触发。
- 修改：解析 `state/publish-channels.log` 的 `<ts> <slug> <plat> <status>` 四列，按 slug+平台判定——**failed 之后有 success 的视为自愈，不告警**；仍保留「2h 内无成功覆盖的失败」告警。
- 验证：`python3 -m py_compile` 通过；4 组单测（真实日志→0 告警；未自愈→1 告警；合成自愈→0 告警；超 2h→0 告警）全过；清理了 `state/heartbeat-dedup.json` 的 `publish-fail` 键，避免新失败被 1h TTL 挡掉。
- 下一步：下次心跳（≤15 分钟）`state/heartbeat.log` 应见「2 条失败已被后续成功覆盖（自愈，不告警）」；失败明细仍可从 `state/publish-ledger.json` 与中台 publish_events 查，不再占 urgent。

## 2026-12-13 22:12 · `sync_company.py` 今日 4 条全不匹配（已修，commit `499b53c`）

- 触发：恢复邮件称「公司表同步已完成」，复核发现 `/api/company` 12-13 仍是 `views=0`。
- 根因（两处）：① `/api/company` 返回的 `platforms` 已是 **list**，脚本仍 `json.loads(...)` → TypeError 被 `except` 吞成 `plats=[]` → 无 `video_id` 的新条目永远匹配不上（老条目靠 `video_id` 直连更新，掩盖了问题）；② 视频号 18:00 批 22:03/22:05 才补发，超出 ±15 分钟窗 → c17/v10 配不上 sph 行。
- 修改：`platforms` str/list 都吃；sph 行匹配窗放宽到 **6h**（其它平台仍 15 分钟，标题 ≥3 字门禁保留）。
- 验证：`updated 60→64`；全表 before/after 只差 c17/v10 的 `video_id`（无误配）；`/api/company` 12-13 `views 0→1118`；`/api/channel-stats?days=1` 今日 5 条 sph 行 4 条补上 `slug`（剩 1 条是 kettle 同 md5 双发、没有公司条目，属发布纪律，非同步 bug）。
- 下一步：**21:30 汇报/05:10 采集**再跑 `sync_company.py` 时请确认 `updated` 计数包含当日条目；若 `updated` 长期等于 60 左右而当日有新片，优先怀疑匹配窗/类型问题。
- 完整复核：`state/after-login-verify-20261213.md`。
