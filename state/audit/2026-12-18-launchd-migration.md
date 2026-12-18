# 迁 launchd（D-20261218-12）：IT 实施记录

## 口径
- **以 IT 28 项为准**（CFO 去重决定）；开发部 `infra/launchd/` 16 个 plist **不装**（保留作参照）。
- 不迁/留 LLM：每日发布 3（08:30/12:30/18:00）、12h 快照 2 条（20:35/00:35、06:10）、建队 22:30、夜班 23:30、21:30 日报、20:00 生产单、夜巡 23:35、12:30 复盘、例会、All Hands、会计对账、异常判断。
- 频率压缩（CFO 准）：preflight 5→3（08:00 仍 DSH；**17:30、21:40 迁 launchd**；12:00、20:00 暂停）、ego 清扫 8→4、齐发 3→2、GPU 打点 5→0（待开发部并入建队/夜班脚本后 pause，暂不迁）、LinSeek **保持 4 次**（见下）、后台条数 2→1、补采 2→1→1。
- **LinSeek 仍 4 次**（不按 4→2 压）：D-32 用 00:02 日边界快照、D-08 用 23:55 日终入账；若并成 23:58 一次会丢 00:02 边界/23:55 入账。→ launchd：23:55(日终入账 watch+cost_sync)、23:58(snap-only)、00:02(snap-only)、00:05(recon --days 2 + cost_sync --day 昨天)。
- 告警语义保留：preflight rc!=0 → `alert.py urgent`（标题/正文同原 prompt）；comfy_probe/collect/audit_backend/verify 等自告警脚本原样执行；ego_sweep/keepalive 只写日志（原行为就是回会话报告，`keepalive` 的失效由 preflight 双检报）。
- 不建 DSH 会话、不耗 LLM；每个 launchd 起来先单次验证 → 再 pause 对应 DSH task（防双跑）。

## 资产
- 执行器 `scripts/launchd_job.py`（jobs 表：命令 1:1 取原 prompt；preflight 包 urgent；追加 `state/audit/launchd-jobs.log`）。
- 生成器 `scripts/gen_it_launchd.py` → **`infra/launchd-it/ai.videostats.job.<name>.plist`（20 个）**；安装 `scripts/install_it_launchd.sh [name...]`（bootout → bootstrap → launchctl list 校验）。
- 日志：`~/.dsh/logs/launchd-it-<name>.log` / `.err.log`；汇总 `state/audit/launchd-jobs.log`。

## 第一批（19:14 装，今晚 20:30 目标提前完成；6 项≈20 次/日）
| job | 频率 | 单次验证 |
|---|---|---|
| comfy-probe | 4h（6/日） | OK：ComfyUI run=0 pend=0；ASR medium/int8/threads=24 |
| keepalive | 4h（6/日） | OK：视频号 finder=True / 抖音 OK / 小红书 OK（20s） |
| ego-sweep | 10:15/16:15/20:15/22:15（4/日） | 未单跑（20:15 首跑，日志 state/ego-sweep.log） |
| verify-platforms | 12:40/18:40（2/日） | OK：`2026-12-18 已发布 5 条，三平台未齐 0 条` |
| preflight-1730 | 17:30（1/日） | 未单跑（避免 19:xx 额外飞书；逻辑=脚本+rc!=0→urgent 同原 prompt） |
| preflight-2140 | 21:40（1/日） | 同上 |
`launchctl list` 6 个 `ai.videostats.job.*` 均在（`- 0` 无错）。

## 已 pause 的 DSH schedule（防双跑）
| 任务 | id |
|---|---|
| 存活探测 | schedule-abee7285-bd6f-4973-bc5a-f6a1008d48f3 |
| 保活心跳 | schedule-813efe2e-d9ec-4b06-abfb-5292250e7834 |
| ego 清扫 | schedule-92dcb938-e697-4e3e-aea2-b4e49f3064c0 |
| 齐发核对 | schedule-d2e42a8b-aa31-420d-a47f-9a03697726b7 |
| 视频号登录双检 20:00 | schedule-964b71c9-a3c6-4e9e-af54-88319fb6202c |
| 视频号登录双检 21:40 | schedule-7ae57a73-7d4f-4d56-967a-c321510df9d7 |
| 发布前登录自检 12:00 | schedule-0c247662-91f6-4e12-bb21-963476e0baba |
| 发布前登录自检 17:30 | schedule-d23b1888-dcef-4dcb-ae9f-b218430c7b24 |
（20:00/12:00 属频率压缩取消；08:00 自检仍 DSH session。）

## 现状计数（19:15，schedule.json active）
- active 任务：new 19 / session 29（迁前 new 26 / session 28）
- fires/日：**new 22 / session 30**（迁前 new 43 / session 36）

## 第二批（12-19 12:00 前装，已生成未装）
backend-2155、linseek-2355、linseek-2358、linseek-0002、linseek-0005、collect-0500、collect-0510、collect-2150、fans-0520、pulse-0805、gallery-0805、queue-precheck-1750（12 项纯脚本，对应暂停 12 个 DSH task：后台条数 05:25/21:55、LinSeek 4、采集 4、热榜、成片页、队列预检）；另 CFO 准的 **备份 23:00、10:05 看门狗**（已生成）+ **视频号补采 2 项**（session；脚本化待评估/需 08:45 核对保留）+ **成片页归档 00:30**（脚本待确认）；GPU 打点 5 次等开发部并入建队/夜班脚本后 pause。

## 20:05 追加：凌晨/清晨纯脚本 + LinSeek + 21:50 补采已迁（CFO 20:02 急令）
- 又装 14 个 launchd job（共 **20 个 `ai.videostats.job.*`**）：
  `collect-0500`(bash collect_video_stats.sh, 05:00)、`collect-0510`(collect_retry --days 7)、`fans-0520`、`backend-0525`、`backend-2155`、`preflight-0800`(preflight_sph + rc!=0 → alert.py urgent「视频号登录失效（08:00 自检）/300333/300342」)、`pulse-0805`、`gallery-0805`、`watchdog-1005`(api_credit_watch/budget_guard/gate_audit/linseek_watch/linseek_cost_sync)、`linseek-2355`(watch+cost_sync)、`linseek-2358 --snap-only`、`linseek-0002 --snap-only`、`linseek-0005`(recon --days 2 + cost_sync --day 昨天)、`collect-2150`(collect_retry --days 7, 21:50)。
- 又 pause 14 个 DSH schedule：05:00 采集(2519684c)、05:10 明细(ec5dd8ed)、05:20 粉丝(84f911c9)、05:25 条数(87ecf817)、21:55 条数(830b9103)、08:00 自检(4237b1fb)、08:05 热榜(e4bcd76b)、08:05 成片页(87979d6a)、10:05 看门狗(b3578b8b)、LinSeek 23:55(5484abf1)/23:58(170e498f)/00:02(0a6709e2)/00:05(40a38b0b)、21:50 补采(3762b3db)。合计已 pause **22 个**（含第一批 8 个）。
- 计数：active **new 6 / session 25**；fires/日 **new 8 / session 26**（原始 new 43/session 36）。
- 12-19 上午仍会起的 agent fires（active）：05:00/05:10/05:30 GPU 打点（new，待开发部并入建队/夜班脚本后 pause）、06:10 12h 快照（session）、08:00 ComfyUI 每日新闻日报（session）、08:15 发布班预核（session）、08:30 发布（session）、10:15 All Hands（session，**D-12 说 12-19 应停但仍 active，待 CFO/值班确认暂停**）。
- 待办（12-19 12:00 前）：`queue-precheck-1750`、`backup-2300`、`gallery-archive-0030`（脚本名待确认）；`视频号补采 2 项`（session，待 08:45 核对保留）；GPU 打点 2 任务待开发部确认后 pause；其余按 D-12。

## 20:20 追加：PATH 修复 + GPU/补采/归档/财务 + 08:15 预核并入（共 26 job，pause 31 DSH）
- **PATH 修复**：ego-sweep 20:15 首跑失败 `FileNotFoundError: ego-browser`（launchd 无 ~/.local/bin）；所有 plist 的 PATH 改为 `/Users/yimingliu/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin` 并重装 26 个；20:18 手动复跑 ego-sweep → `CLOSED 0` OK。
- 新装 3 项：`gpu-handover`（gpu_handover.py，05:00/05:10/05:30；DSH `83eedefd` 开发部已 pause）、`collect-sph-1530`（`collect_video_stats.sh channels` 15:30，补采 2→1 的封账点）、`gallery-archive-1630`（`daily_gallery.py --day <北京昨天>`，即 00:30 北京归档）、`budget-deepseek`（`budget_guard.py --deepseek-only` 12:00/20:00/21:00）。→ 合计 **26 个 launchd job**。
- `preflight-0800` 已并入 `sph_api_precheck.py` + `daily_publish.py --precheck` + `gate_align.py --queue content/queue/<今天>.json`（原 08:15 发布班预核 `1a369b35` 并入；08:00 失败仍 alert urgent）。
- 新 pause 9 个 DSH：补采 12:00(779de6f4)、封账 15:30(c294780e)、成片页归档(59af8783)、财务 DeepSeek 12:00(467af246)/20:00(6da42a18)、财务 21:00 核对(6a83e640)、08:15 发布班预核(1a369b35)、队列预检(d6052c62)、NAS 备份(51cd013e)。合计 pause **31 个**。
- 终态计数（20:22）：active **new 3 / session 17**；fires/日 **new 3 / session 18**（原 new 43/session 36）。
- **12-19 上午 agent fires（最终）**：06:10 12h 快照、08:00 ComfyUI 每日新闻日报、08:30 发布（3 条 session）；GPU 05:00 已由 launchd 跑（无 agent）；All Hands 下次 12-22（Tue/Fri 生效，12-19 不 fire）。
