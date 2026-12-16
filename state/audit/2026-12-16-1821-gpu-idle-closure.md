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
