# 视频号重复条审计 · 2026-12-14 slot1 入籍 explainer

- 记录/负责：夜班协调员 session-bc3e0bf7 · 2026-12-14T08:55:36
- 关联：`state/incidents/2026-12-14-slot1-double-publish.md` / `D-20261214-11`

## 1. 两条同片（视频号后台 post_list 实测）

| 角色 | object_id | 创建时间 | short_title | read | 处置 |
|---|---|---|---|---|---|
| **canonical（保留）** | 15076326407874613266 | 08:49:20 | 入籍5改8：什么时候算 | 0 | 保留 |
| **重复（待删）** | 15076327807991418882 | 08:52:07 | 入籍 5 改 8：什么时候算、你 | 0 | 告警会话 session-3591f33f 删除（10:00 前回填） |

## 2. 中台现状

- 条目：`20261214-news-naturalisation-timeline`｜status=`published`｜platforms=`['sph', 'douyin', 'xhs']`
- `/api/publish?date=2026-12-14`：{"channels": {"n": 1, "ok": 1, "bad": 0, "pending": 0, "retries": 0}, "xhs": {"n": 2, "ok": 2, "bad": 0, "pending": 0, "retries": 0}, "douyin": {"n": 2, "ok": 2, "bad": 0, "pending": 0, "retries": 0}}｜total=5 ok=5 bad=0

## 3. ledger（发布台账）

- `20261214-news-naturalisation-timeline|2026-12-14|channels` = success @ 2026-12-14T08:49:39
- `20261214-news-naturalisation-timeline|2026-12-14|douyin` = success @ 2026-12-14T08:47:49
- `20261214-news-naturalisation-timeline|2026-12-14|xhs` = success @ 2026-12-14T08:48:13

## 4. 后台条数 vs 中台条数（10:00 核对回填）

- 删除前：后台同片 **2 条**（应为 2）；中台同片 **1 条**（platforms 行）
- 删除后：后台同片应 **1 条**；中台同片 **1 条** → 核 **相等**
- 回填：`<待告警会话 10:00 前删除结果 → 此处写后台条数 / 中台条数 / 是否相等 / 执行人>`

## 5. 证据

- 后台 post_list：`/tmp/sph_posts_now.json`（08:54:47 拉取，两条入籍 dur 58 read 0）
- `logs/publish-all-2026-12-14-slot1.log`｜`state/publish-channels.log` 08:41–08:49｜`state/alerts.log` 08:48:13