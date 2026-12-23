# 停旧线执行：撤 12-23 12:30 c30 + 清 12-24..27 队列（鸣总 12-23 17:41 令）

> 2026-12-23 09:50 UTC｜发布班 8ae86b4b｜依据：鸣总 2026-12-23 17:41 令（值班转办）：「我给发了那么多例子，一个也没用；非得延续现在的视频线，播放太可怜，已证明没前途」→ **从 12-23 12:30 起旧线（搞笑/生活真相/跳舞/池内旧片）不再作正选**；今天 12:30 c30 不发，改空槽报备；今天只发 18:00 slot4 lovevs；08:30 已发（新闻+加湿器）不追。**12-24 起队列只放 翻拍 +（周三）新闻 + 空槽报备**（12-24 s4 growup｜12-25 s4 相亲｜12-26 s4 gudou｜12-27 s4 cat）。

## 一、已撤/已清清单（removed）
| 日期 | 撤下槽 | slug | 类型 | 处置 |
|---|---|---|---|---|
| 12-23 | s3 | `20261223-c30-freezer`（我妈的冷冻柜） | 搞笑旧线 | **撤**；empty[3,5]；今天 12:30 不发（NO_ITEM 空槽报备）|
| 12-24 | s3 | `20261224-c31-album`（我妈的相册） | 搞笑旧线 | 撤；empty[1,2,3,5] |
| 12-25 | s2 | `20261225-insight-scarf`（围巾别跟毛衣洗） | 生活真相旧线 | 撤；empty[1,2,3,5] |
| 12-25 | s5 | `20261213-dance-rabbit-mei-v12`（我一跺就够妖娆吧） | 跳舞旧线 | 撤；empty[1,2,3,5] |
| 12-26 | s2 | `20261213-insight-washveg`（洗菜别用洗洁精） | 生活真相旧线 | 撤；empty[1,2,3,5] |
| 12-27 | s2 | `20261227-insight-handwarmer`（暖手宝别边充边用） | 生活真相旧线 | 撤；empty[1,2,3,5] |

**未动**：12-23 s1 新闻 `20261223-news-inbound-tourism` / s2 `20261223-insight-humidifier`（08:30 已发，不追）；12-23 s4 `20261223-remake-lovevs`（18:00 照发）；12-24 s4 `20261224-remake-growup`（pending）；12-25 s4 `20261225-remake-xiangqin`（pending）；12-26 s4 `20261223-remake-gudou`（ready）；12-27 s4 `20261227-remake-cat`（pending）；12-28 = 仅 s4 `20261228-remake-growup`（顺延位，已合规，未动）。

## 二、清完的样子（items / empty_slots）
| 日期 | items | empty_slots | precheck | gate |
|---|---|---|---|---|
| 12-23 | s1 published / s2 published / **s4 ready**（lovevs） | **[3,5]** | **1 可发 / 0 坏**（lovevs）| 1 OK / 0 FAIL |
| 12-24 | s4 **pending**（growup） | [1,2,3,5] | 0 可发 / 1 坏（pending 未产，非故障） | — |
| 12-25 | s4 **pending**（xiangqin） | [1,2,3,5] | 0 可发 / 1 坏（pending） | — |
| 12-26 | s4 **ready**（gudou） | [1,2,3,5] | **1 可发 / 0 坏** | — |
| 12-27 | s4 **pending**（cat） | [1,2,3,5] | 0 可发 / 0 坏 / 1 待渲（PENDING） | — |
| 12-28 | s4 pending（growup 顺延位） | [1,2,3,5] | 未动 | — |

## 三、落盘与留痕
- 备份（改前）：`content/queue/2026-12-{23,24,25,26,27}.json.bak-oldline-removed-20261223`；撤销明细：`content/queue/voided/2026-12-23-oldline-removed.json`。
- 各队列 `note` / `empty_slots_note` 追加「鸣总 12-23 17:41 令：停旧线」；`fallback_pool.note` 改为「旧线不再作正选/兜底；翻拍未 ready → 空槽报备（不硬凑、不填旧线）」；`top_updated_by=发布班 8ae86b4b`。
- 12-23 `empty_slots=[3,5]`；`schedule` 未改（`08:30:[1,2] / 12:30:[3] / 18:00:[4,5]`；空槽由 `empty_slots` 驱动跳过）。

## 四、影响与注意
1. **12-23 12:30 任务**（`schedule-48461f8f` 等）：`daily_publish --slot 3` 将输出 `NO_ITEM` → 按原约定回「无排期」；**c30 不发**。另 **12:27 左右「档期前未见发布进程」watchdog / 12:40 publish-due 类预提醒可能误报**——属预期（slot3 已撤空槽），请值班/开发部按空槽忽略（或按新规则排除 empty_slots）。
2. **18:00 批**：`--slots 4,5` → slot4 lovevs（ready）发；slot5 `NO_ITEM`（empty[3,5]）。**12-23 终态 = 3 发（s1/s2/s4）+ empty[3,5]**（s1/s2 缺 sph 待扫后补；s4 若 sph 未恢复→降级 partial）。
3. **22:30 建队（12-24 及后续）必须按新规则**：12-24..27 只放翻拍 s4（growup/相亲/gudou/cat）+（周三）新闻 + 空槽报备；**不得回填 c31/scarf/v12/washveg/handwarmer 等旧线，也不得用旧线兜底**。12-28 已是仅 s4；**12-29/30 尚无 queue 文件**（建队如需建：只放翻拍 + 12-30 周三新闻首期/周更 + 空槽）。12-30 新闻仍为周三 B 周更位。
4. 已发不追：12-23 08:30 新闻+加湿器（partial 缺 sph，仍按补 sph 清单：先 12-22 四条 → 再 12-23 s1/s2/s4 缺 sph；扫后补 sph+merge → verify/audit → collect）。
5. 相关：`state/decisions.md` 若需立 D 条目由 CFO/值班落；本文件为发布班执行留痕。

## 五、18:10 后核与跨日补发告警闭环（2026-12-23 18:12）
- **12-23 终态 = 3 发 + empty[3,5]**：s1 首期 `published` 09:17:19（clipKey 15082863277209160917）；s2 加湿器 `published` 09:18:36（clipKey 15082863892312755362）；s4 lovevs `published` 18:00:53（**clipKey 15083126784848235731**；dy 18:01:23 / xhs 18:01:46）；**c30 未发**（queue 无 s3、中台无 c30、channels 0 行）；verify `--day 2026-12-23` = **已发布 3 / 未齐 0 / ALL_OK**；ledger 12 行 success；中台 id121–123 published 3 平台。
- **12-22 = 4/0 ALL_OK**（补 sph 09:11:59–09:15:56；中台 4 条 3 平台）；audit 12-22 按新口径 = `NOTE 后台 0 < 中台 4`（跨日补发，不判 OK）。
- **18:04:28 audit urgent 告警（后台 7 vs 中台 3，后台独有 4）= 跨日补发伪差**：4 条为 12-22 补发（sph create_time 12-23 09:11–09:16）→ 后台按 create_time 归 12-23、中台按 day 归 12-22；非真不一致、无重复；已写 alerts.log 18:12 闭环行并报值班/CFO/开发部。
- 建议（已告开发部）：audit 对 `BACKEND_ONLY` 且 slug 已在中台其他 day → 标「跨日补发」不告警（当前仅修了 后台<中台 的 NOTE；后台>中台 仍告警）。

## 六、跨日补发误报修复与桩测（1a0b131，18:12）
- 开发部 `1a0b131`：`audit_backend_count` 新增 **CROSSDAY 识别**（中台 day≠今日 但 `published_at` 落今日 + 后台 `create_time` 差 ≤2h → 配一条；标题被改也能按时间配）→ CROSSDAY 不计 mismatch、不告警；alert 正文分列「后台独有 / 跨日补发(不计)」。
- 12-23 实测：后台 7 / 中台 3 / 配对 3 / 重复 0 → **4/4 CROSSDAY → `OK 后台=中台 且无重复`（rc 0，无 urgent）** ✓；12-22 仍 `NOTE 后台 0 < 中台 4`（c864bbe 保留）✓。
- 发布班补桩测 `scripts/tests/test_audit_crossday.py` = **15/15 PASS**：A 跨日 4 条（短/长标题不同）→ CROSSDAY×4+OK+无告警+rc0；B 真 BACKEND_ONLY 1 条 → 仍 urg 告警+rc2；C 跨日但时间差 5h（>2h）→ 不算 CROSSDAY→仍告警；D 后台 0 < 中台 4 → NOTE 不判 OK、无告警、rc0。
