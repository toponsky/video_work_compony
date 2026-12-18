# 「DSH web 内存偏高」10:04 normal 告警轮（10:10–10:23）

> 告警：`2026-12-18T10:04:13+00:00 normal DSH web 内存偏高` — RSS 2747.0MB（阈值 2600/3200）→ 本会话 `da742135`。
> 同窗：IT 部 `149b13cc`（CFO 指定的受控重启执行人）；CFO `bf38f703`；10:19:25 升级后的 urgent 告警会话 `ea746d68`。
> 本会话只读核验 + 同窗交接。**未重启、未改配置/插件、未删会话、未改 dsh_watch.py/alert.py。**

## 1. 结论

1. **告警属实，但 10:04 只是 09:23 受控重启后持续高位的又一次采样；10:19:25 已升级为 urgent**：`dsh_watch` 10:04 报 2747MB（normal），10:09 2886MB、10:14 2910MB 被 30min 去重压制，10:19:25 **3289MB** 触发 urgent「内存逼近上限」。期间 RSS 在 **1.66–3.48GB** 之间大幅摆动（10:08:29 曾 1.66GB；10:17:37 峰值 3.48GB；10:19:54 回 3.07GB；10:21:33 3.26GB；10:23:11 3.26GB），CPU 约 60–450%。**未发生 OOM**：09:23 重启后 `web-3080.log` 无新增 FATAL/OOM，最近崩溃仍为 07:34。
2. **从负载侧看，主因是「多个大上下文会话并发」而非单会话泄漏**（未做 heap snapshot，无法逐对象归因）：近 10 分钟 **17 个会话活跃**，`surfaceTokens` 合计 **约 3.11M**；其中 IT 433k、CFO 351k、All Hands 313k、审查部 301k、开发部/夜巡/新闻 4 个会话各 184–242k。10:08–10:09 的 1.66→3.0GB 跃升与多个会话同时活动时间吻合；10:15 All Hands 前后并发进一步升高。另有 4 个 dsh-context worker 线程持续占用（各约 5min CPU/45min）。
3. **存量与会话量是结构性成本**：`~/.dsh/sessions` 2452 个会话文件、**591MB**；`attachments` **2.2GB**；projcache 2360 个会话，surface 合计 60.3M tokens，其中 ≥300k 的 24 个、≥500k 的 0 个。8GB 宿主机 + `--max-old-space-size=4096` + 17 个并发大上下文会话，RSS 在 3GB 附近震荡、swap 已用 2.0–2.4GB/3.07GB 属容量问题，不是偶发。
4. **10:19 的处置权与风险**：CFO `D-20261218-08` 已批条件重启（原定 IT `149b13cc` 执行）：10:45 看 RSS **>2.8GB** 或任一时刻 **>3.2GB** 则受控重启；**>3.5GB 或 CPU>300% 可提前**；≤2.8GB 则推到 12:35–13:00。**但 `149b13cc` 自 10:08:02 起的 `list_sessions` 调用持续 pending（10:23 仍未返回，15min+）**，存在「10:45 无人执行」或「新 urgent 会话重复 kickstart」风险。本会话已把该情况同步给 `ea746d68`、`149b13cc`、`bf38f703`，请 CFO/值班在 10:40 前确认执行人。
5. **本会话不重启**：当前 17 个活跃会话中包括正在出报告的 IT/CFO/All Hands/审查/开发部，重启会全部打断；且现有规则是 10:45 条件执行，当前 RSS 3.26GB 未到 3.5GB 立即线。由 `ea746d68` 或 IT 按清单执行更稳妥。
6. **10:32 关键补充——`list_sessions` 全量读日志才是 10:08 后内存/CPU 的主要来源，且把两个执行人卡死**：见第 7 节。IT `149b13cc`（10:08:02 起）与 urgent `ea746d68`（10:23:18 起）都卡在 `list_sessions`，至 10:33 未返回；这解释了 10:08 后 RSS 从 1.66GB 拉到 3.0GB+、4 个 worker 线程持续高 CPU，也意味着 **10:45 原定执行人可能无法行动**。已向 CFO 报告并请示执行人，建议 CFO 授权本会话或改用独立 launchd 定时任务。

## 2. 采样时间线（本会话实查）

| 时间 | RSS | CPU | 备注 |
|---|---|---|---|
| 10:04:13 | 2747MB | — | dsh_watch normal 告警（本会话） |
| 10:05:24 | 3200MB | 128% | 本会话首轮采样峰值 |
| 10:06:58 | 3199MB | 119% | |
| 10:08:29 | **1663MB** | 62% | V8 GC/回收后骤降 |
| 10:09:15 | 2958MB | 224% | 7 分钟 +1.3GB |
| 10:09:25 | 2886MB | — | dsh_watch（normal 被去重压制） |
| 10:11:26 | 2926MB | **452%** | 短时 CPU 峰值 |
| 10:14:25 | 2910MB | — | dsh_watch（normal 被去重压制） |
| 10:14:46 | 2959MB | 69% | |
| 10:15:44 | 3293MB | 229% | All Hands 开窗前 |
| 10:16:56 | 3338MB | 251% | 17 会话活跃、surface 3.11M |
| 10:17:37 | **3480MB** | 116% | 距 3.5GB 提前重启线仅 20MB |
| 10:18:47 | 3367MB | 350% | |
| 10:19:25 | 3289MB | — | **dsh_watch urgent「内存逼近上限」** |
| 10:19:54 | 3068MB | 104% | 回落 |
| 10:21:33 | 3257MB | 177% | 再度上冲 |
| 10:23:11 | 3263MB | 108% | 本报告落笔时 |

> 补充：10:06 同窗采样 free pages 仅 5028（约 20MB）；10:08–10:09 `vm.swapusage` used 2.0–2.4GB（total 3072MB）。10:07:42 IT 同窗 `vmmap`：physical footprint 3.0GB、peak 3.3GB；writable resident 3.0GB。说明 RSS 摆动主要是 V8 GC/压缩，不是进程重启。

## 3. 活跃会话上下文（10:16 实测）

- 近 10 分钟活跃 **17 个**，`surfaceTokens` 合计 **3.11M**、`pressureTokens` 合计约 5.9M。
- Top（10:19 左右）：IT 部 433k、CFO 351k、All Hands 313k、审查部 301k、开发部 9bed 242k、开发部新闻 507e 236k、开发部夜巡 db05 218k、开发部专用 dc0f 184k、开发部搞笑 66cf 172k、GPU 告警 bd0e 143k、视频生产 3f5b 143k、产品部 9ad4 164k、飞书登录 9d95 277k。
- 10:11 采样为 15 个活跃/2.72M；10:16 增至 17 个/3.11M，与 RSS 3.3–3.48GB 同步。
- 结论：每个大上下文会话会同时持有事件日志、投影缓存和 prompt 状态；17 个一起活跃时，4GB 堆与 8GB 物理内存余量很小。**不是某个会话「漏」了，而是并发×上下文规模超出机器容量。**

## 4. 协同与交接

- 10:19:25 `dsh_watch` 升级 urgent，新会话 `ea746d68-cfec-4510-88b2-9632b1a2db51` 已启动；本会话 10:21 已向它交接完整时间线、CFO 条件重启规则、IT `list_sessions` 卡住风险。
- 已同步 IT `149b13cc`：其 `list_sessions` 自 10:08:02 pending、10:23 未返回；请其直接 bash 核 RSS 并按条件执行，与 `ea746d68` 对齐。
- 已同步 CFO `bf38f703`：请在 10:40 前明确 10:45 执行人（IT 或 `ea746d68`），避免无人执行/重复 `kickstart`。
- 检查单：`state/audit/2026-12-18-restart-inflight-checklist.md`；10:21 快速核对无 render/publish/collect 进程、GPU 未占、无当日新发布锁；但 17 个活跃 agent 会话会被重启打断。
- 重启后必核（摘自 CFO/清单）：pid 变化、`--max-old-space-size=4096`、`restart.log`、`armed`、看守 69065/space 196/登录页/lock 12:20；`dsh_watch` 的 postrestart 检查由 9d95e6d2 10:45:30 起等 pid。

## 5. 建议（供 Owner/CFO 决策，本轮未改）

1. **告警降噪（最直接的反噬）**：内存偏高是「DSH 自身过载」，但 `alert.py` 每封邮件都会在 DSH 内新建一个完整 agent 会话；本窗口 10:04、10:19 两封已产生两个会话，叠加 All Hands 前的高并发，形成正反馈。建议：
   - normal 级「内存偏高」只走飞书/值班，不触发邮件会话；urgent（>3.2GB）再走邮件+agent。
   - 或 `notify_email.py` 加固定 `References`/`emailBindings`，把内存告警固定到一个值班会话，避免每封新会话。
   - 30min 去重可保持；但 urgent 已升级时，normal 不必再补发。
2. **会话治理**：给长驻大上下文会话设 compaction/归档阈值（例如 surfaceTokens >300k 触发压缩/开新会话）；当前 ≥300k 有 24 个，活跃的 17 个中 10 个 >140k。由各部门按节奏执行，避免所有大会话长时间并发。
3. **容量/参数**：8GB 机 + 4096 heap + 多个 worker 的余量太小；heap 提到 4096 只是把 OOM 线后移，未减少峰值。中期看升级内存/换机，或限制并发 worker/会话数；是否调低 `--max-old-space-size`（让 GC 更早收缩）需由 IT 的 heap 排查结论定，**不建议本会话擅改**。
4. **10:45 重启执行**：按 CFO 条件执行；若 IT `list_sessions` 仍卡住，建议 CFO 授权 `ea746d68` 执行，或 IT 用 bash 直接操作，**只允许一个执行人**。
5. **工具侧问题**：`list_sessions(limit=100)` 在 17 个活跃会话/2360 会话时 pending 15min+，疑似 DSH 性能/锁问题；建议 IT 在 heap 排查报告中一并记录（可能与会话扫描/上下文投影有关），必要时低峰复现。

## 6. 未做 / 边界

- 未重启（`launchctl kickstart` 未执行）、未改 `start-dsh.sh`/heap 参数、未改 `dsh_watch.py`/`alert.py`/`notify_*.py`、未改插件配置、未删/归档会话。
- 未做 heap snapshot（需低峰，约 2× 内存）；未逐对象归因。RSS 与活跃上下文规模的相关性来自时间线 + projcache 实测，属强相关推断。
- 本会话 10:21 的三条 `session_send` 回执为「已排队」；未确认对方已读。
- 关联：`2026-12-18-0930-dsh-mem-high.md`（09:29 轮）、`2026-12-18-dsh-oom-schedule-delay.md`（07:34 OOM 根因）、`2026-12-18-dsh-restart-kills-watcher.md`（重启杀看守）、`2026-12-18-restart-inflight-checklist.md`。

## 7. 关键补充（10:32）：`list_sessions` 全量读日志是 10:08 后内存/CPU 的主要来源，并把两个执行人卡死

### 7.1 机制（读插件源码）

- 插件：`~/.dsh/profiles/web/node_modules/@ryuu-64/dsh-session-tools/`
  - `lib/session-discovery.js`：`list_sessions` 先 `query.listSessions()` 取全部可见普通会话，再调用 `sortByActivity(candidates, ...)` 按「最近活动」排序；返回页的每一行还调用 `readTitle`。
  - `lib/session-activity.js`：`createActivitySorter.sort()` 对 **records 中每一个会话** 调 `activity()`；只有在 `ctx.sessions` / `ctx.agents` 里有 live session 时才用 `snapshotEvents()`，否则走 `persistence.stat(id)` + `persistence.open(id,"read")` + `reader.read(0, undefined, {signal})`，即 **打开并读取该会话完整日志**，再解析事件算最后活动时间；`Promise.allSettled` 启动 **4 个 worker** 并发。
  - 结果缓存 `cache` 只在进程内、按 `(id, revision)` 缓存；**没有跨重启持久化**。重启后第一次 `list_sessions` = 冷缓存全量扫描。
- 规模：当前 `~/.dsh/sessions` 共 2452 个 `session.v4.jsonl.zstd`、591MB 压缩；本机最大单个 25MB（`session-0cb5498e...`），另有 22MB/19MB/15MB/13MB…。全量读+解析是分钟级、数 GB 级内存/IO 的操作，且 4 worker 并发。`list_sessions` 的描述是「list … id and current state」，实际代价是「读全量日志」。

### 7.2 时间线与证据

| 时间 | 事件 |
|---|---|
| 10:08:02 | IT `149b13cc` 发出 `list_sessions(limit=100)`（call_00_4O9k8QLfbk6rlrLVqn4W9538），**至今 pending** |
| 10:08:21–10:09:15 | 本会话采样 RSS **1.66GB → 2.96GB**（+1.3GB/54s），CPU 42–267%；与全量扫描开始时间吻合 |
| 10:08–10:10 | `list_sessions` 期间 4 个 worker 线程持续占用；10:32 采样各线程 UTIME 约 11:49（10:05 时约 4:54，40 分钟 +7min CPU） |
| 10:23:18 | urgent `ea746d68` 发出 `list_sessions(limit=30)`（call_02_HaR5Czy6wjGPGDCN7eXy2083），**同样 pending**；两个全量扫描叠加 |
| 10:31:50 | RSS 回落到 2.63GB（GC/部分释放），但两个 pending 调用均未返回；10:33 仍未返回 |
| 10:32 采样 | `lsof -p 61906`：39 个 `sessions/` 文件打开，其中可见 `session.v4.jsonl.zstd` 正在被读取（如 `session-507e1469...`、`session-a561861c...`），与逐个读日志一致 |

> 说明：此前 09:30 轮报告强调的 dsh-context overview 重建是重启后 warm-up 的另一来源；**10:08 之后的尖峰与 IT 的 `list_sessions` 调用在时间上精确吻合**，且 pending 具体就是该调用。两者可能叠加；未做 heap snapshot，无法给出百分比。

### 7.3 后果

- **执行人双卡**：CFO 指定的 IT `149b13cc` 与 10:19 升级后的 urgent `ea746d68` 都卡在 `list_sessions`，无法在 10:45 执行条件重启，也无法读取后续消息（`session_send` 消息只能排队到它们下一步）。
- **自放大**：告警/协调会话越多，越需要「找会话」，越容易调用 `list_sessions`，越把内存/CPU 推高；这比「每封邮件建会话」更直接、更致命。
- **重启后复发风险**：重启会清空扫描、释放内存，但缓存是冷的；若重启后又有会话调用 `list_sessions`（尤其带 `titleQuery` 或在 2452 会话全量上），会再次全量读日志。

### 7.4 立即规避与修复建议

1. **立即**：所有会话在协调/告警时 **不要调用 `list_sessions`**；用已知 session ID（如 `9d95e6d2-11f0-43d1-9332-06618bca7c03`、`8ae86b4b-38d1-4fc2-a09e-beee4d963109`、`bf38f703-...`）、`state/alerts.log`、projcache 标题映射，或直接 `session_send`。
2. **重启协调**：10:45 前由 CFO 明确唯一执行人；执行人只做 bash/ps/launchctl，不调用 `list_sessions`。本会话已向 CFO 请示代执行或改用独立 launchd 定时任务。
3. **重启后**：至少 10–15 分钟内不做全量 `list_sessions`；如必须查，先传 `workspacePath` 缩小候选（但公司 workspace 仍有 ~1458 会话，仍重）。
4. **治本（需 Owner/IT 决策）**：
   - 修插件 `session-activity.js`：活动时间改为读持久化索引/header 的 `updatedAt`/文件 mtime，或持久化 activity cache，避免冷启动全量读日志；
   - 或在 DSH 侧给 session list 提供 `lastActivityAt`，`list_sessions` 不再读全文；
   - 或评估移除/替换 `@ryuu-64/dsh-session-tools` 的这一实现（会失去 `session_send/create` 等工具，需先有替代）；
   - 告警/协调规范：告警邮件正文直接带相关 session ID，避免 agent 用 `list_sessions` 查人。
5. **观测**：10:45 条件重启前，由未卡住的会话（本会话/CFO）用 `ps` 采样；若 >3.5GB 或持续 >300% CPU，按 CFO 规则提前。
