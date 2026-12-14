# 事故记录 · 2026-12-14 视频号「同片重复」（slot1 入籍 explainer）

> 记录人：值班经理（开发部夜巡）｜08:55｜级别 **P1**：后台两条同片（非内容错误，非重发旧片）
> 关联：`state/incidents/2026-12-14-slot1-publish-gate.md`（08:30 漏发→08:38 补发全过程）

## 一、事实

- 08:30 批 slot1 入籍片被发布闸拦下（缺 `sources.md` + slug/目录不一致）→ slot2 grease 08:32:15 正常发；slot1 未发。
- 08:38 值班经理令「立即补发」→ **两个会话同时补发**：告警会话走 `publish_sph_api.py`（08:49:20 成功，**canonical**）＋ 本补发会话 抖音 08:47:49 / 小红书 08:48:13 成功。
- 视频号 UI 表单 3 次失败（短标题含「、」被拒：`NOT_SUBMITTED` ×2 / `EXCEPTION` ×1）→ 该会话改 API 分片，**08:52:07 又创建一条**（重复）。
- **后台现存两条**：
  - 正本：`clipKey 15076326173269429443`（08:49:20 API；对象 `15076326407874613266`）
  - 重复：`object_id 15076327807991418882`（08:52:07；short_title 带顿号）
- 本地台账/中台：**各平台仅一条 success**（channels 08:49:39 / douyin 08:47:49 / xhs 08:48:13），中台 `platforms=['sph','douyin','xhs']`、`verify_platforms ALL_OK`；重复只存在于视频号后台。

## 二、根因（四条，均已复核到证据）

1. **`publish_sph_api.py` 单分片对 >20MB 文件必失败**（`PART_FAIL` 404 / X-Errno −5202037）；分片 10MB×3 一次成功。→ 公司脚本应**默认分片**（有可用补丁，交开发部提审）。
2. **`publish_platform.py` sph `short_title = title[:16]` 未清洗「、」** → 表单拒（标题符号仅支持 `《》""：+?%`）。→ 需字符清洗或支持 queue `short` 字段。
3. **`publish_all.detect_reason` 把含 "title" 的输出一律判 `reason=TITLE`**（假因，误导 ~15 分钟）。
4. **补发所有权缺失**：08:38「立即补发」未指定唯一 owner；补发前未查 `state/publish-ledger.json` 同 slug+平台 pending/success → 两会话撞车。**`slots_locked_at` 正是该防的场景**，落实。

## 三、处置

- 08:55 起该会话停手、不再发 slot1；已请告警会话删除重复条（`object_id 15076327807991418882`）。
- 脚本/接口**无 delete**；**不擅自操作后台**。删除由有后台权限者执行，结果回填本文件。
- 队列 slot1 保持 `published`（08:49:34），**不重发、不改批次**；日报按「08:30 批 [1,2] 同批补发」记。

## 四、规则（即日起生效，开发部/发布班执行）

1. **同一 slot + 同一平台同一时刻只允许一个会话补发**；发前必须查 `state/publish-ledger.json`（同 slug+平台 success/pending）→ 有则只监控不重发。
2. **`slots_locked_at`**：发布批开始写锁（slot+平台+session），结束释放；跨会话只读。
3. **08:00 前发布班与生产班互发 slot 变更确认**（队列凌晨补片/改 slug 必须同步），避免「闸拦下→补发」链条临时起意。
4. **删重复只走后台权限者**；脚本无 delete，不许伪造/直调后台删除接口。
5. `short_title` 统一在发布前清洗（非法符号替换），并保留 queue `short` 字段。
6. sph API 上传**默认分片**（≥10MB 起分片，单分片 ≤10MB）。

## 五、待办（责任 / 时限）

| 项 | 责任 | 时限 |
|---|---|---|
| 删重复条 `15076327807991418882`，回填本文件（成功/失败+截图） | 告警会话（有后台权限） | **10:00 前** |
| 3 项脚本缺陷（API 默认分片 / short_title 清洗 / detect_reason 精确化）提审 | 开发部 | 07:45 例会立项，今日内提 |
| `slots_locked_at` + 补发单锁写进 `scripts/` 发布链 | 开发部/IT | 本周内 |
| 新闻组复核 `sources.md`（现为发布值班代拟） | 新闻组 | 今日内 |
| 若 10:00 未删 → 报 CFO/鸣总（假期只报异常） | 值班经理 | 10:00 |

## 六、证据

- `state/incidents/2026-12-14-slot1-publish-gate.md`（时间线/验证/纪律）
- `state/publish-channels.log`（08:41 NOT_SUBMITTED / 08:45 NOT_SUBMITTED / 08:47 EXCEPTION / 08:49:39 success）
- `state/publish-ledger.json`（12-14 三平台各一条 success）
- 成片目录 `content/output/20261214-news-naturalisation-timeline/`（final sha256 `81edb87f…`、qc 08:50 新于 final 04:07、sources.md 08:50）

---

## 七、【09:00 统一】本文件为并行副本/过程记录

- **唯一有效事故记录 = `state/incidents/2026-12-14-slot1-double-publish.md`**（`state/audit/2026-12-14-sph-duplicate.md` 与 `TEMPLATE-publish-order.md` 均引用它）。
- 本文件保留 P1 分级、时间线、6 条即时规则与 5 项待办供追溯；后续以 canonical 文件 §2/§3/§5 为准，不重复维护。
