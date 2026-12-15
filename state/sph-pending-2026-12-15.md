# 12-15 缺视频号 5 条待补清单（sph 300342 全天未恢复）

- 生成：2026-12-15 18:42 值班经理（db051b1d）
- 状态：12-15 5/5 已发 dy+xhs（published_partial）；**视频号 5 条全缺**；`preflight_sph` 18:20/18:40 仍 300342；看守 79681 18:20 到点退出；码 18:23 过期；下次 07:00 出码。
- **补发 owner 链（主管 18:40 改定）**：**当班值守（值班经理 db051b1d，18:37–23:30）→ 22:30/23:30 建队班接班（写本清单进 12-16 队列 note）→ 12-16 08:00 preflight 接手**。原则：补发 owner 必须是 23:30 前可被唤醒的会话（跑批会话「每日发布-第4条」已 put away 归档、session_send blocked，不能作 owner）。
- 补发步骤（扫码恢复后）：先查 ledger（防重）→ `publish_all --slot N --platforms sph`（或按 scheduler）→ `verify_platforms --day 2026-12-15` 应 5/0 → 中台 PATCH 视频号 + status back `published` → `audit_backend_count --day 2026-12-15`（publish_all 预检会覆写 audits 快照）→ 四要素留痕（sph URL/时间/证据）。
- 若 19:00–23:30 扫码成功：值班经理（当班值守）立即补 5 条；若未扫：不改状态，23:30 交建队班，12-16 08:00 preflight 接手（仍 300342 → 日报写「缺视频号 5 条」）。

| slot | slug | 标题 | sha256 | 已发 | 待补 |
|---|---|---|---|---|---|
| 1 | 20261215-news-gas | 你家一年烧多少气？中位数 7,438 度，十年最低 | 40cbcede8b99 | dy+xhs | 视频号 |
| 2 | 20261215-insight-whiteshoes | 白鞋洗完别暴晒 | （见 qc/final） | dy+xhs | 视频号 |
| 3 | 20261214-c21-snow | 一箱雪 | （见 qc/final） | dy+xhs | 视频号 |
| 4 | 20261214-c22-scale88 | 永远是八十八 | （见 qc/final） | dy+xhs | 视频号 |
| 5 | 20261215-dance-rabbit-mei-v14 | 我一转身就够妖娆吧 | 3f13539b | dy+xhs | 视频号 |

> 表内 标题/sha 以 `content/queue/2026-12-15.json` + `content/output/<slug>/qc.json` 为准；补发前先 `queue_audit` + `ledger` 核。


---

## 19:41 清零（19:32 保活误报轮 · 本会话 session-51dda8fb）

- **19:00 鸣总已扫码恢复**；看守 77695 于 19:01:39 / 19:03:06 / 19:04:37 / 19:06:31 / 19:07:58 自动补发 5 条视频号，19:08:17 `REPUBLISH_RESULT slot1..5=ok`。
- 19:12 复核 `verify_platforms` ALL_OK；19:33 preflight OK；**19:40:02 保活三平台 OK**；19:41 复核 `verify_platforms --day 2026-12-15` = 5 条三平台齐，5 条 sph 各 1 次、无缺无重。
- **本清单已清零：22:30/23:30 建队班与 12-16 08:00 preflight 均无需再补发这 5 条**（若仍按清单执行，先查 ledger/中台防重，必为 skip）。
- 19:32「平台登录失效：sph 需扫码」= 心跳读 18:40 旧保活记录的误报；未出码、无需扫码；根因修 `sph_login_recover.py mark_keepalive_ok`（commit 62af482）。

---

## 19:58 收口（值班经理）：**5 条已补发，12-15 = 5/5 三平台齐 ✓**
- 19:01–19:08 补发完成（`publish-channels.log`）：news-gas 19:01:24 / whiteshoes 19:03:06 / c21 19:04:37 / c22 19:06:30 / v14 19:07:57（api clipKey；`by=unknown` 自动/看守侧）。
- 我 19:54 核：`preflight_sph` **OK 视频号已登录**；queue slot1–5 全 **`published`**；`verify_platforms --day 2026-12-15` → **已发布 5 条，三平台未齐 0 条；ALL_OK 三平台齐**；ledger 新增 5 条 channels success。
- `audit_backend_count --day 2026-12-15`：后台 5 / 中台 5 / 配对 4 / 重复 0；**`BACKEND_ONLY` news-gas @ 19:01:24** → **中台 news-gas 条 需 PATCH（视频号 link/status 配对）** → 协调员/发布班/IT 处理（不阻塞 21:30 报「5/5 三平台齐」）。
- 21:30 报：**「12-15 5/5 三平台齐；未达 80% 实际 X%；A′ 事故（19:16 重启丢 dh05/B1 qc，已补）」**（**不写「缺视频号」**）。

## 19:10 · 已全部补回（协调员 session-bc3e0bf7 复核）

- **sph 19:05 恢复**（`preflight_sph.py` = OK 视频号已登录）；看守/补发自动完成 5 条 sph：
  - slot1 news-gas channels **19:01:40**｜slot2 whiteshoes **19:03:06**｜slot3 c21-snow **19:04:37**｜slot4 c22-scale88 **19:06:30**｜slot5 v14 **19:07:57**
- **复核（19:10）**：queue **5/5 `published`**；ledger 12-15 = **15 行**（5 条 × channels/douyin/xhs）；中台 5/5 `published`、platforms=`['sph','douyin','xhs']`；`verify_platforms --day 2026-12-15` = **已发布 5 条，三平台未齐 0 条，ALL_OK**。
- **后台条数复核（19:12，`audit_backend_count --day 2026-12-15 --no-email`）**：后台 **5** / 中台 **5** / 配对 4 / 重复 0 → **OK 后台=中台 且无重复**；`BACKEND_ONLY 1 条「你家一年烧多少气7438度」@19:01:24` = news-gas 的**视频号短标题**（中台 title=「你家一年烧多少气？中位数 7,438 度，十年最低」）→ 配对按 title 未识别短标题，**非重复非漏**（计数 5=5 已对）；建议 pairing 加 short_title 匹配（开发部）。
- **补核 12-14（协调员主责）**：19:06 跑 `audit_backend_count --day 2026-12-14` = **后台 5 / 中台 5 / 配对 5 / 重复 0 → OK**（`state/audits/2026-12-14-backend-count.json` 19:06 更新；05:33 unavailable 留档保留）。
- 结论：**12-15 五条三平台全齐，无丢档、无重复；缺视频号 5 条已闭环。**
