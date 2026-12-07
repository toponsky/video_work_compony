# SeedVR2 图片/视频超分（2026-08 验证）

Windows 上照片/视频提分辨率的工作流。节点与模型全在（D 盘重装后仍幸存）。

## 可用资源

| 方案 | 模型/文件 | 说明 |
|------|----------|------|
| **SeedVR2**（首选，AI 修复级） | `D:\Comfy_UI\ComfyUI\models\SEEDVR2\`：`seedvr2_ema_3b_fp16.safetensors`、`seedvr2_ema_3b_fp8_e4m3fn.safetensors`（用 fp8 省显存）、`ema_vae_fp16.safetensors` | 图片+视频都能超分，质量最好 |
| **经典 ESRGAN 系**（快速） | `models\upscale_models\`：RealESRGAN x2/x4、4x-UltraSharp、4x-AnimeSharp、4x-NMKD-Superscale 等 13 个 | 秒级，但只是插值放大 |
| SUPIR | 节点在，模型路径未确认 | 备用 |

## API 提交（⚠️ 参数名坑）

示例工作流：`D:\Comfy_UI\ComfyUI\custom_nodes\ComfyUI-SeedVR2_VideoUpscaler\example_workflows\SeedVR2_simple_image_upscale.json`（UI 格式）。

**UI widgets 顺序 ≠ API 参数名**——必须查 `/object_info` 拿真实参数名，不能按 widgets_values 顺序猜。实测：

- `SeedVR2LoadDiTModel`: API 参数是 **`model`**（不是 `model_name`）、`device`、可选 `blocks_to_swap`/`offload_device`/`attention_mode`/`torch_compile_args`
- `SeedVR2LoadVAEModel`: API 参数是 **`model`**（不是 `vae_name`）、`device`，可选 `encode_tiled`/`decode_tiled` 等
- `SeedVR2VideoUpscaler`: API 参数是 **`resolution`**（不是 `max_resolution`）+ `max_resolution`(0=off) + `seed`/`batch_size`/`uniform_batch_size`/`color_correction`；图片超分不需要 `target_fps`
- `JoinImageWithAlpha`：需要 `image` + `alpha` 两路（LoadImage 的 mask 输出）

**删除 UI 辅助节点**：Note/MarkdownNote 等提交前删掉（missing_node_type）。

## 提交链路（同 H3）

```bash
scp img.png liuyi@192.168.178.104:"D:/Comfy_UI/ComfyUI/input/"
# payload 包 {"prompt": {...}}，scp 到 Windows，curl -X POST http://127.0.0.1:8188/prompt
# 轮询 /history/{pid}，图片在 outputs 的 'images' 键，路径 output/（可能带 subfolder）
```

## 参数建议

- 小图（200px 级）→ `resolution: 1080`，`batch_size: 5`，SeedVR2 3B fp8
- 只想快速放大 → 用 upscale_models 的 4x 模型（ImageUpscaleWithModel），秒级
- 5090 显存：SeedVR2 3B 加载约 6-10G，跑之前确认没占着别的模型

## 视频超分（HD video upscale，2026-08 EP06 实测）

**用途**：H3 输出固定 736×416，用户嫌低时全部镜头跑完后**统一超分到 1080p 再拼接**（不逐镜重跑高 MP）。示例：`custom_nodes\ComfyUI-SeedVR2_VideoUpscaler\example_workflows\SeedVR2_HD_video_upscale.json`（UI 格式，需转 API）。

**节点链**：`21 LoadVideo → 22 GetVideoComponents → 17 JoinImageWithAlpha → 10 SeedVR2VideoUpscaler → 24 CreateVideo → 23 SaveVideo`；模型 `14 SeedVR2LoadDiTModel` + `13 SeedVR2LoadVAEModel` + `19 SeedVR2TorchCompileSettings`。

**API 转换要点**（links: from_node, from_slot, to_node, to_slot）：
- `10,13,0,10,2` VAE→Upscaler.vae；`11,14,0,10,1` DiT→Upscaler.dit；`16,17,0,10,0` Join→Upscaler.image
- `20,21,0,22,0` LoadVideo→GetVideoComponents；`21,22,0,17,0` GC.images→Join
- `22,10,0,24,0` Upscaler→CreateVideo.images；`24,22,2,24,2` GC.fps→CreateVideo.fps（**用视频原始 fps，勿写死 30**）；`25,22,1,24,1` GC.audio→CreateVideo.audio（**音频随视频走，超分不丢音轨**）

**⚠️ 首选：让用户在 ComfyUI UI 里 Export (API) 导出官方版，别手写转换** 🌟 — EP06 实测：手写 UI→API 转换脚本连续踩两个坑（见下 A/B），用户直接导出的官方 API 格式 `SeedVR2_HD_video_upscale (1).json` **一次提交成功**（`node_errors: {}`）。官方版特征：**无 SeedVR2TorchCompileSettings 节点**（省编译预热/更稳，用户指定"用这个"）。拿到官方版后只需改 `21 LoadVideo.file` + `23 SaveVideo.filename_prefix`（用 `copy.deepcopy` 按 clip 生成多份 payload）。**提交前先 `/interrupt` 掉队列里同源旧任务**（换了首帧/参数的重做场景），避免 GPU 排队浪费。

**⚠️ 坑 A：JoinImageWithAlpha 的 alpha 在 API 模式必填** — UI 里 alpha 悬空可跑，API 提交报 `required_input_missing: alpha`。RGB 视频无 alpha → **删掉节点 17**，把 `22 GetVideoComponents.images` 直连 `10 Upscaler.image`。手写 UI→API 转换脚本时节点 17 会被保留（alpha 输入被跳过）→ 验证报 `prompt_outputs_failed_validation`（KeyError，挂在 CreateVideo 节点）——**别调试转换脚本，直接用本 skill 的 EP10 实测模板**（见下，一次 `node_errors:{}` 通过）。

**⚠️ 坑 B：payload 含 null 节点 → 500 Internal Server Error** — 生成脚本里把节点置 `None` 再 dump，ComfyUI 返回 `500 Internal Server Error / Server got itself in trouble`。生成后过滤掉 None 键（或根本不生成）。

**⚠️ 坑 C：LoadVideo.file 是 COMBO**（`video_upload: true`）— 选项来自 `input/` 目录，**视频必须先 scp 到 `D:\Comfy_UI\ComfyUI\input\`**（不是 output/），API 传文件名即可。

**SeedVR2VideoUpscaler widget 顺序**（= schema 顺序，source: `src/interfaces/video_upscaler.py`）：
`[seed, resolution, max_resolution, batch_size, uniform_batch_size, color_correction, temporal_overlap, prepend_frames, input_noise_scale, latent_noise_scale, offload_device, enable_debug]`

- `resolution` = **短边**目标像素（1080），保持宽高比，须偶数
- `batch_size` 必须 **4n+1**（1/5/9/13/...），示例 33；5090 显存紧张降到 5-9
- `uniform_batch_size=True` 建议（补全末 batch 防时序伪影）
- `color_correction='lab'` 推荐；`temporal_overlap=3` 改善跨 batch 一致性；`offload_device='cpu'` 长视频推荐
- 输出在 `images` 键（animated:true），路径 `output/upscale/<filename>`（prefix 带 `upscale/` 子目录）；监控可用 `minimax-h3-prompt` 的 `scripts/monitor_h3.py`（通用 SaveVideo 监控）
- 性能：首次含 torch.compile 预热（inductor），5s 视频约 5-15 分钟；长视频可关 torch.compile 或降 batch

**⚠️ 坑 D：手写 payload 时 VAE 模型名 ≠ DiT 模型名（EP10 实测 value_not_in_list）** — `SeedVR2LoadDiTModel.model` 的 COMBO 选项是 `seedvr2_ema_3b_fp8_e4m3fn.safetensors` 等（`models/SEEDVR2/`），但 `SeedVR2LoadVAEModel.model` 的选项**只有 `ema_vae_fp16.safetensors`**。把 DiT 的模型名填到 VAE 节点 → `value_not_in_list: model: 'seedvr2_ema_3b_fp8_e4m3fn.safetensors' not in ['ema_vae_fp16.safetensors']`。写 payload 前查 `/object_info/SeedVR2LoadVAEModel` 和 `/object_info/SeedVR2LoadDiTModel` 的 options 确认，别复制同一模型名。

**✅ 手写 API payload 模板（EP10 实测 node_errors:{} 一次通过，43s 幕级）**：

```python
{
  "21": {"class_type": "LoadVideo", "inputs": {"file": "ep10_sr/ep10_act1_raw.mp4", "upload": "image"}},
  "22": {"class_type": "GetVideoComponents", "inputs": {"video": ["21", 0]}},
  "13": {"class_type": "SeedVR2LoadVAEModel", "inputs": {
      "model": "ema_vae_fp16.safetensors", "device": "cuda:0",
      "encode_tiled": True, "encode_tile_size": 128, "encode_tile_overlap": 32,
      "decode_tiled": True, "decode_tile_size": 128, "decode_tile_overlap": 32}},
  "14": {"class_type": "SeedVR2LoadDiTModel", "inputs": {
      "model": "seedvr2_ema_3b_fp8_e4m3fn.safetensors", "device": "cuda:0", "blocks_to_swap": 0}},
  "10": {"class_type": "SeedVR2VideoUpscaler", "inputs": {
      "image": ["22", 0], "dit": ["14", 0], "vae": ["13", 0],
      "seed": 20260930, "resolution": 1080, "max_resolution": 0,
      "batch_size": 9, "uniform_batch_size": True, "color_correction": "lab",
      "temporal_overlap": 3, "offload_device": "cpu"}},
  "24": {"class_type": "CreateVideo", "inputs": {"images": ["10", 0], "fps": ["22", 2], "audio": ["22", 1]}},
  "23": {"class_type": "SaveVideo", "inputs": {"video": ["24", 0], "filename_prefix": "ep10_sr/ep10_act1_sr", "format": "auto", "codec": "auto"}},
}
```

- LoadVideo.file 支持 `input/` 子目录相对路径（`ep10_sr/xxx.mp4`），视频先 scp 到 input/ 下对应子目录
- 43s（3×14.4s 幕）/ batch 9 / fp8：EP10 5 幕串行稳定无 OOM，未用 torch.compile 节点（手写模板本来就无此节点）
- 幕级（37-56s）与镜头级（5-12s）都可行；本次按幕跑（用户：\"那要容易包显存。你按现在的幕跑吧\"）5 幕全成功

## 1080p 实测耗时（fp8 3B / batch 9 / offload cpu / 无 torch.compile）

| 输入 | 时长 | 实测耗时 | 输出 |
|---|---|---|---|
| 736×416 幕级片段 | 38s | **42-43 分钟** | 1910×1080 / 24fps / 25MB |
| 736×416 幕级片段 | 28s | ~35 分钟 | 1910×1080 / 16.5MB |

排期按 **≈1 分钟 GPU / 1 秒成片** 估（148s 全片拆 4 段 ≈ 2.5 小时）；给用户的 ETA 要按这个数给，不要按 EP10 的"5 段/天"印象拍脑袋。
**幕级（28-48s）比镜头级（5-12s）更省总时间**（模型不重复重载），只有在某段反复失败或显存吃紧时才降到镜头级。

## 批量超分流程（EP06 实测，6 段）

```python
import copy, json
with open('官方API版.json') as f: t = json.load(f)   # 用户 Export (API) 导出的官方版
for video, prefix in clips:                          # clips = [(name, 'upscale/xxx_sr'), ...]
    d = copy.deepcopy(t)
    d['21']['inputs']['file'] = video                # LoadVideo.file = input/ 里的视频名
    d['23']['inputs']['filename_prefix'] = prefix    # SaveVideo 输出子目录
    json.dump({'prompt': d}, open(f'/tmp/sr_{video}.json','w'), ensure_ascii=False)
```

提交：逐段 `scp payload → POST`（ComfyUI **队列串行**执行，所有 prompt_id 一次入队），
每段一个后台监控 `monitor_h3.py <pid> <local> 3600`。实测输出：**736×416 → 1910×1080**，
fps/时长/音轨全保留（h264+aac，5s 段 ~5.5-6.8MB）。超分后仍抽帧反推验证画质无崩坏再拼接。

**⚠️ 监控下载两个实测坑（EP10 act3 重超分）**：
- **SaveVideo 输出带 subfolder**：filename_prefix 含子目录（如 `ep10_sr/act3_new_sr`）时，history 返回
  `{filename, subfolder, type}`，文件实际在 `output/<subfolder>/<filename>` —— 监控脚本 scp **必须拼
  subfolder**，只拼 `output/<filename>` 报 `No such file or directory`（H3 监控和 SR 监控都踩过，
  且 COMPLETED 后 scp 失败会陷入"完成→重试"死循环）。取回后 ffprobe 验证 1910×1080 再继续。
- **轮询 /history 必须纯 GET**：urllib `urlopen(url, data=...)` 只要传了 data 就会把请求变 POST →
  `HTTP 405 Method Not Allowed`，监控脚本静默空转（无输出、无进度）。
- 提交 payload/监控脚本放**持久目录**（项目目录或 ~/xxx_patch/），别放 /tmp（本机 /tmp 会被清空，
  payload 和插件副本都丢过）。

## ⚠️ 整片超分崩溃教训（2026-08 EP08 实测）

**长视频（≥3 分钟成片）不要整片一次性超分**——EP08 把 192.8s 整片提交 SeedVR2 单任务
（4627 帧 ÷ batch 9 ≈ 514 batch 连续跑），跑了 ~20 分钟后 **ComfyUI 假死**：SSH 通但
`curl /system_stats` 返回 HTTP:000，python.exe 进程还在但 8188 无响应，日志出现
`Port 8188 is already in use` + 数据库锁（残留进程）。重启后需**按幕拆 4 段**（每段 37-56s）
逐段超分再拼接，失败只重跑一段。

**判断 ComfyUI 是否假死**：
```bash
ssh liuyi@192.168.178.104 'curl -s -o NUL -w "HTTP:%{http_code}" http://127.0.0.1:8188/system_stats'
# HTTP:200 = 正常；HTTP:000 = 假死/崩溃
# 日志：D:\Comfy_UI\comfyui_ltxv.log（restart_comfyui.bat 的输出重定向）
```

**重启方式**：`restart_comfyui.bat`（python_embeded 启动，输出到 comfyui_ltxv.log）。
若端口占用/数据库锁 → 先 taskkill 残留 python.exe 再重启。

**超分分段建议（EP08 最终拍板：按每一小段超分）** 🌟 — 用户原话"可以按每一小段超分"：
拆到**镜头级**（每段 5-12s，batch=5）最稳最快，每段独立提交、独立监控、失败只重跑一段；
按 Act 拆（37-56s）是折中；**整片绝对不做**。全部段超分完再 `-f concat -c copy` 拼 1080p 成片，
同参数同 seed 保证各段风格一致。

**⚠️ 先粗拼预览再超分（用户工作流偏好）** 🌟 — 用户要求"合并起来我先看看效果"：
全部镜头定稿后**先用低清整片（`-f concat -c copy` 直接拼，~12MB/3min）发给用户确认整体
剧情/衔接/节奏**，用户点头后才进入超分。不要先超分再给用户看——超分耗时长，白跑浪费。

**⚠️ 批量超分前：所有视频必须已传 Windows input/** 🌟🌟 — `LoadVideo.file` 选项来自
`input/` 目录，视频不在 input/ 里提交报 `Invalid video file: <name>`（custom_validation_failed，
报错节点是 21 LoadVideo 而非 10 Upscaler）。EP08 批量提交 23 段时 Act 1 的 5 段成功、
Act 2/3/4 的 18 段全失败——因为 Act 1 视频此前传过 input/，其余只存在本地。
**批量提交前先核对**：`curl /object_info/LoadVideo` 的 `file` options 列表 = input/ 实际内容，
缺哪个先 scp 补齐再提交；或干脆一次性 `scp epXX/video/*.mp4` 全量传 input/ 再批量提交。

**⚠️ 监控 TIMEOUT ≠ 崩溃（用户定性，2026-08 EP08）** 🌟🌟 — 用户原话"没有卡或者崩，已经好嘞，
就是有点点慢"。SeedVR2 每段 5-12s 实测 **20-25 分钟/段**（fp8 3B + torch.compile 预热，串行），
监控脚本 15 分钟阈值**必然误报 TIMEOUT**——这是慢速超时，**不是失败**：不要重启任务、
不要按故障修复、不要重跑。区分"慢"还是"崩"：`curl http://127.0.0.1:8188/queue` 有 running
任务 = 还在跑（等）；`tasklist | findstr python` 进程没了 + `HTTP:000` = 真崩（重启）。
**监控超时阈值给 30min/段起步**，23 段串行 ≈ 6 小时，后台跑 + notify_on_complete 即可。

**⚠️ 队列清理三连（EP08 实测）** — ① `/interrupt` 只停当前 running 任务，**pending 仍在队列**，
会继续按序执行；② 清 pending 用 `POST /queue/{prompt_id}`（body `{}`）；③ 批量删除时
**用任务 ID 白名单过滤**，别全删——EP08 清理旧 Act 分段任务时误删了刚提交的 23 段新任务，
白跑一轮。清完 `curl /queue` 核对 running/pending 数符合预期再提交新任务。


