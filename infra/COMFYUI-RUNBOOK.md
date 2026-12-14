# ComfyUI 运维手册（2026-12-14 事故后新增）

> 主机：`192.168.178.104:8188`（5090）。**数字人（h3_audio_drive）、VoxCPM2、超分** 依赖它。
> 首次事故：2026-12-14 约 11:30 控制台窗口被关 → 进程 abort，**直到 20:13 夜班要用时才发现**（9 小时无人看见）。

## 1. 根因（2026-12-14）
```
comfy_restart_out.log 尾部：
  forrtl: error (200): program aborting due to window-CLOSE event
→ **ComfyUI 控制台窗口被关（约 11:30）**，进程 abort
→ 宿主 ping 通、python 进程 0 个、8188 无监听
```
**不是崩溃、不是有人 kill；是窗口被关。**

## 2. 拉起方法（唯一正确姿势）
- ❌ `ssh ... Start-Process` / `cmd /c bat`：**OpenSSH 会话结束时子进程被回收**（20:18–20:20 试 3 次，日志 600B 后进程消失）
- ✅ **`Invoke-WmiMethod -Class Win32_Process -Name Create`**（Services 会话，脱离 SSH）
  → 实测 PID 3724 常驻，8188 http=200，VoxCPM2 已加载

## 3. 纪律
1. **不要关 ComfyUI 控制台窗口**（或改为 Windows 服务/计划任务常驻）
2. 远端拉起**只用 WMI 或 schtasks**，不用 Start-Process
3. **服务健康进心跳**：`scripts/heartbeat.py` → `check_comfy()` 每 15 分钟探 `/queue`，**连续 2 次失败 → 飞书**（key `comfy-down`，1h 去重），状态落 `state/comfy-liveness.json`
4. **恢复判定不是"200 就算好"**：需 `/queue` 返回 run/pend **且** 能跑通一次小编码；「服务起来了」≠「服务能干活」

## 4. 依赖清单（ComfyUI 挂了下哪些做不了）
| 用途 | 依赖 | 兜底 |
|---|---|---|
| 新闻/长口播 数字人段 | `h3_audio_drive`（VRGDG） | **tela 原生口播**（音色变，需交付注记写明引擎与原因） |
| 配音 | VoxCPM2（ComfyUI 节点） | tela 原生口播 / IndexTTS（7860，需另起） |
| 超分 | tela/本地 | — |

## 5. 本次处置记录
```
20:13  夜班发现 8188=000（ping 通）→ 报主管
20:17  heartbeat 加 check_comfy 并触发告警（fail=2）
20:19  主管裁 B（tela 原生兜底），21:15 决策点
20:23  执行会话用 WMI 拉起 → 8188=200，VoxCPM2 加载
       → 取消 B，走原链路 VoxCPM（8 句立刻跑）
```
