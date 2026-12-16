# 鸣总待办/待裁定 · 2026-12-14 11:58

> 只列**当前**真需要鸣总（Owner）出手的；已裁过的另列在 §二，别重复报。
> 依据：`state/decisions.md`、`state/audit/2026-12-14-sph-gap-36.md`、`state/audit/2026-12-13-kettle-duplicate-publish.md`、`content/output/talkhead-trial-60s/audio-ab/AB-REPORT.md`、`research/rd/ep-zhai-dou-ep1/REPORT.md`

## 一、要鸣总决定的（4 件）

| # | 事项 | 证据 / 文件 | 建议 | 不来会怎样 |
|---|---|---|---|---|
| 1 | **口播音源 A vs C**（听两版 60s） | A：`content/output/talkhead-trial-60s/audio-ab/final-A-16.mp4`；C：`.../final-C-lim2.mp4`；报告 `AB-REPORT.md`。medium ASR 仅剩 1 处差异（段2「19.6%」A 错 C 对）；ratio C 好 2.08dB | **选 C**（D-20261214-19 已按 C + limiter PASS）；C 仍嫌不清爽 → 走 IndexTTS 换引擎 | 口播/数字人线音源悬着，长口播不能定稿；CFO 已先按 C 试行 |
| 2 | **宅斗 3D 漫剧：看片定续/停** | ep1：`research/rd/ep-zhai-dou-ep1/manju-zhai-dou-ep1.mp4`（87.5s）；ep2：`research/rd/ep-zhai-dou-ep2/manju-zhai-dou-ep2.mp4`；ep3 已暂停（`research/rd/ep-zhai-dou-ep3/` 22:38 停）；`reviews/2026-12-14-demand-audit.md`：无外部证据、转 test_only、暂停第 3 集 | 看 ep1 后拍：**续**（按 test_only 每周 ≤2 限流）/ **停**（ep3 不做） | 不拍 = ep3 继续停，只按 test_only 限流；卡时继续空着（R&D 17:00–23:10 无活） |
| 3 | **视频号 3 条重复：手动下架（30 秒/条）或授权别人做** | 见 `state/audit/2026-12-14-sph-gap-36.md` §③/§⑧ + `state/audit/2026-12-15-sph-gap-3.md` + `state/audit/2026-12-16-sph-gap-3.md`；**读数更新 12-16 05:10**（05:11 告警仍为同 3 条、无新增）：① 水壶 12-13 08:34:53 `15075594361115185171`（read 381）删，留 08:34:49 的 `15075594330454691859`（read 262）；②《先给我开个证明》12-13 23:08:56 `15076034290240327729`（read 2018）删，留 22:03:17 的 `15076001245372223505`（read 1010）；③《我一蹦就够妖娆吧》12-13 23:10:06 `15076034873367924785`（read 502）删，留 22:05:07 的 `15076002164490637323`（read 429） | 你回来在视频号后台/APP 删（每组删阅读数高的那条、留低的）；或**回一句「删」授权会话**按 `scripts/sph_delete_post.py` 删——5 项护栏 + 旧帖分页已补齐（12-15，19 单测 + 3 条 dry-run 验证，未真删；`state/reviews/2026-12-14-sph-delete-post-review.md`） | 重复条继续挂着（已合并记账、排除计分，见 `state/ledger-exclude.md`）；平台判重风险；**未删前 05:10/21:50 采集每次仍会报同 3 条**（想只报新增需你点头改告警白名单） |
| 4 | **《戴草帽的猫猫吃得好认真》（12-05 04:10，read 207）是不是本账号物料？** | `sph-gap-36` §⑥-4：中台无登记，不在 7 天窗口 | 一句「是/不是」；不是就加白名单 | 全量对账继续带这条噪点，不影响计分 |

## 二、已裁定 / 不用再拍的（免重复）

- **MV 频率**：鸣总 12-13 晚已定「放弃 MV 线」（`D-20261213-37`：停排产/停渲/停发）。→ standup §七-1 那条是过期的。
- **新闻线频率**：已定 `weekdays_only`（`D-20261213-17b`）；新结构 3 条（12-14/15/16）12-16 跑完再评，现在不用拍。
- **12-15 白鞋单**：标 test_only、不换题（`D-20261214-20`）。
- **假期口径**：月度上限暂停、硬顶=平台余额（`D-20261213-09`）；12-15 起只走飞书、只报异常。
- **12-13 图片错账**：¥5.76 → ¥2.88 已落；本月现金三套数（611.98 / 547.55 / ≈650.6）由财务重出表（CFO 侧，不需鸣总）。
- **3 条待办类**（slot3–5 签核、448–453 void、LinSeek 接 balances）实际已完成（见 `state/standups/2026-12-14-gaps.md`）。

## 三、不用鸣总出手、但要知道的

- 今日 12:30 slot3 `c20-quitsmoke`、18:00 slot4 `c18-rain` + slot5 `dance-v13`：已签核、定时发。
- 视频号登录今早又掉过一次，已恢复；`300342` 仍是唯一会卡发布的单点（只能人工扫码）。
- 开发部 standup「缺席」是误判（10:15:38 已答 5 项、发错会话）：`state/audit/2026-12-14-dev-standup-absent-rootcause.md`。
