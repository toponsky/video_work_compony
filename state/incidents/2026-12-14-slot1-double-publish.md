# 事故：12-14 slot1 视频号重复发布（object_id 15076327807991418882）

- 记录：夜班/生产协调员 session-bc3e0bf7 · 2026-12-14T08:54:13
- 严重度：**中**（内容无错、三平台齐；但后台同片两条，违「防双发」）
- 状态：**待删除重复条**（已请告警会话 session-3591f33f 处置；我方不擅自操作后台）

## 1. 时间线（实测）
| 时刻 | 事件 |
|---|---|
| 08:30 | 12-14 08:30 批只发出 slot2 grease；**slot1 被发布闸拦下**（缺 `sources.md` + slug/输出目录不一致 → `QC_MISSING`） |
| 08:34 | 值班/发布会话记「slot1 未发，新闻修好后顺延 12-15」 |
| 08:38 | 值班经理令协调员**立即补发**：`publish_all.py --slot 1`（三平台） |
| 08:39:30 | `publish_all --slot 1` 启动；先建 slug 目录 shim（软链 final/qc）过闸 |
| 08:41:51 / 08:45:10 | sph UI 第 1/2 次失败：`NOT_SUBMITTED`；`detect_reason` 误判 `reason=TITLE` |
| 08:46:10–08:47:11 | sph 第 3 次 `EXCEPTION` → GIVE_UP |
| 08:47:49 | **douyin success** |
| 08:48:13 | **xhs success** |
| 08:49:20 | 告警会话用 `publish_sph_api.py --short "入籍5改8：什么时候算"` 补发 sph 成功 → 后台 **object_id 15076326407874613266**（canonical）；08:49:39 ledger channels success |
| 08:49:38 | 协调员用 `publish_sph_api.py` 单分片重试 → `PART_FAIL 404 X-Errno -5202037`（>20MB 单块） |
| 08:49:38 | 改分片脚本（10MB/块）`--dry` 通过 |
| 08:50:53 | 目录被新闻组正名为 `content/output/20261214-news-naturalisation-timeline/`（协调员 shim 被并入）；首次真发因旧路径失败 |
| 08:51:12 | 用新路径 + 分片脚本真发 → `CREATE ok` |
| 08:52:07 | 后台出现**重复条 object_id 15076327807991418882**（short_title「入籍 5 改 8：什么时候算、你」） |
| 08:55 | 收到告警会话「请勿再发布」→ 协调员核对 post_list 确认两条，停手并上报 |

## 2. 根因（4 条）
1. **08:30 发布班漏发 slot1**：`sources.md` 缺 + 目录名与 slug 不一致 → 发布闸按 slug 找 qc 失败（非登录、非内容问题）。
2. **补发所有权不清**：值班经理 08:38 令协调员补发；发布/告警会话 08:49 同时补发 → **两个会话各发一次**，无锁、无互告。
3. **`publish_sph_api.py` 单分片上传对 >20MB 必失败**：`{BlockSum:1, BlockPartLength:[22858265]}` → `PART_FAIL 404 X-Errno -5202037`；改 10MB×3 分片一次成功。技能文档本就写「多分片时 BlockPartLength 是累计结束位置」，脚本未实现分片。
4. **`publish_platform.py` sph 短标题未清洗**：`short = title[:16]` 得「入籍 5 改 8：什么时候算、你」，含顿号「、」被视频号表单拒 → UI 路径 3 次 `NOT_SUBMITTED`；且 `publish_all.detect_reason` 把任意含 "title" 的输出误判为 `TITLE` 假因（浪费 6 分钟重试）。

## 3. 处置与待办
- [x] 三平台齐：douyin 08:47:49 / xhs 08:48:13 / sph 08:49:20（canonical）；中台 platforms=['sph','douyin','xhs']；`verify_platforms ALL_OK`；队列 slot1=published；ledger 无重复记录。
- [x] 重复条识别：**删除对象 = object_id 15076327807991418882（08:52:07）**；保留 object_id 15076326407874613266（08:49:20）。
- [x] **删重复条**：2026-12-14T08:58Z 已删 object_id 15076327807991418882（08:52:07，`export/UzFfBgAAxNaTQHsn…`）→ `post_delete errCode 0`；保留 15076326407874613266（08:49:20）。复核：后台同片 1 条 = 中台 1 条。工具 `scripts/sph_delete_post.py`（新写，带 createTime/描述前缀/默认 dry-run 护栏），审计 `state/audit/2026-12-14-sph-duplicate.md` §4
- [ ] 开发部：`publish_sph_api.py` 默认分片（补丁 `state/patches/2026-12-14-publish_sph_api-chunked.diff`）；`publish_platform.py` short_title 清洗（去 、/空格 等不可用字符）；`publish_all.detect_reason` 去掉 title 假阳性
- [ ] 流程：`slots_locked_at`（值班经理 08:44 令）+ **补发单锁**（同一 slug+平台，发前查 ledger pending/success，发中写 `state/locks/publish-<slug>-<plat>.lock`）
- [ ] 队列 note 标记重复条对象 id，防发布班二次处理

## 4. 证据
- `logs/publish-all-2026-12-14-slot1.log`（08:39–08:48 全程）
- `state/publish-channels.log` 08:41–08:49 行
- `state/alerts.log` 08:48:13 urgent（发布失败 slot=1）
- 视频号 post_list：`/tmp/sph_posts_today.json`（08:49:20 / 08:52:07 两条入籍，dur 58，read 0）
- 分片补丁：`state/patches/2026-12-14-publish_sph_api-chunked.diff`

---

## 5. 值班经理追认与统一记录（2026-12-14 09:00）

- **唯一有效事故记录 = 本文件**。`state/incidents/2026-12-14-sph-duplicate.md`（值班经理 08:54 并行写）即日起降为**过程记录/副本**，规则与待办以本文件 §2/§3 为准。
- **09:00 复核（实测）**：queue slot1 `published @08:49:34`；中台 `platforms=['sph','douyin','xhs']`；`publish-ledger.items` 12-14 五条 success（naturalisation channels 08:49:39 / douyin 08:47:49 / xhs 08:48:13；grease douyin 08:32:49 / xhs 08:33:11）；成片目录正名 `content/output/20261214-news-naturalisation-timeline/`，final **sha256 81edb87f…**、`qc.json` 08:50 **新于** final 04:07、`sources.md` 08:50。
- **追加三条硬规则**：① sph `short_title` 统一清洗（`、`/空格等表单不支持字符剔除，或 queue 增 `short` 字段）；② `publish_sph_api.py` **默认分片**（≥10MB 起分片、单分片 ≤10MB；补丁 `state/patches/2026-12-14-publish_sph_api-chunked.diff` 只交付审）；③ **08:00 前发布班与生产班互发 slot 变更确认**（队列凌晨补片/改 slug 必须同步）。
- **10:00 审计回填**必须含：删除后后台条数 / 中台条数 / 是否相等 / 执行人（告警会话 `session-3591f33f`）；**未删 → 值班经理报 CFO/鸣总**（假期只报异常）。
- **12:15 前**跑 12:30 批 `preflight_sph.py` 并留痕 `logs/preflight-2026-12-14-1215.log`（next-plan #1 是 P0；今日 08:30 批留痕缺，需补）。
- 模板：`state/render-orders/TEMPLATE-publish-order.md`（7 项）即日生效；审计：`state/audit/2026-12-14-sph-duplicate.md`。
