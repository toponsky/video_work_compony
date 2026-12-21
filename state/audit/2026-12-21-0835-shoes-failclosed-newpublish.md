# 12-21 08:30 鞋（slot2）fail-closed 误伤新发布 → RC=6 跳过 dy/xhs（P1 复盘）

> 2026-12-21 08:38 UTC｜发布班 8ae86b4b｜关联：`scripts/publish_sph_api.py` e36b976→**425e8b0**、`scripts/daily_publish.py` `verify_publish_fields`、`state/audit/2026-12-20-2355-publish-sph-union-regression.md`（同族）

## 一、时间线（UTC）
- 08:30:02 `daily_publish.py --slots 1,2`：slot1 `NO_ITEM`（空槽报备）；slot2 `20261221-comedy-shoes` 进入 API 直发。
- **08:31:17** `publish_sph_api` API 成功：`OK_API`、`PI ok`、**clipKey `15081390509143821524`**（VERIFIED objectId `export/UzFfBgAAxMGTPBUtci3AkszT4DCapABH06AmeSRKyoHspLDJlw`）；但随后打印 **`QUEUE_PARTIAL 20261221-comedy-shoes`** + `{"ok": true, ...}`。
- 08:31:21 `daily_publish` 打印 `PUBLISH_FIELDS_MISSING 20261221-comedy-shoes（渠道/版本未落库，已试 sync_versions 仍缺）` → **RC=6**；**dy/xhs fanout 未执行**。
- 当时态：queue slot2 `published_partial` @08:31:17（`last_error=union 未核（Pi platforms 缺预期），待核/补`）；Pi id113 `published_partial ['sph']`；ledger 仅 `channels success`；**无告警邮件**（08:3x 无 alert）。
- **08:32:29–08:33:31** 发布班补 `publish_all --slot 2 --day 2026-12-21 --platforms dy,xhs`：dy 08:33:06 OK / xhs 08:33:30 OK（只补缺、不重发 sph；ledger 去重）。
- **08:34** PATCH Pi id113 → `status=published, platforms=[sph,douyin,xhs]`；queue slot2 → `published`、清 `last_error`、note 补更正。
- 08:34–08:36 `verify --day 2026-12-21 --no-email` = **已发布 1 / 未齐 0 / ALL_OK**；`audit` = **后台 1 = 中台 1 / 配对 1 / 重复 0**；collect 补采（见 §五）。

## 二、根因（P1）
1. **fail-closed 作用域过宽**（`e36b976`，12-20 23:52）：`_unioned` 仅在「查到原行」时置 True；**新 slug 在 Pi 无原行（GET 200 但 `items` 无匹配）→ 被当成「读不到原行」→ `status=published_partial` + `QUEUE_PARTIAL` + `last_error`**。这只对「补 sph（已有 dy/xhs、应 union）」合理，对「新发布」是误判。
2. `daily_publish.verify_publish_fields` 要求 Pi row `status=="published"`（+ publish_method/versions_json）→ 见 partial 即 `missing` → **exit 6**，且中断在 fanout 之前 → dy/xhs 未发（部分发布）。
3. 12-20 桩测只覆盖了「已有原行 union / GET 失败 / POST 后缺平台 / 全量兜底」，**漏了「新 slug（GET 成功无原行）」用例** → 回归未被桩测拦住。

## 三、修复（开发部 `425e8b0`，08:33）
- **union 查询 GET 成功即 `_unioned=True`**（**无原行 = 新发布 → status=published、platforms=['sph']**）；**仅 GET 异常/读失败才 fail-closed partial**；row 存在但缺平台 → 自检 `PLATFORMS_LOST` + PATCH union 不变。
- 发布班补桩测 **E（新 slug）**：`payload` → POST `status=published`、`platforms=['sph']`；queue=`published` 无 `last_error`；无 `QUEUE_PARTIAL`/`PLATFORMS_LOST`/无 PATCH。**全套 `scripts/tests/test_publish_sph_union.py` = 23/23 PASS**（A union / B GET 500→partial+queue partial / C 自检 PATCH / D 全量兜底 / E 新 slug）。

## 四、即时处置与结果
- 只补缺：`publish_all --slot 2 --day 2026-12-21 --platforms dy,xhs`（dy 08:33:06、xhs 08:33:30）；**未重发 sph**（ledger `channels` 08:31:17 唯一）。
- Pi id113：`published` `[sph,douyin,xhs]`（08:34 PATCH）；queue slot2：`published` @08:31:17、`last_error` 清空、note 记补全与根因。
- verify = **已发布 1 / 未齐 0 / ALL_OK**；audit = **1=1 / 配对 1 / 重复 0**；collect 08:4x（见 §五）。
- 08:31–08:34 期间无告警邮件（未触发登录/缺视频号类）；仅本班人工发现 + 开发部 hotfix 同步。

## 五、教训 / 后续（P1 复盘项）
1. **fail-closed 必须按场景分**：`补发（有已发平台）` vs `新发布（无原行）`；只有「GET 失败/读不到原行且预期有旧平台」才 partial；新发布正常 `published`。
2. **桩测矩阵补「新 slug」**：已有行 union、GET 失败、POST 后缺平台、全量兜底、**新 slug** 五态缺一不可（本次即漏第 5 态）。
3. **partial 之后不可只信 RC**：`daily_publish` 在 `verify_publish_fields` missing 时 **exit 6 且跳过 fanout** → 出现「sph 成功但 dy/xhs 未发」的中间态；建议（非阻塞）fields missing 时仍继续 fanout dy/xhs 并告警（或先 fanout 后校验），避免半发；发布班应按「ledger 三平台逐项核」兜底（本班 08:31 即发现并补）。
4. **12:30 c24-quilt / 18:00 [c23-sausage + purelife]** 用新代码 `425e8b0` 直接发（新 slug → published），无需分步；发布班仍按 08:15/17:50 预核 + 发后 verify/audit。
5. 复盘：记 **P1**（e36b976 fail-closed 误伤新 slug；12-20 桩测漏「新 slug」用例）。
