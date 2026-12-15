# 2026-12-15 · xhs 发布失败根因：标题 22/20 超限 → 自动适配 + 前置拦截

> 告警：08:33:00 urgent《xhs 发布失败（三平台齐发）》`20261215-news-gas` `PUBLISH_CLICK_FAILED`
> 处理会话：lead IM `session-26e633ab`（小红书发布点击失败排查，只读排查/根因实测/publisher 防复发；**未发任何笔记**）
> 关联：`state/audit/2026-12-15-0830-degrade-and-backfill.md`（08:30 批降级现场）、`company/08-daily-ops.md` §2/§11、`state/decisions.md` **D-20261215-09**。

## 一、结论（一句话）

不是点击坐标、不是登录态、不是页面改版：**标题 22 字超过小红书 20 字上限**。超限时点「发布」只弹 toast「标题最多输入20字哦~」、不提交；旧发布器盲等 15s×3 后把它误报成 `PUBLISH_CLICK_FAILED`。改用 ≤20 的标题后 08:37:58 一次成功，**无重复笔记**。

## 二、事实与时间线（实查）

| 时间 (UTC) | 事件 | 证据 |
|---|---|---|
| 08:31:56 | slot1 `20261215-news-gas` xhs 提交失败（第 1 次，原题 22/20） | `logs/publish-20261215-0830-slots12.log`：`filled 25 142` → `click 955 922`(17s) / `940 922`(33s) / `971 922`(48s) → `PUBLISH_CLICK_FAILED`；截图 xhs-flow `state/shots/no-click.png`（标题右侧 **22 / 20 红**） |
| 08:33:00 | ledger 记 xhs failed；告警邮件/飞书发出 | `state/publish-ledger.json`、`state/alerts.log` |
| 08:36:09 | 8ae86b4b 用**原题**重试（第 2 次） | 其 session 工具调用 + `publish_platform.py xhs --file …/final.mp4 --title "…7,438 度，十年最低"` |
| 08:37:15 | 第 2 次同样失败 | ledger `PUBLISH_CLICK_FAILED`；xhs-flow `no-click.png` 再次 22/20 红 |
| 08:37:35 | 8ae86b4b 换短题「你家一年烧多少气？中位数7,438度」（16/20）重试（第 3 次） | 其 session 工具调用 |
| 08:37:58 | **成功** | ledger `…|xhs = success`；`state/publish-channels.log` xhs success；中台 row id=88 platforms=[douyin,xhs] |
| 08:39–08:46 | 本会话实测口径、查 manager | 见 §三 |

**无重复**：xhs note-manager（08:40 本会话实查）只有 1 条「你家一年烧多少气？中位数7,438度」（审核中，页面时间 2026/12/15 16:37 北京时间 = 08:37Z）；08:31/08:36 两次失败点击**没有产生任何笔记**。

## 三、根因实测（creator.rednote.com 发布页，真实视频上传，只填不发）

用已发布的 `content/output/pub/20261215-news-gas.mp4` 在独立探针 space 上传，逐条读标题计数（探针 space 已关）：

| 标题 | 原始长度 | 页面计数 | 结果 |
|---|---|---|---|
| 你家一年烧多少气？中位数 7,438 度，十年最低 | 25 | **22 / 20（红）** | 点「发布」弹 toast「标题最多输入20字哦~」，URL 不变、不提交 |
| 你家一年烧多少气？中位数7,438度 | 18 | 16 / 20 | 8ae86b4b 用它发出（16/20） |
| 你家一年烧多少气？中位数7438度，十年最低 | 22 | **20 / 20（灰）** | 合法（上限含 20） |
| abcde | 5 | 3 / 20 | ASCII 0.5/字，2.5 向上取整 |
| 🐰 / 🐰×5 | 2/10（UTF-16） | 2 / 10 | emoji 每码元记 1（=2） |
| 20 个中文 / 21 个中文 | 20/21 | 20 / 20 灰、21 / 20 红 | 20 合法、21 超限 |

**口径**：按 UTF-16 码元，中文/全角 1、ASCII（英文/数字/空格/半角标点）0.5、emoji 每码元 1，**向上取整**；**上限 20（含）**。超限时只弹 toast、不提交，页面无其它错误提示。

**旧脚本三处盲点**：① 不校验标题；② 点击后只等 URL/`submit-loading`，不读 toast；③ 15s×3 后只报 `PUBLISH_CLICK_FAILED`（把表单校验拒绝伪装成点击失败，误导排查约 10 分钟，期间又用原题重试失败 1 次）。

## 四、修复（本会话；只改下列文件）

| 文件 | 改动 |
|---|---|
| `scripts/xhs_title.py`（新） | `units()`（实测口径计数）、`fit_title()`（≤20 自动适配：去空格/千分位 → 按标点丢尾句 → 截断且不拆数字）、内置自测 |
| `scripts/publish_platform.py` | xhs 分支自动 `fit_title`；打印 `XHS_TITLE_FIT 22/20 -> 20/20：原题 -> 适配题`；原/适配题写 `xhs-flow/state/xhs-title-adapt.log`；job 与 `record_publish --title` 均用适配题 |
| `scripts/vendor/xhs_publish.js` | ① 填表前校验：超限直接 `TITLE_TOO_LONG`（含 `title_units/title_limit/hint`），不再走到瞎点；② 点击后抓 toast/错误行，识别「标题最多输入…」→ `TITLE_TOO_LONG`；③ 失败结果带 `feedback`，`PUBLISH_CLICK_FAILED` 不再是黑盒 |
| `company/08-daily-ops.md` | §2 小红书条 + §11 写明 20 字口径、自动适配与留痕 |

**适配策略**：已合规标题**原样不动**（只去首尾空白）；超限时按信息损失从小到大：去空格/数字千分位逗号（如 `7,438`→`7438`，零信息损失）→ 按标点丢尾部整句 → 逐字截断（不把 `7,438` 切成 `7` 或 `7,4`）。本次原标题的适配结果 =「你家一年烧多少气？中位数7438度，十年最低」（20/20，保留「十年最低」）。实际已发笔记用的是 8ae86b4b 的 16/20 短题；**不重发、不删**。

## 五、验证（不发布任何新笔记）

1. `python3 scripts/xhs_title.py` → `ALL PASS`（含实测读数、emoji、不拆数字、合规不改动）。
2. **dry-run 集成**（`publish_platform.py xhs --dry --title <长题>`，字幕同原文）：输出 `XHS_TITLE_FIT 22/20 -> 20/20`，`ready` 16s，结果 `{"ok":true,"stage":"ready","title_units":20}`；`xhs-title-adapt.log` 落行；`ready.png` 标题栏为适配题「你家一年烧多少气？中位数7438度，十年最低」。
3. **JS 前置拦截**（直接喂 22/20 长题给 `xhs_publish.js`，`dry_run=true`）：14s 返回 `{"ok":false,"stage":"fill","error":"TITLE_TOO_LONG","title_units":22,"title_limit":20,…}`，**未发生任何点击**；截图 `title-too-long.png`。
4. `python3 -m py_compile scripts/xhs_title.py scripts/publish_platform.py`、`node --check scripts/vendor/xhs_publish.js` 通过。
5. 08:40 manager 实查：仅 1 条短题笔记（审核中），无重复；08:31/08:36 失败点击无副作用。

## 六、open / 交接

- **视频号 300342 仍待扫码**（slot1/slot2 sph 缺，已由 dcc6e893/看守 72567/2ad29909 跟进，不在本文件范围）。
- 新笔记 08:37:58 发出后处于**审核中**；T+24h 数据按已发短题计入。
- 下次再遇 xhs 失败：先看 `XHS_RESULT.error`——`TITLE_TOO_LONG` 是标题超限（改标题重发即可），`PUBLISH_CLICK_FAILED` 才查坐标/页面，`feedback` 字段带页面 toast 原文。
- 队列标题仍可写长题（三平台同题）；`publish_platform.py xhs` 自动适配并留痕。若希望 xhs 用特定短题，可在队列加 `xhs_title`（后续需要再做，本次未改队列结构）。
