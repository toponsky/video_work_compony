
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
