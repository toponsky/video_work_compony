# ASR 服务（5090 主机 · 192.168.178.104）— 2026-12-17 起，Mac 不再跑 whisper

鸣总令（2026-12-17）：**whisper ASR 全部在 5090 上做，不在 Mac mini 上做。**

## 服务
- 主机：192.168.178.104（Windows，24 逻辑核，68GB RAM）
- 入口：**http://192.168.178.104:8765**
  - `GET /health` → `{"ok":true,"model":"medium","compute":"int8","threads":24}`
  - `POST /asr?beam=5&lang=zh`，body = 16k 单声道 s16le wav 字节 → JSON（`segments` / `text` / `asr_s`）
- 代码：`D:\asr\asr_http.py`（模型常驻，线程 24，`device=cpu`, `compute_type=int8`, model=medium）
- 解释器：`D:\Comfy_UI\python_embeded\python.exe`；库 `D:\asr\lib`；模型 `D:\asr\models`
- 启动（ssh 后）：`powershell Start-Process -FilePath "D:\Comfy_UI\python_embeded\python.exe" -ArgumentList "D:\asr\asr_http.py" -WindowStyle Hidden`
- 首次实测（2026-12-16）：16.33s 片 → asr 8.9s（wall 13s，含加载）；186.5s 片（lf03）→ **asr 78.3s（2.4× 实时）**，38 段

## Mac 侧（已改）
- `scripts/asr_remote.py`：HTTP 优先（失败回退 ssh）
- `scripts/whisper_remote_cli.py`：whisper CLI 形状的代理（small→medium 映射）
- `scripts/strict_qc.py` / `scripts/vo_qc.py` / `scripts/whisperq.py` / `scripts/qc_check.py` → 全部指向 `whisper_remote_cli.py`
- **Mac 不再调用本地 `whisper`**（原 `whisper` CLI 保留，但脚本里已不引用）

## 结论（IT 实测）
- medium/int8/8 线程：185s 音频 → 66s（2.8× 实时）；24 线程 186.5s → 78s（更满）
- **large-v3 不用**：同片 242.6s（慢 3×），且前 60s 幻觉「请不吝点赞…」、漏前 11 句（0.289 vs medium 0.943）→ 质量不优
- GPU：ASR 期间显存/利用率 0 变化（ComfyUI 自身 100% / 25.6GB）→ 不抢卡
- 一致性：与 Mac 基线 18 段 avg 0.958（min 0.818，均为已知同音差异）

## 遗留
- 服务进程是手动起的（PID 3808 @12-16 18:16）→ **没做开机自启/守护**；崩了要重起（IT 接）
- 线程 24 = CPU 拉满（鸣总要求）；如影响 ComfyUI 的 CPU 段，降到 16

---

## 守护 / 自启（IT 2026-12-16 18:20 接管）

| 项 | 配置 |
|---|---|
| 自启任务 | 计划任务 **`ASR_Service`**：`MSFT_TaskBootTrigger`（开机触发），SYSTEM，最高权限，`RestartCount=3 / RestartInterval=PT1M / ExecutionTimeLimit=0` |
| 启动命令 | `cmd /c D:\asr\asr_service.bat`（设 `PYTHONPATH=D:\asr\lib`、`ASR_MODEL=medium`、`ASR_CT=int8`、`ASR_THREADS=24`、`ASR_BEAM=5`；日志 `D:\asr\asr_service.log`） |
| 看门狗 | 计划任务 **`ASR_Watchdog`**：每 5 分钟跑 `D:\asr\asr_watchdog.ps1`；`/health` 4s 超时；失败 → 杀 `asr_http.py` 进程 → `Start-ScheduledTask ASR_Service`；日志 `D:\asr\watchdog.log` |
| 实测 | 18:21 手动 `Stop-Process` 杀 9376 → `health=000` → 跑 watchdog → **25s 内 `/health` 恢复**（新 PID 13164）；watchdog.log 记 `DOWN -> restart` |
| Mac 侧探活 | `scripts/comfy_probe.py` 每 15 分钟（`schedule-abee7285`）同时探 ComfyUI 8188 + ASR 8765；失败 `alert.py urgent` 飞书（30 min 冷却）；日志 `state/asr-probe.log`、`state/comfy-probe.log` |
| 手动重启 | `ssh liuyi@192.168.178.104 'schtasks /run /tn ASR_Service'`（或 PowerShell `Start-ScheduledTask -TaskName ASR_Service`） |
| 线程降到 16 | 改 `D:\asr\asr_service.bat` 的 `ASR_THREADS=16` → `schtasks /end /tn ASR_Service` + `/run` |

**线程 24**：CPU 采样 98%（24 核拉满），ASR 期间 GPU 显存 25,210 MiB 不变（ComfyUI 自己 100%）→ 未见 ComfyUI 被影响；若后续观察到 ComfyUI CPU 段变慢，按上表降到 16。

**清理**：`D:\asr` 现只留 `lib/ models/ asr_http.py asr_cli.py asr_service.bat asr_service.log asr_watchdog.ps1 watchdog.log run_asr*.py`；`jobs/`、`lf02/lf03 wav+json` 已删。
