# 视频号缺档账 · 单页（CFO 2026-12-13 20:16 要求：一页能答「还缺几条」）

> 口径：只记「已发 dy/xhs 但缺视频号」的条目。**每条补上后划掉并写时间戳。**
> 原因码：`300342` = 视频号登录失效（扫码可恢复）。

## 待补（未补）

| 日期 | 队列槽 | slug | 标题 | 已发平台 | 缺 | 原因码 | 记录时间 |
|---|---|---|---|---|---|---|---|
| 2026-12-17 | 1 | `20261217-news-rppi` | 爱尔兰房价一年涨 4.4%：中位价 40.3 万欧元，都柏林 50 万 | dy+xhs（08:31–08:32） | 视频号 | `300342` | 2026-12-17 08:34 |
| 2026-12-17 | 2 | `20261213-insight-wrapfilm` | 保鲜膜别直接盖热菜 | dy+xhs（08:33–08:34） | 视频号 | `300342` | 2026-12-17 08:34 |

**合计待补：2 条**（均 2026-12-17 08:30 批降级发 dy+xhs；只缺视频号，待扫码恢复后补）

> 2026-12-17 09:43 状态：视频号登录 300342 仍未恢复；**看守 pid 21499**（09:13:43 起；deadline 12:15 / publish-start 09:00）在跑；当前活码 `~/.dsh/im/sph-qr-094231.png` = `content/sph-qr.png`（QR_SRC `0911dSb00ORvml2m`，sha256 `7863a4be…`，72,320B，09:42:05 出，约 09:47 到期；已飞书直投+IM 投递；**以 094231 为准，092157 及更早作废**）。扫后看守自动补 slot1+slot2 sph 并 finalize 中台；后台监控 **pid 21712** 负责补采 05:00/05:10 缺口、verify、把队列置 published 并回填本表；**12:15 前未恢复 → 12:30 c23 / 18:00 c24 按同法降级 partial**（slot5 deferred）。已修 ego_sweep lock 解析（10:15 清扫保留登录页）与看守到点文案。

## 已补（划掉留痕）

| 日期 | slug | 补发时间 | 补发后 platforms | 复核 |
|---|---|---|---|---|---|---|
| 2026-12-13 | `20261213-c17-proof` | **sph 22:03:20** | sph + douyin + xhs | ✅ 中台 `platforms` 三平台齐 |
| 2026-12-13 | `20261213-dance-rabbit-mei-v10` | **sph 22:05:10**（首次 22:03:52 ego 页面异常，重试成功） | sph + douyin + xhs | ✅ 中台 `platforms` 三平台齐 |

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


## 2026-12-17 09:10 · 交接（协调员 bc3e0bf7 → 09:00 告警轮 c5e447ba）

- 09:00 看守 93944 到点退出；**owner 已交 lead c5e447ba**（lock expires 12:15）；新看守 **19214**、补采/收尾监控 **19763**；09:05 活码（sha 7e3b518d…）09:07 飞书投鸣总。
- **我（协调员）09:00–12:15 按住**：不重载/不出码/不 publish slot1,2。
- **08:30 批实况**：slot1 RPPI dy 08:31:22/xhs 08:31:57；slot2 wrapfilm dy 08:33:23/xhs 08:33:59 → dy+xhs 4/4 ✓；缺 sph → `published_partial`（ledger 4 行；中台 2 行 platforms=['douyin','xhs']；verify PARTIAL 2；**audit_backend_count 12-17 = BACKEND_UNAVAILABLE → 后台条数未核**）。
- **扫后必做**：补 slot1+slot2 sph（先查 ledger；只补 sph）→ 中台 platforms 补 sph → `verify_platforms --day 2026-12-17` + **`audit_backend_count --day 2026-12-17` 重跑** → queue slot1/2 → published → 补采（channels + collect_retry）。
- **12:15 后**：12:30 `[c23-3shot]`、18:00 `[c24-3shot]` 未恢复同法 partial；`slots_locked_at=2026-12-17T07:57:35`。留痕：`state/audit/2026-12-17-0830-degrade-postcheck.md`。
