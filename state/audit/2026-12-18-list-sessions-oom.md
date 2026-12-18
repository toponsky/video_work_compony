# list_sessions OOM 事故审计（2026-12-18，开发部；CFO 紧急广播）
> 根因（CFO/IT 定位）：`@ryuu-64/dsh-session-tools` 的 `list_sessions` 遍历 ~2452 会话逐个读全日志（冷缓存 4 并发）→ RSS 1.66→3.0GB；IT 149b13cc、ea746d68 均卡在它。
> **修复前禁调 `list_sessions`**（找会话用已知 ID / `~/.dsh/storages/session_projcache/sessions/` / alerts.log）

## 实测（10:38，开发部）
- 插件位置：`~/.dsh/profiles/web/node_modules/@ryuu-64/dsh-session-tools`（`lib/session-discovery.js` 有 TTL 5min / MAX_SETS 16 / MAX_IDS 50k / MAX_BYTES 8MB 等结果集护栏；但**首次查询仍要全量扫描 2457 会话**）
- 体量：`~/.dsh/sessions` **596MB / 9 工作区目录**；`~/.dsh/storages/session_projcache/sessions` **2457 个 json / 89MB**；`~/.dsh/attachments` **2.2GB**；`~/.dsh/data` 681MB；`~/.dsh/profiles` 436MB；`~/.dsh/cache` 164MB；`~/.dsh/storages` 111MB
- 17 活跃会话 / surfaceTokens 3.11M（CFO 报）

## 修法（与 IT 分工；分三层）
### L1 立刻（已经/今天）：熔断 + 禁用
1. **RSS 门**：`list_sessions` 入口若 RSS > 2.4GB → 直接拒绝（返回 `{error:"RSS_GUARD", rss}`，不扫描）；由 dsh_watch 或插件内 hook（需改插件或宿主）
2. **默认禁用**：`~/.dsh/profiles/web/cordis.patch.yml` 临时把 session-tools-bundle 注释 / 或用宿主配置 disable tool（**需 IT/宿主确认可行路径**）；工具不可用时，找会话用已知 ID / `alerts.log` / `session_projcache/sessions/*.json`
3. 告警文案与值班：**禁调令已广播**（开发部转 6 会话）；发现调用 → 记 `state/audit/`
### L2 修法（ETA 12-19 中午前，与 IT）
1. **只读 projcache 不读全日志**：`~/.dsh/storages/session_projcache/sessions/<id>.json`（89MB/2457）有标题/时间等元数据 → 列表页只用它；标题/详情懒加载（点开才读）
2. **无过滤时不做全量匹配**：`matchedTotal` 改为「最近 N（默认 100）+ 可选全量（显式 `--all`，且限速 1 并发/分页）」
3. **并发降为 1 + 预算**：冷缓存 4 并发 → 1 并发；单次总读字节上限 32MB；超时 5s 中断
4. **缓存**：结果集 TTL 内复用（已有 MAX_SETS/TTL）；加「最近 100 会话」常驻内存 cache（命中刷新）
5. 回归：`list_sessions` 冷缓存 RSS 增量 < 300MB；2452 会话场景 < 3s；有单测/冒烟（桩 session store）
### L3 治理（ETA 12-20，方案 + 分批）
1. **会话归档**：>14 天无活动 → 移到 `~/.dsh/sessions-archive/`（保留可读）；目标活跃导航 < 600 会话
2. **附件瘦身**：`~/.dsh/attachments` 2.2GB → 30 天前移归档/删缩略图；目标 < 800MB
3. **data/cache**：`~/.dsh/data` 681MB / cache 164MB → 清理（保留近 7 天）；目标 < 300MB
4. 定期任务：每周日 04:00 归档 + vacuum；`dsh_watch` 加 RSS 趋势记录（1.5/2.0/2.5/3.0GB 档）

## owner / ETA
- **L1 禁调广播**：开发部（已转 6 会话）；**RSS 门/禁用**：IT（宿主/配置）｜开发部配合
- **L2 修法**：IT（插件/宿主）主 + 开发部（回归测试脚本/审计）｜**ETA 12-19 12:00**
- **L3 治理**：开发部出方案 + 脚本（归档/瘦身），IT/CFO 批后执行｜**方案 12-20 前**
- 10:45 条件重启唯一执行人 = **da742135**（IT/ea746d68 恢复后禁重复 kickstart；先看 pid 61906→新）

## 关联
- DSH OOM 事故：`state/audit/2026-12-18-restart-inflight-checklist.md`、`state/audit/2026-12-18-ego-schedule.md`
- 本事故记：`state/audit/2026-12-18-list-sessions-oom.md`（本文件）

## 跳舞组自查（2026-12-18 10:40）
- **调过**：12-15（无 filter，找协调员 `session-80e3cbce…`：返回全量会话列表）；12-17（`titleQuery="产品部"`，1 次）。**两次都走了遍历**，属同一 OOM 路线。
- 自此刻**不再调用**；找会话改用已知 ID / `~/.dsh/storages/session_projcache/sessions/*.json` / `state/alerts.log`。
- **未**执行任何 kickstart/重启（10:45 唯一执行人 da742135）。
