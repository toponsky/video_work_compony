# ASR on 5090 host (192.168.178.104) · CPU only — 2026-12-16

## 结论
- **可用**：185.0s 成片 → **66.0–67.0s**（2.8× realtime），CPU 8 线程，**GPU 占用 0**（ComfyUI 自己跑满 100%/25.2→25.6GB 未变），机器总 CPU 采样 36–50%（24 逻辑核）。
- **与 Mac 基线一致**：Mac `qc.json` 的 18 条口播段（medium/CTranslate2）与本次 104 整片转写**逐段最佳匹配平均 0.958**（最低 0.818，均为已知 ASR 用字差异：`Deep Sea`↔`DeepSeek`、`炼录失效/机简`↔`链路失效/积减`）。
- **速度**：Mac（Intel，medium，逐段）4–5 分钟/3 分钟片 → 104 CPU 66s（整片一次过），约 **4× 快**，且不挤 GPU。

## 环境
- 机器：192.168.178.104（Windows，24 逻辑核，68GB RAM），GPU 32GB（ComfyUI 在用 25.6GB / 100%）
- 安装位置：`D:\asr\lib`（`pip --target`，**未装进 ComfyUI 的 embedded site-packages**）
- 解释器：`D:\Comfy_UI\python_embeded\python.exe`（3.12.12）
- 包：`faster-whisper`（ctranslate2 CPU），模型 **medium**（`D:\asr\models\models--Systran--faster-whisper-medium`，HF 镜像）
- 线程：`cpu_threads=8`（24 逻辑核，留余量给 ComfyUI）；`compute_type=int8`；`device=cpu`
- 运行脚本：`D:\asr\run_asr2.py`（读 16k 单声道 wav → numpy float32，绕过 PyAV 版本不兼容）

## 实测
| 项 | 值 |
|---|---|
| 输入 | `content/output/20261216-longform-02/final.mp4` 185.0s → 16k mono wav |
| 模型 | medium（CTranslate2 int8, CPU） |
| 线程 | 8 |
| 耗时 | 66.0s（第二次）/ 67.0s（第一次），含 2.5s 模型加载 |
| GPU 显存 | 采样 25626 MiB 恒定（ComfyUI 自身占用），**ASR 期间无变化** |
| GPU 利用率 | 100%（ComfyUI），与 ASR 无关 |
| CPU | 系统采样 36.3 / 36.5 / 50.3 / 40.1 / 3.3%（尾段收工） |
| 分段 | 36 段；Mac 基线为 18 条口播段（343 字）vs 本次整片 682 字 |
| 逐段一致度 | avg 0.958 / min 0.818（18 段） |

## 是否影响 ComfyUI
- 未改 ComfyUI、未动显存/GPU；ComfyUI 测试期间仍在跑（GPU 100%、显存 25.6GB）
- 风险点：ASR 期间系统 CPU 峰值 ~50%（本机 24 核），没观察到 ComfyUI 排队/失败；建议保持 `cpu_threads=8`，不要拉满

## 用法（建议接入）
- 临时：`set PYTHONPATH=D:\asr\lib` + `python D:\asr\run_asr2.py`
- 清掉的文件：`D:\asr\lf02.wav`、`lf02_asr.json`（模型与库保留）

---

# 追加：拉满档实测（2026-12-16 17:10，鸣总要求）

配置：**large-v3 + float32 + 24 线程 + beam 10**（CPU，GPU 仍 0；模型下载 57.2s）
- 耗时：**114.2s**，18 段（本次音频解码 **100.5s**，见下方异常）
- CPU：采样 **98%**（24 线程满载）；GPU 显存 25,210 MiB 不变、利用率 100% 为 ComfyUI
- 与 medium-int8/8 线程（66s / 185s 音频 = 2.8× 实时）比：large-v3/float32 **0.88× 实时（1.14 s 音频/秒）**，折合**每秒音频慢约 3.2×**
- 质量：数字/术语更准（`CheckSpec`、`毛点`、`0.14/0.13`、`0.939/0.851` 均正确）；medium-int8 曾把 `DeepSeek` 听成 `Deep Sea`、`链路失效` 听成 `积减`
- 结论：**不适合日常批处理**（比实时还慢），建议只在关键片人工抽查时用；日常仍用 medium-int8/8 线程

## 异常（需生产/QC 关注）
- 当前 `content/output/20261216-longform-02/final.mp4`（16:52 改，25,628,027B）**容器音频 185.09s，但解码只有 100.5s**（缺 ~84.5s；含 44.7→67.2s 22.5s、11.3→28.8s 17.6s 等静音/空洞）；`final-v1/v2` 同样只有 100.5s
- 16:44 测的旧 final（28,484,500B）音频是完整 185s；16:52 被替换后音频坏了 —— **16:52 之后这条片的 ASR/时长口径都会不对**
- `qc.json`（12-15 22:51）比 final.mp4 旧 → 发布闸会 `QC_STALE`；且原 qc 没 `audio_decoded_s`（longform 专项 QC 无 AUDIO_GAPS 这一项）→ **今天 18:00 的 slot5 前必须重导音频并重跑/重签**
