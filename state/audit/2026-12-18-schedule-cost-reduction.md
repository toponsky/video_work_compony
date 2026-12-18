# 减会话/降本清单（2026-12-18 19:00，开发部；CFO D-20261218-12①②）

## 现状（schedule.json 实查 19:04）
- **active 54 条**：target=new **26**、target=session **28**
- 我名下（target=session，9bed8730）：12h 快照 2 条（20:35/00:35、06:10）、开发部例会、夜巡 23:35/04:10

## 一、纯脚本 target=new → launchd/cron 直跑（不建会话；脚本自落文件/告警）
| # | 任务 | 命令 | 现频次 | 改为 | 备注 |
|---|---|---|---|---|---|
| 1 | ComfyUI+ASR 存活 | `scripts/comfy_probe.py` | 4h(6/日) | **4h(6/日)** | 已 4h（D-01） |
| 2 | ego 清扫 | `scripts/ego_sweep.py` | 8/日 | **4/日**（10/16/20/22 各 1） | 内存安全优先 |
| 3 | 三平台保活 | `scripts/platform_keepalive.py` | 4h(6/日) | **3/日**（08/14/20） | 与发布对齐 |
| 4 | 三平台齐发核对 | `scripts/verify_platforms.py` | 3/日 | **2/日**（12:40/18:40） | 08:30 由发布后核（已有） |
| 5 | 视频号登录双检 | `preflight_sph.py`（20:00+21:40 合 1） | 2/日 | **1/日**（21:40） | `--keep sph-login-qr` |
| 6 | 发布前登录自检 | `preflight_sph.py`（12:00+17:30 合 1） | 2/日 | **1/日**（17:30） | 08:00 保 session |
| 7 | 后台条数核对 | `audit_backend_count.py`（05:25+21:55 合 1） | 2/日 | **1/日**（21:55） | |
| 8 | LinSeek 4 项 | `linseek_watch/cost_sync/recon.py` | 4/日 | **2/日**（23:58 快照+入账、00:05 对账） | 00:02/23:55 并入 |
| 9 | 视频号明细采集 | `collect_retry.py` | 1/日 | 1/日 | 05:10 |
| 10 | 三平台粉丝采集 | `collect_platform_fans.py` | 1/日 | 1/日 | 05:20 |
| 11 | 视频号补采 | `collect_retry.py` | 2/日 | **1/日**（21:50） | 发布后补采并入 |
| 12 | GPU 交接打点 | `gpu_handover.py` | 5/日 | **0（移入建队/夜班脚本内）** | 转给「建队列/夜班」脚本里跑 |
| 13 | 热榜新鲜度 | `check_pulse_fresh.py` | 1/日 | 1/日 | 08:05 与成片页合并 1 次 launchd |
| 14 | 成片页刷新 | `daily_gallery.py` | 1/日 | 1/日（同上合并） | |
| 15 | 队列预检 | `daily_publish.py --precheck` | 1/日 | 1/日 | 17:50 |
| 16 | L1 RSS 门复核 | `alert.py`/RSS | 临时 1 次 | 临时 | 今晚用 |
| 17 | DSH 22:05 核验 | `preflight_sph.py` | 临时 1 次 | 临时 | 今晚用 |
| 18 | 22:00 复盘 | `sync_company.py` 等 | 1/日 | **并入 21:30 日报（LLM 1 条）** | 市场部 21:00 前给三行 |
| 19 | 阶段审计 | 脚本 | 1/日 | 1/日 | 由 launchd 跑 |
| 20 | 视频号补采（发布后刷数） | `collect_video_stats.sh` | 1/日 | **并入 21:50** | |
→ 以上 20 项 → **launchd 直跑**（不建会话）；new 由 26 条 → 仅剩「建队列 22:30」「视频生产 23:30」（+ 临时）。

## 二、LLM 降频
- **All Hands**：每日 → **周二/周五**（12-19/20 停）— CFO 改
- **开发部例会** 05:40：**已改 Mon/Wed/Fri**（`schedule-645793cd` rrule，19:05；12-19/20 停）
- **夜巡 23:35 + 04:10 → 1 次（23:35）**：**04:10 已 paused**（`schedule-b98ec384`，19:05）
- **12h 判点**：保留 20:35/00:35/06:10（我 2 条快照 this_session）
- 22:00 复盘 → 并入 21:30 日报

## 三、目标与预估
- target=new：**26 → ≤2**（建队 22:30 + 夜班 23:30）；每日 new fires：**40 → ≤3**
- target=session：**28 → ≤14**（例会 3/周、All Hands 2/周、12h 2 条、发布 3 条、21:30 日报、建队 1、夜班 1、今晚生产单 1、备份 1、余额看门狗 1、发布前 08:00 1）
- 总 fires/日：**≈76 → ≤30**

## 四、ETA（owner）
- **今晚 20:00**：本清单（已交）
- **19:05 已落**：我名下例会 rrule（Mon/Wed/Fri）、04:10 夜巡 paused（立即生效）
- **20:30 前**：我写 launchd plist 生成器（`scripts/gen_launchd_plists.py`，读本清单 → ~/.dsh/... 由 IT 装）→ 交 IT
- **12-19 12:00 前**：IT 安装 launchd（20 项）；值班/CFO 按本清单删/暂停对应 schedule 条目；我复核 fires 数
- **19:30 前**：我写短 handoff（≤3KB）轮换（见 `state/handoff-2026-12-18-rd.md`）

## 五、launchd plist（19:10 提前完成）
- 生成器：`scripts/gen_launchd_plists.py`；产物：`infra/launchd/ai.videofanpai.rd.*.plist` **16 个**（comfy-probe 4h/ego-sweep 4 次/keepalive 3 次/verify-platforms 2 次/sph-preflight 21:40+17:30/backend-count/linseek 2 采集 3/热榜 08:05/成片页 08:05/预检 17:50/阶段审计 10:05）
- 装法（**不自动装**）：`launchctl bootout gui/$(id -u)/<label>` 先卸旧 → `launchctl bootstrap gui/$(id -u) <plist>`；日志 `~/.dsh/logs/launchd-*.log`
- 交 IT：**12-19 12:00 前**装 16 个 → 值班/CFO 删/暂停 schedule 对应 20 项中的 16 项（剩 建队/夜班/报告类由 LLM 保留）
- commit：`a099394`

## 六、落地结果（20:22 IT）
- **26 个 launchd job / 31 DSH paused**；新 label：gpu-handover、collect-sph-1530、gallery-archive-1630、budget-deepseek；08:15 发布班预核并入 preflight-0800（sph_api_precheck + precheck + gate_align --queue 当天）；补采/归档/财务/预检/NAS 已 pause
- **终态 active：new 3 / session 17；fires/日 new 3 / session 18**（目标 ≤8 / ≤18 / 总 ≤30 达成）
- 12-19 上午 agent fires 只剩：06:10 12h 快照 / 08:00 ComfyUI 新闻日报 / 08:30 发布 3 条
- **PATH 坑**：launchd 环境无 `~/.local/bin` → ego-sweep 20:15 失败；IT 已补 PATH 重装 26 个 plist（20:18 复跑 OK）。**以后写 launchd 必带 PATH**
- All Hands 未动（rrule Tue/Fri，下次 12-22）；GPU 打点 05:00 组 DSH 已 pause + launchd gpu-handover 上线
