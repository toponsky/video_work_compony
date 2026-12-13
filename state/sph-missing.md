# 视频号缺档账 · 单页（CFO 2026-12-13 20:16 要求：一页能答「还缺几条」）

> 口径：只记「已发 dy/xhs 但缺视频号」的条目。**每条补上后划掉并写时间戳。**
> 原因码：`300342` = 视频号登录失效（扫码可恢复）。

## 待补（未补）

| 日期 | 队列槽 | slug | 标题 | 已发平台 | 缺 | 原因码 | 记录时间 |
|---|---|---|---|---|---|---|---|
| 2026-12-13 | slot4 | `20261213-c17-proof` | 先给我开个证明 | douyin 18:01:08 / xhs 18:01:37 | **sph** | 300342 | 2026-12-13T18:04 |
| 2026-12-13 | slot5 | `20261213-dance-rabbit-mei-v10` | 我一蹦就够妖娆吧 | douyin 18:02:34 / xhs 18:03:02 | **sph** | 300342 | 2026-12-13T18:04 |

**合计待补：2 条（2 个平台次）**

## 已补（划掉留痕）

| 日期 | slug | 补发时间 | 补发后 platforms | 复核 |
|---|---|---|---|---|
| — | — | — | — | — |

## 补发规程（不许跳步）

1. 先 `GET /api/company` 拿当前 `platforms`
2. **merge** 成 `{sph} ∪ 已有`，**不要 upsert 覆盖**（`publish_sph_api.py` 会覆盖、`record_publish` SKIP_DUP 不补列）
3. `python3 scripts/publish_all.py --slot <N> --platforms sph`
4. 补完 `GET` 复核三家齐，再在此表「已补」区划一条
5. 队列条目 `published_partial` → `published`

## 复检节奏

- **2026-12-14 07:00** 首次复检（`python3 scripts/preflight_sph.py`）
- 恢复 → 立刻补 2 条
- 08:30 前未恢复 → 当日发布走 `degrade_on_sph_fail`（自动降级 dy+xhs + `published_partial`），这两条继续挂
