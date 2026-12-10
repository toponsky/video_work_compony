# 试跑记录 · VoxCPM2 上 5090 主机（ComfyUI 节点）+ 与 IndexTTS-2.5 的 A/B

> 2026-12-10 21:00–21:15｜R&D（session-ff065aa9）｜Owner 选方案 A｜现金 0
> 主机：`192.168.178.104:8188`（RTX 5090 34.2GB / torch 2.11+cu130 / ComfyUI 0.47 / Manager V3.41）

## 1. 安装结果（已成功）

- 节点：`ComfyUI-VoxCPM`（wildminder，commit `dc7584e6`，Apache-2.0），经 Manager API 远程安装。
- 流程：`queue/install` → `queue/start`（约 40 秒）→ `POST /manager/reboot`（ComfyUI 21:00:44 恢复 200，重启约 40–50 秒）→ `object_info` 节点数 5889，新增 `VoxCPM_TTS / VoxCPM_VoiceCloning / VoxCPM_AdvancedParams / VoxCPM_TrainConfig / VoxCPM_DatasetMaker / VoxCPM_LoraTrainer / VRGDG_VoxCPM2Generate`。
- 版本可选：`VoxCPM2`（2B） / `VoxCPM1.5`（800M） / `VoxCPM-0.5B`。
- 说明：装/重启期间 host 队列为空（`running 0 pending 0`），未打断生产任务。

## 2. 首次调用（VoxCPM2 2B）

- 首次 prompt 21:01:21 → 21:09:31 成功（≈8 分钟，含从 HF 下载 2B 权重约 4GB；显存 21:08:50 起才上涨，说明前面是下载）。
- 输出 48kHz 单声道 FLAC；生成 23 字中文耗时 ~1 分钟内（模型加载后）。
- 第二次调用（mother 音色）：`execution_start→success` **8.7 秒**（含模型装载；纯推理应更快）→ 后续要做常驻/缓存才能压到 RTF<1。

## 3. A/B 结果（同文本、同参考音色）

| 项 | VoxCPM2 | IndexTTS-2.5 |
|---|---|---|
| owner 参考（15.1s 样本）→「今天这事儿我得跟你慢慢说清楚，别着急，先坐下。」 | **4.64s**（0.20 s/字） | **10.33s**（0.45 s/字） |
| mother 参考（5.2s 样本）→「我今年六十三了，一个人住，孩子们都不在身边。」 | **5.76s**（0.26 s/字） | **4.67s**（0.21 s/字） |
| ASR（whisper small zh） | 两句均**全对**（owner 句丢了一个儿化「事儿」→「事」，mother 句全对；繁体为 whisper 转写习惯） | 同文本**全对**（保留「事儿」） |
| 采样率 | 48 kHz | 22.05 kHz |
| 现金成本 | 0（本地） | 0（本地，:7860 服务） |

**观察 1（重要）**：VoxCPM 的中文语速明显更快（owner 句 4.6s vs 10.3s）。对我们现有「0.45 秒/字」的台词预算公式是冲突的——同样 15 秒能塞的字数变多，但太快可能显赶；**音色像不像、自然不自然只能人耳判**，我这边没有耳朵，需要你和配音师各听一遍。
**观察 2**：IndexTTS 同一文本在 owner/mother 两个参考下时长差 2 倍（10.3s vs 4.7s），说明它吃参考音色的语速；VoxCPM 两段都偏快、更稳定。
**观察 3**：ASR 都能转对，说明两个引擎的发音清晰度都够；儿化音 VoxCPM 弱一点。

## 4. 复现

```bash
# 安装（已完成，勿重复）：Manager API
curl -X POST :8188/api/manager/queue/install -d '{"id":"ComfyUI-VoxCPM","version":"unknown","selected_version":"unknown","channel":"default","mode":"cache","files":["https://github.com/wildminder/ComfyUI-VoxCPM"],"ui_id":"rd-voxcpm"}'
curl -X POST :8188/api/manager/queue/start
curl -X POST :8188/api/manager/reboot
# 上传参考音频
curl -X POST :8188/upload/image -F "image=@assets/voices/owner/v1-full.wav;type=audio/wav" -F type=input
# 生成（图：LoadAudio→VoxCPM_VoiceCloning(reference_audio)→VoxCPM_TTS(voice_config)→SaveAudio）
```
产物：`research/rd/trials/voxcpm/{owner,mother}-{voxcpm2.flac,indextts.wav}`，ASR 文本在同目录 `asr/`。

## 5. 结论与下一步

- **能跑、装得干净、0 现金**；VoxCPM2 在 5090 上 VRAM 峰值约 7GB（生成时 free 从 32.5→27GB），完全够。
- **音色/自然度需人耳盲听**：把 4 个音频发 Owner/配音师听，判「像不像、赶不赶、情绪够不够」。
- 若通过：要解决「常驻模型避免每次 8s 加载」和「语速参数」两件事，再谈替 IndexTTS。
- 风险：节点依赖已进 ComfyUI 环境（本次没改 torch/现有节点，但以后升级 requirements 有冲突可能）；回退 = Manager 卸载 + reboot。
