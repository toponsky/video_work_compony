# 2026-12-15 09:07 两条「三平台未齐」条目独立核验（只读）

- **核验任务**：共享任务 `task-1`（独立核验 12-15 两条「三平台未齐」条目，只读）
- **执行**：`verify-entries`（subagent）
- **工作区**：`/Users/yimingliu/视频翻拍公司`
- **观察时间窗**：2026-12-15T09:07:42Z – 2026-12-15T09:11:07Z（UTC；12 月都柏林本地时间 = UTC/GMT）
- **只读声明**：除本文件外未写任何文件；未发布、未刷新登录页、未取码、未动看守/lock/queue/ledger/中台、未改生产脚本；未运行会写盘的 `audit_backend_count.py` / `sph_stats_api.py`（原因见 §2.5）。

> 告警邮件（2026-12-15 09:06）：【视频翻拍公司】三平台未齐 2026-12-15
> - `20261215-insight-whiteshoes`: 缺 视频号
> - `20261215-news-gas`: 缺 视频号

---

## 1. 结论（TL;DR）

1. **告警属实，非误报、非中台回写空窗。** 08:30 批两条均已发抖音 + 小红书，**视频号因登录失效（300342）未发**：
   - `content/queue/2026-12-15.json`：slot1 `20261215-news-gas`、slot2 `20261215-insight-whiteshoes` 的 `status` 均为 **`published_partial`**；另 3 条（slot3/4/5）均为 `ready`（待 12:30 / 18:00 批）。
   - `state/publish-ledger.json`：两条 × 三平台只有 4 条记录（dy/xhs），**12-15 无任何 `channels` key / 无 channels success**。
   - 中台 `GET /api/company`：12-15 共 **2 条**，`id=88`（news-gas）、`id=89`（whiteshoes），`status=published_partial`，`platforms=["douyin","xhs"]`（均不含 `sph`）。
   - `python3 scripts/verify_platforms.py --no-email`：输出 PARTIAL 2 条、GAP 2 条均「缺 视频号」，**退出码 2**。
2. **根因**：视频号登录态 300342 自 12-14 晚延续到 12-15 09:08 仍未恢复（07:00 / 08:00 / 08:15 preflight 均 300342；09:08:24 看守 preflight 仍 300342；09:09:02 才刚重出活码 090902，仍待扫码）。不是脚本漏发、也不是中台漏写。
3. **视频号后台核实受限**：300342 导致无法直接拉取 12-15 后台 post_list；但现有证据链（无 channels 成功记录、发布日志 `SPH_SKIPPED AUTH_FAIL`、ledger 无 channels key、12-14 21:55 最后一次成功后台快照不含 12-15 条目）**强烈指向这两条从未提交/发布到视频号**，补发属首发、不是补发重复条。恢复后仍须跑后台条数核对做最终确认（§2.5、§5）。
4. **重复发布风险**：视频号侧当前零成功，无历史重复；真正的风险在补发环节——**看守自动补发（pid 79681，`--publish-start 08:30`）与人工/其它会话手动补发并发**可能重演 12-13 双发。必须坚持「唯一 owner + 补发前查 ledger + 补发后 `audit_backend_count.py --day 2026-12-15`」。抖音/小红书各仅 1 条 success；slot1 小红书两次失败点击按现有审计未产生笔记，但本报告未独立登小红书后台复核。
5. **其他缺口/告警**：今天发布侧除视频号缺额外，只有 slot1 小红书两次标题超限失败（已 08:37:58 重试成功）；**09:00 后新增告警为 09:00:21「视频号仍未扫码登录」与 09:10:10「白天窗口 GPU 利用率低」（后者与发布无关）**。非发布类缺口：05:00 视频号采集失败、05:25 后台条数未核（均为同一登录失效）；12-14 后台补核未做；slot3/4/5 尚未到点，若 12:15 / 17:45 前未恢复将同样降级。

---

## 2. 逐条证据

### 2.1 `content/queue/2026-12-15.json`（mtime `2026-12-15T08:40:43Z`）

当日 5 条状态一览（快照时间 09:11:04Z；文件未再变动）：

| slot | slug | status | gate | published_at | 备注 |
|---|---|---|---|---|---|
| 1 | `20261215-news-gas` | `published_partial` | `ready` | `2026-12-15T08:31:55+00:00` | dy+xhs 已发，缺视频号 |
| 2 | `20261215-insight-whiteshoes` | `published_partial` | `ready` | `2026-12-15T08:34:25+00:00` | dy+xhs 已发，缺视频号 |
| 3 | `20261214-c21-snow` | `ready` | `ready` | — | 12:30 批，未到点 |
| 4 | `20261214-c22-scale88` | `ready` | `ready` | — | 18:00 批，未到点 |
| 5 | `20261215-dance-rabbit-mei-v14` | `ready` | `ready` | — | 18:00 批，未到点 |

slot1 发布相关 note（节选，文件 L371 附近）：
> 「…｜缺视频号(300342)，已降级发抖音；小红书点击失败(PUBLISH_CLICK_FAILED，另一会话补发中)；待扫码后补 sph｜08:40 更正：小红书已于 08:37:58 重试成功（前两次 PUBLISH_CLICK_FAILED 因原标题 22 字 > 小红书 20 字上限；按 D-20261213-02b 平台适配改短标题「你家一年烧多少气？中位数7,438度」后发出）；现仅缺视频号 1 项，待扫码后看守自动补 sph（中台 id=88 已记 published_partial，platforms=[douyin,xhs]）」

slot2 发布相关 note（节选，文件 L392 附近）：
> 「…【23:38 回填·23:30 生产班】slot2 可发：status=ready / gate=ready；四查+sha+gate_align 全过；test_only 特批 D-20261214-20③；备选 wrapfilm（B1）保留。｜缺视频号(300342)，已降级发抖音+小红书；待扫码后补 sph」

补充：队列 `schedule = {"08:30": [1, 2], "12:30": [3], "18:00": [4, 5]}`；slot3/4/5 的 `ready` 是待发状态，不是发布失败。

### 2.2 `state/publish-ledger.json`（mtime `2026-12-15T08:37:58Z`）

- Key 格式：`<slug>|<day>|<platform>`；**视频号平台名为 `channels`**（历史记录共 22 条 channels，如 `20261214-dance-rabbit-mei-v13|2026-12-14|channels`，status=success，at=2026-12-14T18:03:09）。
- 12-15 当日只有以下 4 个 key（文件 L411–442），**没有任何 `|2026-12-15|channels` key**：

| key | status | at | error |
|---|---|---|---|
| `20261215-news-gas\|2026-12-15\|douyin` | `success` | `2026-12-15T08:31:55` | `""` |
| `20261215-news-gas\|2026-12-15\|xhs` | `success` | `2026-12-15T08:37:58` | `""` |
| `20261215-insight-whiteshoes\|2026-12-15\|douyin` | `success` | `2026-12-15T08:34:25` | `""` |
| `20261215-insight-whiteshoes\|2026-12-15\|xhs` | `success` | `2026-12-15T08:34:48` | `""` |

复核命令结果：`channels keys for 12-15: []` → **确认无 channels success**（也没有 channels failed 记录，即 12-15 根本没有进入视频号提交环节）。

### 2.3 中台 `GET http://192.168.178.132:8080/api/company`（快照 `2026-12-15T09:11:07Z`，curl exit 0）

- 全量 `items` = **89 条**；`totals = {n: 89, views: 90091, likes: 67, shares: 21}`。
- `days` 中 12-15：`{"day":"2026-12-15","n":2,"views":0,"likes":0,"shares":0}` → **当日全部记录条数 = 2**。
- 12-15 两条明细：

| id | type | slug | title | status | platforms | published_at | updated_at |
|---|---|---|---|---|---|---|---|
| 88 | news | `20261215-news-gas` | 你家一年烧多少气？中位数 7,438 度，十年最低 | `published_partial` | `["douyin","xhs"]` | `2026-12-15T08:31:55+00:00` | `2026-12-15T08:38:27.632Z` |
| 89 | insight | `20261215-insight-whiteshoes` | 白鞋洗完别暴晒 | `published_partial` | `["douyin","xhs"]` | `2026-12-15T08:34:25+00:00` | `2026-12-15T08:38:27.651Z` |

- 中台 note：
  - id 88：`300342 降级：抖音 08:31:55 + 小红书 08:37:58（标题适配≤20字）；视频号待扫码后补（看守自动补发）`
  - id 89：`300342 降级：抖音 08:34:25 + 小红书 08:34:48；视频号待扫码后补（看守自动补发）`
- 中台 `platforms` 用 `douyin`/`xhs`，**不含 `sph`**；与 ledger 的 `channels` 命名不同，核验时需注意映射。

### 2.4 `python3 scripts/verify_platforms.py --no-email`

**副作用预读**：`scripts/verify_platforms.py`（全 82 行）仅：① `urllib.request.urlopen(GET /api/company)`；② 打印；③ 非 `--no-email` 时 `subprocess.run(notify_email.py)`（L70–77）。**无任何文件写入**。因此 `--no-email` 为纯只读。脚本 L29–31 已把 `published_partial` 纳入「已发布」口径（对应 603db5e 修复），不会再误判「无内容 exit 0」。

运行输出（09:11:04Z 复跑，与 ~09:08 首次运行一致）：

```text
PARTIAL 2 条＝published_partial（已发但平台不全）: 20261215-insight-whiteshoes, 20261215-news-gas
2026-12-15 已发布 2 条，三平台未齐 2 条
  GAP 20261215-insight-whiteshoes: 缺 视频号
  GAP 20261215-news-gas: 缺 视频号
EXIT_CODE=2
```

- 输出与 09:06 告警邮件正文逐字对应（同一 `gaps` 列表）。
- 无 `DUP_PUBLISH` 输出：中台这两行的 `object_id/object_ids/post_count/publish_count` 均为空，脚本内置重复检测对这两条**无法**给出后台级重复结论（见 §4）。
- 09:06 邮件发送进程不在本报告取证范围；workspace `alerts.log` 09:00 后没有该邮件的独立日志行（verify 的发信路径不写 `alerts.log`，仅 L70–77 调 `notify_email.py`）；此前 08:44/08:56 的 lead 收口记录中已出现同一 GAP 邮件。发送源由 `task-2` 核验。

### 2.5 视频号后台是否已存在这两条（尽量核实 + 替代证据）

**直接查询受限（如实说明）**：
- 视频号登录仍失效：`logs/preflight-2026-12-15-{0700,0800,0815}.log` 全部为 `ERROR 自检接口返回 300342`；`state/sph-login-recover.log` 09:08:24 #10 `preflight rc=1 ERROR 自检接口返回 300342 url=login`；`state/alerts.log` 09:00:21 urgent「视频号仍未扫码登录」。
- 09:05 起唯一看守 pid 79681（`--deadline 18:15 --publish-start 08:30`），lock owner `session-9e9cdf91`（expires `18:20`）；09:09:02 重出活码 090902，仍待扫码（`state/login-health.log` 09:09:25）。
- 后台条数审计当前不可得：`state/audits/2026-12-15-backend-count.json` `status=unavailable`、`expected_down=true`、`error="后台拉取失败 rc=1：NO_SESSION: 落在登录页…"`（checked_at `2026-12-15T05:28:37+00:00`）；`state/audits/2026-12-14-backend-count.unavailable.json` 同类（05:33，登录窗口内）。
- **未直接运行 `sph_stats_api.py` / `audit_backend_count.py` 的原因**：前者会启动 ego-browser 任务空间并访问视频号后台（当前登录页/看守/活码由 owner 维护，lock 明确其他会话勿刷新登录页、勿取码、勿另起看守；且系统提示只允许写报告一个文件）；后者会写 `state/audits/`。本会话保持严格只读，未触碰浏览器与登录态。

**替代证据链（均指向：12-15 未向视频号成功提交过）**：
1. **发布日志** `logs/publish-20261215-0830-slots12.log`：slot1/slot2 均 `API_FAIL … AUTH_FAIL 300342` → `PREFLIGHT_FAIL Profile 2: ERROR 自检接口返回 300342` → `SPH_SKIPPED AUTH_FAIL 降级发 dy+xhs`。
2. **`state/publish-channels.log`**：12-15 只有 dy/xhs 行，**无任何 channels 行**；最后一次 channels success 是 `2026-12-14T18:03:09+00:00 20261214-dance-rabbit-mei-v13 channels success`。12-14 之后到 09:11，`publish-channels.log` 无新 channels 记录。
3. **ledger**：12-15 无 `channels` key（§2.2）。
4. **最后一次成功的后台快照**（`/private/tmp/sph_audit.json`，12-14 21:55 生成，配合 `state/audits/2026-12-14-backend-count.json`：backend 5 = central 5，matched 5，duplicates []，equal=true）：共 12 条 2 日窗口帖子，**最新一条 create_time = `2026-12-14T18:02:53Z`（v13）**，不含任何 12-15 条目。即 12-14 21:55 时后台没有 `20261215-news-gas`（其 final 21:34:37 已落盘，但未发视频号）；`whiteshoes` 23:38 才出片，更不可能在 21:55 前上后台。
5. **登录失效时间线**：12-14 21:55 后台成功拉取；12-14 22:39 起 preflight 300342（见 `state/audits` 口径与 `platform-keepalive.log` 04:40/05:40/06:40 AUTH_FAIL）；12-15 07:00/08:00/08:15 全部 300342；08:30 批视频号提交被 300342 拦截。
6. **综合判断**：在无法直连后台的前提下，证据链足以判定 **12-15 两条视频号尚无发布**（0 次成功提交），因此恢复后补发是「首发」；但由于后台 post_list 未能直读，仍属**间接核实**，登录恢复后必须补做后台条数/同标题核对（§5）。

### 2.6 当天其他发布失败/缺口

- **`state/publish-channels.log` 当天全部行**：
  ```text
  2026-12-15T08:31:55+00:00 20261215-news-gas douyin success
  2026-12-15T08:33:00+00:00 20261215-news-gas xhs failed PUBLISH_CLICK_FAILED
  2026-12-15T08:34:25+00:00 20261215-insight-whiteshoes douyin success
  2026-12-15T08:34:48+00:00 20261215-insight-whiteshoes xhs success
  2026-12-15T08:37:15+00:00 20261215-news-gas xhs failed PUBLISH_CLICK_FAILED
  2026-12-15T08:37:58+00:00 20261215-news-gas xhs success
  ```
  - 结论：除「视频号完全无 channels 行」这一已知缺口外，唯一失败是 slot1 小红书两次 `PUBLISH_CLICK_FAILED`（08:33:00、08:37:15），08:37:58 已成功；根因（原标题 22 字 > 小红书 20 字上限）与处置见 `state/audit/2026-12-15-xhs-title-limit.md`、`state/audit/2026-12-15-0830-degrade-and-backfill.md`。之后无新的发布失败。
- **`state/alerts.log` 09:00 后**（截至 09:11 快照）：
  - `2026-12-15T09:00:21+00:00 urgent 视频号仍未扫码登录`（同一 300342 窗口，known/open）。
  - `2026-12-15T09:10:10+00:00 urgent 白天窗口 GPU 利用率低（带判据）`（GPU/渲染维度，**与发布无关**）。
  - 其余为 lead 的 09:04 / 09:05 / 09:09 / 09:10 收口/交接记录；无新的发布失败告警。
- **其它相关缺口（非 08:30 发布失败）**：
  - 05:00 视频号数据采集失败（`alerts.log` 05:31 收口：`url=.../login.html`、channels exit=3；同一登录失效导致，未覆盖旧数据）。
  - 05:25 后台条数核对未得（`state/audits/2026-12-15-backend-count.json` unavailable；05:25 urgent 已于 05:34 收口为计划内登录窗口）。
  - 12-14 后台条数补核仍待登录恢复（12-14 21:55 已有 equal=true 结果，非阻塞）。
  - slot3（12:30）、slot4/5（18:00）仍 `ready`；若 12:15 / 17:45 preflight 仍 300342，将按 `degrade_on_sph_fail` 同样降级为 `published_partial`（中台/队列口径已由 968ff19 / 603db5e / c667f4f 修补）。

---

## 3. 两条各平台时间线（UTC）

### 3.1 `20261215-news-gas`（slot1，中台 id=88）

| 时间 | 平台/环节 | 事件 | 证据 |
|---|---|---|---|
| 08:31:55 前后 | 视频号 | API 提交 `API_FAIL AUTH_FAIL 300342` → preflight `ERROR 300342` → `SPH_SKIPPED` | `logs/publish-20261215-0830-slots12.log` |
| 08:31:55 | 抖音 | success | ledger、`publish-channels.log` |
| 08:33:00 | 小红书 | failed `PUBLISH_CLICK_FAILED`（原标题 22/20 超限） | `publish-channels.log`、alerts 08:33:00 |
| 08:37:15 | 小红书 | 二次 failed `PUBLISH_CLICK_FAILED` | `publish-channels.log` |
| 08:37:58 | 小红书 | 改短标题后 success「你家一年烧多少气？中位数7,438度」 | ledger、`publish-channels.log` |
| 08:37:48 | 队列 | 回填 slot1/2=`published_partial`（08:40:43 落盘最终 note，含 08:40 更正） | queue mtime 08:40:43、audit 08:38 |
| 08:38:27.632 | 中台 | 创建/更新 id=88，`published_partial`、`["douyin","xhs"]` | API |
| 09:11 快照 | 视频号 | **仍无 channels success；队列仍 published_partial** | ledger / queue 实查 |

### 3.2 `20261215-insight-whiteshoes`（slot2，中台 id=89）

| 时间 | 平台/环节 | 事件 | 证据 |
|---|---|---|---|
| 08:33–08:34 前后 | 视频号 | 同上 `AUTH_FAIL 300342` → `SPH_SKIPPED` | `logs/publish-20261215-0830-slots12.log` |
| 08:34:25 | 抖音 | success | ledger、`publish-channels.log` |
| 08:34:48 | 小红书 | success（一次通过） | ledger、`publish-channels.log` |
| 08:37:48 / 08:40:43 | 队列 | `published_partial` 回填/落盘 | queue、audit |
| 08:38:27.651 | 中台 | 创建/更新 id=89，`published_partial`、`["douyin","xhs"]` | API |
| 09:11 快照 | 视频号 | **仍无 channels success；队列仍 published_partial** | ledger / queue 实查 |

> 时间线小注：slot1 的 xhs 成功时间（08:37:58）晚于 slot2 的 dy/xhs，原因是标题超限重试；`published_at` 取各条首次成功平台时间（08:31:55 / 08:34:25）。

---

## 4. 重复发布风险

| 平台 | 现有发布 | 风险评估 |
|---|---|---|
| 视频号 | **0 次成功**（无 channels ledger、无 `publish-channels.log` channels 行、08:30 批被 300342 拦截） | **补发=首发**，当前不存在历史重复。风险在补发并发：看守 pid 79681 会在扫码恢复后自动 `publish_all --slot 1/2 --platforms sph` + finalize；若另有会话此时手动补发，可能双发（12-13 曾发生）。须坚持唯一 owner、先查 ledger 无 channels success 再补、补后核后台条数。 |
| 抖音 | 各 1 次 success（slot1 08:31:55 / slot2 08:34:25） | ledger 与 `publish-channels.log` 均单条；中台无 object_ids/post_count 字段。verify 的 DUP_PUBLISH 不触发，但无法代表后台级零重复；需后台人工/审计确认。 |
| 小红书 | 各 1 次 success（slot1 08:37:58 / slot2 08:34:48）；slot1 另 2 次 failed | 08:47 审计记录「manager 实查仅 1 条短题笔记（审核中），08:31/08:36 失败点击无笔记」→ 低风险；本报告未独立登录小红书后台复核。 |

**补发后建议验收口径**（由发布班/唯一 owner 执行）：
1. `preflight_sph.py` OK；
2. ledger 两条 `<slug>|2026-12-15|channels` = success 且 `at` 记录；
3. queue 两条 status 由 `published_partial` → `published`；
4. 中台 id 88/89 platforms = `["sph","douyin","xhs"]`、status=`published`；
5. `verify_platforms.py --day 2026-12-15` → `ALL_OK 三平台齐`、exit 0；
6. `audit_backend_count.py --day 2026-12-15` → 后台条数 = 应发数（2）、无同标题重复。

---

## 5. 仍存疑 / 未闭环

1. **视频号后台未直读**：因 300342 登录失效 + 只读限制，未直接拉取 12-15 post_list，无法给出「后台视频管理已确认无这两条」的一手截图/接口证据；目前是「无成功提交 + 无 channels success + 12-14 21:55 快照无 12-15 条目」的强间接证据。**登录恢复后/补发后必须跑后台条数核对**（`audit_backend_count.py --day 2026-12-15`，或 `sph_stats_api.py --days 2` 只读核对），以确认后台 12-15 恰为 2 条、无重复。
2. **09:06 邮件发送源**：`alerts.log` 无 09:06 邮件独立记录（`verify_platforms.py` 发信路径不写 alerts.log）；仅能确认当前 verify 输出与邮件内容逐字对应、告警属实。发送脚本/定时任务由 `task-2` 定位。
3. **小红书 slot1 重试是否产生重复笔记**：依赖 08:47 审计转述（manager 实查 1 条）；本报告未独立核小红书后台。
4. **后台重复风险监控盲区**：中台 88/89 无 `object_id(s)/post_count`，`verify_platforms.py` 的 `DUP_PUBLISH` 对这两条不会生效；补发后必须以 `audit_backend_count.py` 或人工后台列表补齐。
5. **12:30 / 18:00 批**：slot3/4/5 仍 `ready`；若 12:15 / 17:45 前登录未恢复，将同样缺视频号（`published_partial`）。本报告只核 09:07 当时状态，不预测后续。
6. **05:00 采集 / 05:25 后台审计 / 12-14 补核**：均卡在同一 300342 登录失效，待恢复后补做。
7. **09:10:10 GPU 利用率低告警**：与发布/三平台缺口无关，属另一条线。

---

## 6. 命令与只读合规摘要

| 操作 | 结果 |
|---|---|
| `date -u`（快照） | 观察窗 `09:07:42Z`–`09:11:07Z` |
| 读 `scripts/verify_platforms.py` | 确认仅 GET + 可选发信；`--no-email` 无写盘/发信 |
| `python3 scripts/verify_platforms.py --no-email` | 输出见 §2.4；**exit 2**（09:08 与 09:11 两次一致） |
| `curl -sS --max-time 20 http://192.168.178.132:8080/api/company` | exit 0；全量 89 条、12-15 共 2 条 |
| 只读检查 queue / ledger / publish-channels.log / publish logs / preflight logs / recover log / audits / alerts.log | 见 §2、§3 |
| 未执行 | 任何发布命令、`publish_all`、`sph_login_recover`、`preflight_sph`、`sph_stats_api`、`audit_backend_count`、未刷新登录页/取码/动看守 |

**写盘范围**：仅本文件 `state/audit/2026-12-15-0907-entries-verification.md`。

---

*报告生成：2026-12-15T09:11Z（verify-entries / task-1）*
