# 事故 · 12-14 08:30 slot1《入籍 5 改 8》发布前置校验不通过（已闭环）

> 告警：`logs/publish-all-2026-12-14-slot1.log` 08:38 GATE FAIL「qc.json 不存在」（邮件同日 08:38）
> 结论：**不是 QC 失效，是路径口径 + 两个连带问题**；已补发完成，三平台齐。

## 一、根因（三条）

1. **slug 与输出目录不一致（告警直接原因）**：queue slug=`20261214-news-naturalisation-timeline`，成片/签核实际在 `content/output/20261214-news-naturalisation/`（无 `-timeline`）。`publish_all.gate` / `daily_publish._qc_gate` 都按 `content/output/<slug>/qc.json` 取签核 → `QC_MISSING`。G5 本身有效（新闻组 2026-12-14T04:07:02 六项、fails=[]），**不需要重签**。
2. **缺 `sources.md`**（新闻 G5 清单第 1 项）：新闻组 04:07 签核时未落盘，来源清单只在交付包 §三。
3. **视频号 UI 表单短标题校验**（补发时才暴露）：`publish_platform.py` 取 `title[:16]`=「入籍 5 改 8：什么时候算、你」，含顿号「、」；表单红字提示「符号仅支持书名号/引号/冒号/加号/问号/百分号/摄氏度，逗号可用空格代替」→ UI 三次尝试全 FAIL（`RESULT sph FAIL reason=TITLE`），抖音/小红书不受影响。

## 二、时间线（2026-12-14）

| 时间 | 事件 |
|---|---|
| 08:30 | 08:30 批按旧口径只跑 slot2（grease 08:32 三平台齐）；slot1 漏 |
| 08:38 | `publish_all --slot 1` → GATE FAIL（qc.json 不存在）→ 告警邮件 |
| 08:39 | 发布班/生产会话建 `...-timeline/` shim（软链 final.mp4/qc.json/final-frames.png）→ GATE PASS |
| 08:39–08:48 | publish_all：视频号 3 次 FAIL（短标题「、」，截图 `xhs-flow/state/shots/sph-not-submitted.png`）→ GIVE_UP；抖音 08:47:49 OK、小红书 08:48:13 OK |
| 08:45 | 补 `sources.md`（发布值班代拟自交付包§三+spec.sources_first_hand，标注待新闻组复核）；720×1280 压版 `content/output/pub/20261214-news-naturalisation-timeline.mp4`（3.7MB） |
| 08:49 | `publish_sph_api.py` 直发成功（`--short "入籍5改8：什么时候算"` 清洗短标题），clipKey `15076326173269429443` |
| 08:50 | **目录正名**：shim 软链并入，真目录改名为 `content/output/20261214-news-naturalisation-timeline/`；queue.file / spec.when_prompt / qc.json 内路径同步；中台 platforms GET-merge 回三平台；`ego_sweep` 清 6 个 space |

## 三、验证（08:50–08:52）

- `publish_all --slot 1 --check-only`：**GATE PASS**
- `daily_publish --precheck`：**3 可发 / 0 坏**（slot1/2=published 跳过；slot3/4/5 就绪）
- `verify_platforms --day 2026-12-14`：已发布 2 条、三平台未齐 0 条、**ALL_OK** ✅
- ledger：channels/douyin/xhs 全 success；queue slot1 `status=published` @ `2026-12-14T08:49:34+00:00`
- 中台：`platforms=['sph','douyin','xhs']`、`status=published`
- 缓冲池：改名后无 phantom 条目（原短名目录不再被扫成「可用未发」）

## 四、纪律说明

- 08:49 视频号补发距 08:32 slot2 仅 17 分钟（<2h）：按值班经理 08:38 令「立即补发」执行，属 **08:30 批 [1,2] 同批补发**（该批设计即两条同发、批命令自带 --force），不是新增 slot；日报按「同批补发」记，不改 12:30/18:00 排期。
- G5 未重签（仍是 04:07:02 新闻组签署）；qc.json 只改了路径字段，测量值/签核字段未动。

## 五、遗留与下一步

1. **新闻组复核 `sources.md`**（现为发布值班代拟版，复核后改正本；不影响已发内容与 G5）。
2. **publish_all 短标题清洗（建议开发部）**：`publish_platform.py` sph 分支对 `title[:16]` 做字符清洗（顿号→空格/剔除）或支持 queue `short` 字段；否则同类标题下次 UI 发布仍会挂（本次绕行只用了 API）。
3. 08:30 批流程洞（队列凌晨补片、发布班指令未同步）→ 08:00 前发布班与生产班互发 slot 变更确认（值班经理已记）。
4. slot1 不进 12:30 批（已验证三平台齐；ledger 去重可防重发兜底）。

## 六、证据

- `state/incidents/2026-12-14-slot1-gate-fail.log.bak`（08:38 GATE FAIL 原始日志）
- `state/incidents/2026-12-14-slot1-publish-attempts.log.bak`（08:39–08:48 publish_all 全记录）
- 视频号表单红字校验截图：`~/Documents/deepseek-harness/default-workspace/xhs-flow/state/shots/sph-not-submitted.png`
- 成片目录：`content/output/20261214-news-naturalisation-timeline/`（final.mp4 22.9MB / qc.json / sources.md / DELIVERY.md）
