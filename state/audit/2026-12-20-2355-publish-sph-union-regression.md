# 发布班 · 12-20 sph 补发 union 回归（lf04）+ 修复桩测记录

> 2026-12-20 23:55 UTC｜发布班 8ae86b4b｜关联：`scripts/publish_sph_api.py`、`scripts/tests/test_publish_sph_union.py`、`state/incidents/2026-12-17-c24-ego-false-degrade.md`（同族 21f9a5a）、`content/queue/2026-12-20.json`

## 一、事故（12-20 23:45，lf04 补 sph）
- 操作：`publish_all.py --slot 5 --day 2026-12-20 --platforms sph`（slot5 `20261217-longform-04`；12-20 18:00 因 sph 300342 降级 published_partial，dy/xhs 已齐）。
- 现象：`publish_all` 内 `VERIFY … GAP 20261217-longform-04: 缺 抖音/小红书`；`/api/company?day=2026-12-20` 中台 id112 platforms 从 `[douyin,xhs]` 被写成 **`['sph']`**（status=published、published_at 23:45:54）。
- 即时处置：发布班 PATCH `/api/company/20261217-longform-04` platforms → `[sph,douyin,xhs]`；queue note 记录补发 clipKey `15081125761680739496` + 回归说明；verify 3/0 ALL_OK、audit 3=3/0。

## 二、根因（开发部 23:52 定位）
- `publish_sph_api.py` 里 `PI = "http://192.168.178.132:8080/api/company"`（**已含路径**），但 union 查询写成 `f"{PI}/api/company?day=…"` → 实际请求 `/api/company/api/company?day=…` **404** → 异常被 `ROW_LOOKUP_SKIP` 吞掉 → `_old` 为空 → `_plats=['sph']` → POST 覆盖原 platforms。
- 同族历史：`21f9a5a`（12-17 c23/c24 同类覆盖）当时修了 union 逻辑，但 URL 拼错一直未触发/未暴露；`record_publish` 见「已含 sph」不再 PATCH，所以覆盖无人兜底。

## 三、修复（`e36b976` + `b7b2db2`，已推）
1. `e36b976`：union 查询改 `f"{PI}?day=…"`；未命中再全量 `/api/company` 兜底；**读不到原行 → fail-closed `published_partial`**（不宣称齐）。
2. `b7b2db2`：POST 后自检——Pi platforms 缺预期平台 → 打印 `PLATFORMS_LOST` + 自动 `PATCH /api/company/<slug>` union 回预期平台。
3. 实测（开发部）：`GET …/api/company?day=2026-12-20` 命中原行、union → `['sph','douyin','xhs']` ✓。

## 四、发布班补的桩测（`scripts/tests/test_publish_sph_union.py`，**15/15 PASS**）
- 方法：本地 mock Pi（GET/POST/PATCH）+ 桩掉 ego/视频号 HTTP/ffmpeg/台账子进程，跑**真脚本临时副本**（仅替换 PI 常量）。
- 覆盖：
  - **A**：GET ?day= 返回已有 `[douyin,xhs]` → POST body `platforms=[sph,douyin,xhs]`、`status=published`；无 `PLATFORMS_LOST`/无 PATCH；queue 回写 published。
  - **B**：GET 500（读不到原行）→ fail-closed：POST `status=published_partial`、note 含「union 未核」、platforms 仅 `['sph']`（不宣称齐）。
  - **C**：POST 后 Pi 被写成 `['sph']`（模拟旧覆盖）→ 输出 `PLATFORMS_LOST` + 自动 PATCH union 回 3 平台。
  - **D**：day 查询未命中 → 全量 GET 兜底命中 → union 生效（3 平台、published）。
- 运行：`python3 scripts/tests/test_publish_sph_union.py` → `=== 15/15 PASS ===`。

## 五、复核（23:55）
- `/api/company?day=2026-12-20`：id112 `20261217-longform-04` `published` `[sph,douyin,xhs]`；blanket/id110、c26/id111 均 `published` 3 平台。
- `verify_platforms --day 2026-12-20 --no-email` = 已发布 3 / 未齐 0 / ALL_OK；`audit_backend_count --day 2026-12-20 --no-email` = 后台 3 = 中台 3 / 配对 3 / 重复 0。
- collect（23:51:10）：12-20 blanket 397 / c26 341 / lf04 0（23:45 刚补）；12-19 down 252 / c27 461 / c28 458 / lf03 189；12-17 首采 rppi 229 / wrapfilm 3146 / c23 260 / c24 220。
- 建议：后续任何「补 sph」后固定跑 `verify --no-email`（发现 GAP 缺 dy/xhs 即 PATCH union）；`publish_all` 可内置补后平台自检（同 b7b2db2 思路）。

## 六、补记（23:55 · B 场景 queue 一致性，`c7076da`）
- 发布班桩测发现：B fail-closed 时 Pi body=published_partial，但 `main` 里 queue 回写在前、无条件写 `published` → queue/Pi 不一致。
- 开发部 `c7076da`：fail-closed 时 queue 同步写 `published_partial` + `last_error="union 未核（Pi platforms 缺预期），待核/补"`（日志 `QUEUE_PARTIAL`）。
- 发布班桩测加断言 **B5 queue=published_partial / B6 last_error 含 union 未核 / B7 输出 QUEUE_PARTIAL** → **18/18 PASS**（重跑 23:55）。
