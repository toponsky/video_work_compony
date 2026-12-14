# 代码审查：`scripts/sph_delete_post.py`（2026-12-14 09:30）

> 背景：12-14 08:58 为删 slot1 重复条新建此脚本（能力=**删除线上视频号内容**）。
> 本次使用合规（createTime 定位 + desc 前缀 + dry-run + 删前后列表护栏），但**脚本本身未经审查**。
> 结论：**有条件通过（本次已用过的功能不受影响）；未补充下列 5 项前，禁止再用于线上删除。**

## 一、已具备的护栏（认可）

| 护栏 | 实现 | 评价 |
|---|---|---|
| 默认 dry-run | `--yes` 才真删，`cfg.dry = not a.yes` | ✅ 正确默认 |
| 目标定位 | `--create-time` 必填，从 `post_list` 找 | ✅ 比 objectId 好核对 |
| 内容前缀校验 | `--desc-prefix` 不匹配 → `DESC_PREFIX_MISMATCH` 中止 | ✅ |
| 前后对照 | 删前/删后各拉一次 `post_list`，报 `afterCount/afterHasTarget` | ✅ 可审计 |
| 接口来源 | 来自后台 bundle（`/post/post_delete`），非猜测 | ✅ |
| 空间清理 | `completeTaskSpace(keep:false)` | ✅ 符合 ego 纪律 |

## 二、必须补的 5 项（缺一不得再上线使用）

1. **`--reason` 必填**（字符串，如「12-14 slot1 双发去重」）——没有理由的删除不允许执行
2. **审计留痕落盘**：每次执行（含 dry-run）写 `state/audit/sph-delete-YYYYMMDD.log`，一行 JSON（时间/操作人会话/reason/createTime/objectId/dry/结果）
3. **重复性校验前置**：删除前必须确认「同 `desc` 前缀在同一批次里存在 ≥2 条」；**若目标唯一 → 拒绝（`NOT_A_DUPLICATE`）**
   - 理由：本脚本唯一合法用途是「删重复」，删唯一那条等于删内容
4. **单次单条 + 频率闸**：一次调用只删 1 条；同一 `--desc-prefix` 24h 内最多删 2 条，超限拒绝
5. **二次确认**：`--yes` 还需 `--confirm-object-id <id>`，且必须等于脚本自己查到的 `objectId`（防 createTime 复用时删错）

## 三、限定用途（写进脚本 docstring + 本文件）

- **唯一合法用途**：发布后发现**同一条内容被重复发布**，删除多余副本
- **禁止**：
  - 删除原创内容、下架任何"觉得不好"的片子（下架 = Owner 级）
  - 用于规避发布失败（发布失败应修链路，不是删痕迹）
  - 在 `publish_all` / `publish_platform` 里被自动调用（**不许脚本互调**）
- **执行人**：仅有后台权限的会话；**需主管或 CFO 口头批准**，并在审计里写批准人

## 四、连带：3 项发布链缺陷（同期立项，12-16 18:00 前）

| # | 缺陷 | 修法 | 补丁 |
|---|---|---|---|
| 1 | `publish_sph_api.py` 单分片 >20MB 必失败（PART_FAIL 404 / X-Errno −5202037） | 默认分片：≥10MB 起分，单片 ≤10MB | `state/patches/2026-12-14-publish_sph_api-chunked.diff` 待审 |
| 2 | `publish_platform.py` `short_title = title[:16]` 未清洗「、，。；」等 | 字符清洗 + 支持 `queue.short` | 待写 |
| 3 | `publish_all.detect_reason` 含 "title" 一律判 `TITLE`（假因，误导约 15 分钟） | 精确匹配错误码 | 待写 |

## 五、发布链规则改造（12-16 前入链）

- `slots_locked_at`：08:00 写锁（时间戳 + slot 清单）；之后变更须队列 + `session_send` 双改；开跑不一致 → 停并报值班
- 补发单锁：同 slug+平台单 owner；发前查 `state/publish-ledger.json` + 跑 `gate_align.py`（0 FAIL）
- 08:00 发布班-生产班 slot 变更互确认
