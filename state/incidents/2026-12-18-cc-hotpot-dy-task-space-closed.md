# 事故账 · 12-18 08:33:05 CC《热菜别等凉》dy「Task space does not exist」= 并发 `sph_api_precheck` 全量清场把在飞 `dy-pub-*` 关掉

> 告警：`2026-12-18T08:33:05+00:00 urgent dy 发布失败（三平台齐发）`（`20261217-insight-cc-hotpot`）
> 记录：lead（IM·dy 告警轮，`session-8732a625`）｜2026-12-18 08:50 UTC
> 关联：`logs/publish-20261218-0830-slots12.log`、`state/publish-channels.log`、`state/publish-ledger.json`、`content/queue/2026-12-18.json`、`state/incidents/2026-12-18-0830-degrade-300333.md`

## 0. 结论（先看）

1. **告警已闭环**：CC 抖音首试 08:33:05 失败（submit 阶段），**08:33:50 重试、08:34:17 成功**（`DY_RESULT ok:true stage:verify`）；queue/ledger/中台/channels 均已记 success。
2. **无重复发布**：抖音后台实查（08:38:47，Profile Default）`作品 (108)`，`热菜别等凉` **只有 1 张卡片、发布时间 `2026年12月18日 08:34`**（= 重试那次）；`08:33` 首试**没有**落成作品。SC《高考改革放慢》1 张、`08:31`。
3. **根因不是 ego 随机抖动**：08:32:48 另一会话（`session-d9f5cae4`，视频号登录告警轮）并跑 `preflight_sph.py; sph_api_precheck.py`；`sph_api_precheck.py` 的 `finally` 执行 `ego_spaces.py --close --keep sph-login-qr` —— 这是**全量关掉所有 agent space**，正好把 08:32:50 建、正在上传/提交的 `dy-pub-mxsqdaud`（space id 289）关掉 → submit 抛 `Task space does not exist`。08:33:04 该命令返回、08:33:05 DY_RESULT 失败，时间对得上；08:32:30–08:33:25 窗口内**只有这一次** close 触发（全量转录已核）。
4. **同族隐患**：`daily_publish.fanout_platforms` 每发一个平台也做一次全量 `--close --keep sph-login-qr`；任何并发 ego 任务都可能被它误杀。已一并修。
5. **已修**（commit `4803e65`，已推送 origin；见 §3）：预核/发布清理一律按**自己的 space 前缀**；`sph_api_precheck` 不再全量清场；API 会话读完 cookie 自关；全局 `--close` 在检测到发布/采集进程时自动保护在飞前缀（`--force` 可绕过）。回归测试 + 现场实测通过。
6. **当前状态（08:45）**：SC / CC 均 `published_partial`，抖音+小红书齐、**只缺视频号**（sph 真失效 300333，待扫码；扫后由看守/发布班补 sph）。非本次 dy 告警遗留；sph 侧由 `session-d9f5cae4` / `session-ac32c7ab` / 发布班 `8ae86b4b` 跟进。

## 1. 时间线（UTC，全部可复核）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 08:30:15 | 08:30 批启动（`daily_publish --slots 1,2`） | `logs/publish-20261218-0830-slots12.log` |
| 08:31:20 / 08:31:59 | slot1 SC：dy / xhs 成功 | `state/publish-channels.log` |
| 08:32:48 | **`session-d9f5cae4` 并发执行** `python3 scripts/preflight_sph.py; python3 scripts/sph_api_precheck.py` | 该会话 tool/call 08:32:48（描述「Run sph preflight and API precheck」） |
| 08:32:50 | 批内 slot2 dy 建 space `dy-pub-mxsqdaud`（base36 解码 = 08:32:50.725；space id 289） | 会话名可解码；批日志 `[289 "dy-pub-mxsqdaud" closed]` |
| 08:32:50–08:33:03 | dy 上传：`[4s] file set / [6s] editor ready / [9s] filled / [13s] upload complete` | 批日志 |
| ~08:33:03–04 | `sph_api_precheck.py` 结束，`finally` 跑 `ego_spaces.py --close --keep sph-login-qr` → 全量关 agent space（含 289） | 该命令 08:33:04 返回（`PREFLIGHT_RC=2` / `API_FAIL AUTH_FAIL 300333`） |
| 08:33:05 | dy submit 点「发布」时 space 已不在 → `DY_RESULT:{"ok":false,"stage":"submit","error":"EXCEPTION","message":"Task space does not exist..."}`；`[289 "dy-pub-mxsqdaud" closed]`；告警「dy 发布失败（三平台齐发）」 | 批日志；`state/alerts.log` 08:33:05 |
| 08:33:31 | 批内 xhs 成功（`FANOUT_OK xhs`）；批次按 partial 收尾 | 批日志；`publish-channels.log` |
| 08:33:50 → 08:34:17 | 发布班/值班按「只重试一次」重跑 `publish_platform.py dy`（新 space `dy-pub-mxsqelgc`，base36 = 08:33:51）；**成功**（`stage:verify`） | `state/publish-ledger.json` `20261217-insight-cc-hotpot\|2026-12-18\|douyin = success 08:34:17`；`publish-channels.log` |
| 08:34–08:36 | 四线落账；清 3 个 stray space（保留 `sph-login-qr`） | `state/incidents/2026-12-18-0830-degrade-300333.md` |

## 2. 根因（代码级）

- `scripts/sph_api_precheck.py`（**修前**）：`finally` 固定执行
  `ego_spaces.py --close --keep sph-login-qr`。
- `scripts/ego_spaces.py`（**修前**）：`--close` 的过滤条件只有「agent 创建 + 不在 KEEP」→ **关掉所有 agent space**。
  它不知道别的进程正在用 `dy-pub-*` / `xhs-publish*` / `videostats-*` 等。
- `scripts/daily_publish.py::fanout_platforms`（**修前**）：每发一个平台后同样执行全量
  `ego_spaces.py --close --keep sph-login-qr`。
- `scripts/vendor` / xhs-flow 的 `dy_publish.js`、`xhs_publish.js` 自己不关 space（依赖外部清理），
  所以一旦外部全量清场，正在 submit 的批次直接挂。

**触发链**：d9f5cae4 在 08:32:48 跑双路预核（本意只读、确认视频号登录态）→ 其收尾全量清场 → 覆盖了
08:30 批正在进行的 slot2 抖音发布 → submit 失败。**不是**抖音登录态问题、**不是** ego 随机抖动、
**不是**重复发布冲突。

为什么不是「ego 随机抖动」：
- 抖动无法解释「08:33:05 恰好在 `sph_api_precheck` 08:33:04 结束的下一秒」；
- 同一时段 `daily_publish --slot 2 --force` 的 38652 其实是 `--slots 1,2` 自己派生的子进程（`daily_publish.py` L619-624），不是另一个并发发布；
- 08:32:30–08:33:25 窗口内全量转录只有 d9f5cae4 这一条 `sph_api_precheck` 调用会触发 close（`ego_sweep` 08:15 已跑、下次 10:15；`fanout` 清场在 dy 结束之后才跑）。

## 3. 修复（2026-12-18 08:45 落地，commit `4803e65` 已推 origin）

> 注：改动落盘后恰逢 08:47 另一会话的 agenda 提交（`git add -A`），被并入 `4803e65`；本文件列出的 7 个文件即全部改动，未夹带其它逻辑。

| 文件 | 改动 |
|---|---|
| `scripts/sph_api_precheck.py` | `finally` 改 `--close --prefix sph-apipre-`（只清自己开的前缀）；文档注明禁止全量清场 |
| `scripts/publish_sph_api.py` | `SESSION_JS` 读完 cookie 立即 `completeTaskSpace(..., {keep:false})` 关自己的 space（API 直发不再留 tab，也不再依赖外部清理） |
| `scripts/publish_platform.py` | ego 发布结束后只清本平台前缀（`dy-pub-` / `xhs-publish` / `sph-pub-`，保留 `sph-login-qr`） |
| `scripts/daily_publish.py` | `fanout_platforms` 清理改为按本平台前缀（`dy-pub-` / `xhs-publish`），不再全量 |
| `scripts/ego_spaces.py` | 无 `--prefix` 的全局 `--close`：检测到在跑的发布/采集进程时，自动跳过其在飞前缀并输出 `KEPT_ACTIVE`；新增 `--force` 强制全关；**`--prefix` 语义不变**。正则锚定行首，避免 `bash -c "sleep 900; python3 ..."` 误判 |
| `scripts/ego_sweep.py` | `BUSY` 增补 `sph_api_precheck.py` / `publish_douyin.py` / `sph_qr_extract.py`（发布/采集在跑时清扫跳过） |
| `scripts/tests/test_ego_space_guard.py`（新增） | 5 项回归：在飞前缀识别、sleep 包装不误判、JS 保护、`--force` 绕过、调用方按前缀清理 |

### 验证（实跑，08:43–08:47）

- `python3 scripts/tests/test_ego_space_guard.py` → **5/5 OK**；`scripts/tests/test_ego_false_alarm.py` → 仍 **12/12 PASS**。
- 现场守护测试（真实 ego）：建 `dy-pub-guardtest` / `xhs-publish-guardtest` / `dummy-guardtest`，起一个假的 `publish_platform.py` 进程，
  跑 `ego_spaces.py --close --keep sph-login-qr` → 输出 `CLOSED 1: dummy-guardtest | KEPT_ACTIVE 2: dy-pub-guardtest, xhs-publish-guardtest`；
  停掉假进程再跑 → 两个测试 space 被正常清掉；`sph-login-qr` 全程保留。测试 space 已清干净（08:45 复查仅剩 `sph-login-qr`）。
- 现场预核隔离测试（真实 ego）：建 `dy-pub-prechecktest`，跑真实 `python3 scripts/sph_api_precheck.py`（当前 sph 仍 300333）→
  `dy-pub-prechecktest` **未被关**，且无 `sph-apipre-*` 残留（自关生效）。测试 space 已清。
- 未在发布窗口做真实重发（抖音今日 2 条均在，不重复发）。
- 12:30 / 18:00 批：修后 `sph_api_precheck`、`preflight_sph`、采集与发布可并行，不再互相清场；仍建议（非必需）发布前 2 分钟不做全量 `ego_spaces --close`。

## 4. 抖音后台复核（无重复）

- 方法：ego 只读打开 `creator.douyin.com/creator-micro/content/manage`（Profile Default，独立 space `dy-audit-*`，用完自关）；
- 结果（08:38:47）：`作品 (108)`；`热菜别等凉` 出现 1 张作品卡，标题 `热菜别等凉`、发布时间 **2026年12月18日 08:34**、时长 `00:16`；
  `高考改革放慢` 出现 1 张，`2026年12月18日 08:31`、`00:48`。文本里「热菜别等凉」计数 2 = 标题 + 描述开头各 1 次（同一张卡），不是 2 条作品。
- 结论：**首试未落作品、无重复**；重试成功 1 条。`state/publish-ledger.json` 08:34:17 success 与之吻合。

## 5. 影响 / 后续

- **本次影响**：CC 抖音延迟 ~1 分钟（08:33:05 失败 → 08:34:17 成功）；SC/CC 视频号本就因 300333 真失效缺失（另案，待扫码补）。
- **已闭环**：dy 告警 → 重试成功 → 后台无重复确认 → 根因修复 → 回归测试。
- **待办（非阻塞）**：
  1. `state/incidents/2026-12-18-0830-degrade-300333.md` §二.3 原写「CC dy 首试 ego 瞬时失败」，建议按本文件改为「并发 precheck 全量清场」；已在本文件留权威记录。
  2. 发布班/值班 09:05 复核：若 sph 已扫成，补 slot1/slot2 的 sph 后 `verify`/`audit`/中台 platforms 收口（`sph-missing.md` 由 d9f5cae4 / ac32c7ab 分工登账）。
  3. 其他调用方或会话如再写 `ego_spaces.py --close`：优先带 `--prefix`；全局 `--close` 现已自动保护在飞前缀，但 `--keep sph-login-qr` 仍须显式带。
- **告警留痕**：`state/alerts.log` 08:33:05 为原始告警；本会话追加闭环行并发送 1 封更正（dy 已成功，当前只缺视频号），不重复发「缺视频号」告警。更正告警原传 `--level normal`，因正文含「扫码」被 `alert.py` 的 `URGENT_WORDS` 自动升为 `urgent` 发出（`alerts.log` 08:50:32 记 urgent；IM=ok/MAIL=ok），内容与结论不变。

## 6. 附：原始证据摘录

```
# logs/publish-20261218-0830-slots12.log
FANOUT dy 20261217-insight-cc-hotpot
FANOUT_FAIL dy 20261217-insight-cc-hotpot
... "message":"Task space does not exist. Create a new task space, or list the task spaces to reuse an existing one.","elapsed_sec":14}
[4s] file set / [6s] editor ready / [9s] filled {...} / [9s] upload 1.2MB/1.4MB / [13s] upload complete
DY_RESULT:{"ok":false,"stage":"submit","error":"EXCEPTION","message":"Task space does not exist..."}
[289 "dy-pub-mxsqdaud" closed]

# session-d9f5cae4（视频号登录告警轮）
08:32:48 CALL bash: python3 scripts/preflight_sph.py; echo PREFLIGHT_RC=$?; python3 scripts/sph_api_precheck.py 2>&1 | tail -5; ...
08:33:04 RESULT: LOGIN_REQUIRED ... PREFLIGHT_RC=2 / API_FAIL AUTH_FAIL 300333 ... FANOUT dy 20261217-insight-cc-hotpot

# state/publish-ledger.json
20261217-insight-cc-hotpot|2026-12-18|douyin = success @2026-12-18T08:34:17
```
