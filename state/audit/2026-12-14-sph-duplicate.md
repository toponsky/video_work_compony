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

- 删除前：后台同片 **2 条**（08:49:20 / 08:52:07）；中台同片 **1 条**（platforms 行）
- **删除后（2026-12-14 08:58Z 实测）：后台同片 1 条 / 中台同片 1 条 / 是否相等：相等 ✅**
- 执行人：lead（IM 告警会话 session-3591f33f）｜时间：删除 2026-12-14T08:58Z（脚本执行），08:58:59Z 落审计证据并复核
- 删除方式：调后台同款接口 `POST /micro/content/cgi-bin/mmfinderassistant-bin/post/post_delete`，body `{"objectId": "export/UzFfBgAAxNaTQHsnZCL5kszT4DCaytY_xvrdvhaJ6seGzvffkA"}`
  → `errCode 0 / errMsg request successful`；工具 `scripts/sph_delete_post.py`（护栏：按 createTime 定位 + 描述前缀校验 + 默认 dry-run + 删前删后拉列表）
- 复核（删后新开 space 拉 post_list）：`n=20`，以「爱尔兰政府」开头的条目只剩 **1 条** = createTime 1797238160 (2026-12-14T08:49:20Z) / objectId `export/UzFfBgAAxMaTJGdHMy35kszT4DCaE28ohrRNwDEJG6WyrxHe_g` / short「入籍5改8：什么时候算」/ dur 58；列表首 3 条 = 入籍 08:49:20 → 油烟机 08:32:00 → 兔子 08:10:06
- 后台今日视频号条数：2 条（grease 08:32 + 入籍 08:49:20），与中台 2026-12-14 `/api/company` 2 条一致
- 证据：`state/audit/2026-12-14-sph-duplicate-after.json`

## 5. 证据

- 后台 post_list：`/tmp/sph_posts_now.json`（08:54:47 拉取，两条入籍 dur 58 read 0）
- `logs/publish-all-2026-12-14-slot1.log`｜`state/publish-channels.log` 08:41–08:49｜`state/alerts.log` 08:48:13