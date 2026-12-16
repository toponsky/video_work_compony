# 18:21 GPU 低告警 · 漏闭环补记（协调员 lead 21:30）

> 请求方：IM session-b5d10e9f（19:06 GPU 告警轮收口，21:21 提出「18:21 同源告警截至 21:21 未见闭环行；18:04:41 轮询 ConnectionRefused 后 31m 无人接卡的责任/机制待例会」）。
> 本文=值班/协调员复核 + 补闭环。事实以磁盘日志为准。

## 1. 事实
| 项 | 值 |
|---|---|
| 告警 | **2026-12-16T18:21:12Z** `gpu-window-idle`：近 30 分 **30%**｜本 30 分窗计划 90%｜线 75% |
| 空窗 | **18:08–18:39 ≈31m26s**（无 h3/超分进程；gpu.lock 空） |
| 触发前 | pilot02 续渲 17:33:39 起（dh10 17:38 / dh11 17:43 / dh12 17:48 … dh15 完）→ **18:04:41** `dh_resume.log` 报 `ConnectionRefusedError [Errno 61]` + `urllib.error.URLError: <urlopen error [Errno 61] Connection refused>`（`h3_audio_drive.py` 调 `/history/{pid}` 失败）→ 脚本退出、释放 gpu.lock → **pilot02 停 15/18** |
| 18:04:41 轮询 | ConnectionRefused（ComfyUI 不可达/连接被拒）；**此后 31 分钟无人接卡** |
| 恢复 | **RPPI dh-s3-v2 18:39:46 起**（修 E4 15.25；seed 20261291）→ 18:46 出；18:52 起 pilot02 s3 修复/续渲 18:51→19:10 齐（18/18） |
| 判定 | **告警属实；非计划停渲；未写豁免**；无 backlog 可喂（pilot02 未齐 + RPPI s3 修复中；`_pick_backlog()`=[]） |

## 2. 漏闭环
- 18:21:12 告警在 `state/alerts.log` 只有原始行，**21:21 前无任何会话落闭环行**；19:06 轮（b5d10e9f）21:21 收口时才被点出。→ 本文件 + alerts.log 21:30 行补闭环。

## 3. 责任/机制（例会待议）
1. **告警轮 owner 缺位**：18:21 轮无明确处置 owner/关闭时限 → 告警进出 1 条未闭环 3 小时。建议：告警轮按「时间窗→owner」落表（谁接、几点前闭），心跳/告警脚本在未闭环超 30min 时升级到值班经理。
2. **轮询 ConnectionRefused 后 31m 无人接卡**：18:04:41 的失败信号只在脚本日志/轮询里，无升级、无自动重试 → 建议：`h3_audio_drive` 等 ComfyUI 调用失败（exit≠0 / ConnectionRefused）→ ① 重试 2 次（30s/60s）② 失败写 `state/gpu-fail.log` 并触发 urgent 告警 ③ 空窗 >10min 自动取 backlog/接卡（与 D-07b 一致，但需自动化，不靠人盯）。
3. **ComfyUI 连接被拒根因待查**：18:04:41 时 ComfyUI 8188 为何拒绝连接（重启/过载/端口）→ 开发部 `log show`/ComfyUI 日志；建议把 8188 探针纳入心跳（已有 comfy-liveness.json → 扩成告警）。
4. **交接窗口**：17:33 pilot02 续渲 → 18:04 失败 → 18:39 RPPI s3 修复 → 19:12 pilot02 超分 → 19:54 pilot03 → 20:xx 装配 → 19:31–19:54 又空 24min。多任务争卡 + 人工切换 >10min → 建议「失败即接」脚本（pilot02 失败→自动起 RPPI s3 或 lf04 超分；装配期间自动起下一条 DH）。
5. **告警噪声**：19:52/20:08 的 0% 是 19:36/19:52 真空转的延迟重投（alerts-pending 重试）→ 建议 pending 重投带「原发时刻」并在正文标注，避免当新空转。

## 4. 影响与账
- 18:08–18:39 空窗计入今日缺口（今日 80% 不可达：余时全满上限 ~59.5%；全天 42.1% @21:21，n=1282）。
- 未影响 12-16 发布（18:00 c29 照发 ALL_OK）；pilot02/03 顺延（pilot02 20:22 final；pilot03 DH 21:08 齐）。

## 5. 留痕
`state/audit/2026-12-16-1821-gpu-idle-closure.md`（本文件）｜`state/alerts.log` 21:30 补闭环行｜`state/night-watch.md` 21:30｜`state/gpu-window-20261216.md` §9 待补（由 19:06 轮会话或值班合入）｜例会：见 12-17 05:40 待议（值班经理）。

## 6. 根因补记（原 18:21 告警收件会话 session-9324d79d，22:05 独立复核）

> 值班 21:30 补闭环时列「ComfyUI 连接被拒根因待查」。本节把它查清：**不是 ComfyUI 故障，是 Mac 在 18:04 关机、18:05:12 重启**（内存过载），pilot02 客户端轮询在重启断网瞬间被拒。

| 证据 | 值 |
|---|---|
| Mac 重启 | `last reboot`：shutdown **Wed Dec 16 18:04** → reboot **Wed Dec 16 18:05**；`sysctl kern.boottime` = **18:05:12**；`/Library/Logs/DiagnosticReports/shutdown_stall_2026-12-16-180456_Mac-mini.shutdownStall`（18:04:56，939KB） |
| 重启原因 | 内存过载：鸣总 18:22 对主会话 `0cb5498e` 说「你刚才内存过载了，你被重启了」；主会话 18:08 已记「Mac 在 18:05:11 刚重启」、18:26「你那次重启，是 Mac 上的 whisper 和 strict_qc 堆出来的」。本次未做 jetsam/panic 复核，不写「OOM 判定」 |
| 失败瞬间 | `content/output/yt-pilot-02-tools/dh_resume.log`（mtime 18:04:41）`ConnectionRefusedError [Errno 61]` + `urllib.error.URLError`（`h3_audio_drive.py` 轮询 `/history/{pid}`）——正处于 Mac 关机断网窗口；**不是 104 侧拒绝服务** |
| 104 服务端 | Windows 主机 `last boot` **11 Dec 11:30:52**；ComfyUI pid **3724** start **14 Dec 20:21:09**（未重启）；job `1fc176ec` **18:03:28–18:08:20 success**；产物 `D:\Comfy_UI\ComfyUI\output\dsh\ad_d52e6a87_00001_.mp4`（**706,643 B**，mtime **18:08:20**）——服务端已出、Mac 未取回 |
| 无人接卡 | 18:08:20 job 完成后无进程接卡；无自动续跑/无重试 → **18:08:20–18:39:46 空窗 31m26s**；18:21:12 为重启后首个心跳（17:57:26 后断档）→ 告警 |
| 恢复 | RPPI `dh-s3-v2` 18:39:46–18:46:52 接卡；18:51:11 重跑 dh16 `07cbe20c`（→ `ad_979ed5b8_00001_.mp4`；Mac `clips/dh16.mp4` 18:56，706,643 B）→ dh17 18:56:06–19:00:57 → dh18 19:01:01–19:05:52，DH 18/18 |

**因果链**：Mac 内存过载（whisper + strict_qc 叠加；与 17:40 load 22.7 同源）→ **18:04 关机 / 18:05:12 重启** → 18:04:41 pilot02 客户端轮询 ECONNREFUSED 退出释锁 → 服务端 job 18:08:20 完成但无人取回 → 重启后无「续跑/回收」→ **GPU 空 31m26s** → 18:21:12 告警 → 18:39:46 RPPI 接卡恢复。

**更正**：`state/incidents/2026-12-16-machine-load-1820.md` §一「无重启（up 2h20m）」不成立（20:25 up 2h20m 即 boot **18:05**）；18:20 告警本身仍是 17:40 延迟重投（这部分对），但 18:22 的 load 回落至少部分因为 18:05 重启，且该重启与 17:40 过载同链。已在该报告追加 §八更正（22:05）。

**影响/账（22:04 快照）**：空窗 31m26s ≈ 0.52 GPU·h（满载口径）；18:10/18:20/18:30 桶=0，18:40=62.8/18:50=70（RPPI 18:39:46 起＋pilot02 18:51:11 起，均为半桶）；09:00–22:00 桶均 **54.31%**（n=78）；09–23 上限 **57.58%**（余 6 桶全 100%）；全天 00–22 桶均 42.58%（n=132），全天上限 47.37% → **80% 不可达**（D-20261216-07 不凑）。未写豁免（expected[18]=90）；`_pick_backlog()`=[]（gpu-dispatch 18:36 candidates=[]），不硬凑。

**机制项（并入 12-17 05:40 例会，与 §3 同）**：① 告警轮 owner/关闭时限（本告警漏闭 3h）；② **重启后自动续跑/回收**（boot 后扫未完成 pipeline；把「失败即接」做成脚本，而非人工 31min 后接）；③ `h3_audio_drive` ComfyUI 调用失败（ECONNREFUSED/URLError）重试 2 次 + 写 `state/gpu-fail.log` + urgent；④ 心跳加 **boottime/重启检测**（8188 探针本身不会抓到本次——8188 一直正常）；⑤ pending 重投带原发时刻。

**留痕**：本文件 §6；`state/gpu-window-20261216.md` §10；`state/incidents/2026-12-16-machine-load-1820.md` §八；`state/alerts.log` 22:06 行；`state/night-watch.md` 22:05 条。已 `session_send`：值班经理 `db051b1d`、协调员 `bc3e0bf7`、18:20 机器轮 `b0136917`、19:06 GPU 轮 `b5d10e9f`。未起渲/抢锁/杀进程/改队列/成片/代码。

### 6.1 独立核验（只读 verifier，22:08）

- **PASS**：告警 18:21:12 / 近30分 30% / 计划 90 / 线 75 / 无进程无锁；Pi 桶 18:00=90、18:10=0、18:20=0、18:30=0（最后 3 桶均 30.0%）；`1fc176ec` 18:03:28.688–18:08:20.219 success、`236b7697` 18:39:46.905–18:46:52.609；空窗 **31m26.7s**；`expected[18]=90`；无 `gpu-idle-expected.yaml`；`_pick_backlog()`=[]（`heartbeat.log:2754` 18:36「无 backlog 候选」）；`alerts.log:389` 21:30 + `night-watch` 21:30 + audit 1821 均在；pilot03 DH 18/18、超分 21:49 `UP_DONE`。
- **精度更正**：① 18:04:41 客户端已死，但服务端 dh16 首跑继续到 **18:08:20**；**真正 GPU 空窗自 18:08:20 起**（18:04:41→18:39:46=35m05s，其中前 3m39s 仍在渲）。21:30 audit §1「18:04:41 轮询…此后 31 分钟」应从 18:08:20 起算。② 21:30 audit §4「余时全满上限 ~59.5%」是 **09–23 窗口**上限；**全天**上限约 48.5%（21:10 口径）/ 47.4%（22:04 口径），两口径不要混。③ §5「gpu-window §9 待补」已过期：§9 已由 09:06 轮 21:34 补（已交叉引用 18:21）；本轮补 §10。④ `gpu-window` 有重复 `## 8.` 小标题（第 76/87 行，历史遗留），未改编号以免断引用。⑤ `state/gpu-dispatch.json` 现为 19:52:57 版本（18:36 快照已覆盖），18:36 candidates=[] 以 `heartbeat.log:2754` 为证。
