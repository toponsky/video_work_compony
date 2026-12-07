# MiniMax H3 视频工作流（2026-08 启用，替代 Wan2.2 GGUF / LTX 2.3）

**背景**：2026-08-06 Windows D 盘格式化重装 ComfyUI 后，Wan2.2 GGUF、LTX 2.3、
IndexTTS2、IC-LoRA 全部丢失。MiniMax H3 全套模型幸存（此前已下载），被选定为
视频生成主路径。**零下载、节点原生支持、还自带原生音频**（可顺带替代 IndexTTS2 配音）。

## 模型清单（Windows: D:\Comfy_UI\ComfyUI\models\）

| 文件 | 大小 | 用途 |
|------|------|------|
| `diffusion_models\minimax_h3\minimax_h3_fl2va_pruned_int8_convrot.safetensors` | 20.9G | t2v / i2v（首末帧 fl2va） |
| `diffusion_models\minimax_h3\minimax_h3_ref2va_pruned_int8_convrot.safetensors` | 20.9G | 参考驱动 ref2va（角色/动作/镜头/声音/风格） |
| `text_encoders\minimax_h3\qwen3vl_32b_minimax_h3_int8_convrot.safetensors` | 27.1G | text encoder |
| `vae\minimax_h3\minimax_h3_video_vae_fp16.safetensors` | 5.2G | 视频 VAE |
| `vae\minimax_h3\minimax_h3_audio_vae_fp32.safetensors` | 605M | 音频 VAE |

**模板**：`D:\MinimaxH3\video_minimax_h3_t2v.json` / `_i2v.json` / `_r2v.json`（官方模板，含模型下载链接备注）

## 节点（ComfyUI 0.30.0 原生，19 个类型全部可用）

`MiniMaxH3ImageToVideo`（t2v/i2v）、`MiniMaxH3ReferenceToVideo`（ref2va）、
`EmptyMiniMaxH3LatentAV`、`MiniMaxH3SigmaShift`、`VAEDecodeAudio`、`CreateVideo`、
`ResolutionSelector`、`ComfyMathExpression`（duration→frames）、`SamplerCustomAdvanced` 等。

## 关键参数

- **分辨率**：768 短边原生画布，上限 768×1344，32 倍数（竖版 720×1280 在范围内）
- **帧率/时长**：24fps，最长 ~15s（duration→length 由 Math Expression 按 17 帧/块网格取整）
- **采样器**：`res_multistep`；ref2va 参考多时 `beta`/`normal` scheduler 优于 `simple`
- **原生立体声**：一次前向生成视频 + 语音 + 音效 + 音乐（不用再单独跑 TTS）
- **ref2va 输入**：最多 9 参考图 + 3 参考视频 + 3 参考音频；prompt 用 `<Picture 1>` `<Video 1>` `<Audio 1>` 标签按连接顺序引用
- **ref_image_size**：`match`（缩到生成分辨率，快）/ `max`（2048 短边，身份保真强，慢）
- **ref2va prompt 敏感**：标签引用必须精确，显式说明哪个参考驱动哪部分

## ⚠️ 模板文件名坑（必踩）

模板 `UNETLoader` 引用的是 **无 pruned** 的文件名：
```
minimax_h3_fl2va_int8_convrot.safetensors    ← 模板写的
minimax_h3_fl2va_pruned_int8_convrot.safetensors   ← 磁盘实际
```
r2v 同理（`ref2va` vs `ref2va_pruned`）。加载模板后必须在 UI 里把 UNETLoader 的
模型**下拉重新选一次**（选带 `pruned` 的），或建无 pruned 的副本链接（占双倍空间，不推荐）。
VAE / CLIP 文件名匹配，不用动。

## 能力对照（能替代什么）

| 原流程 | H3 对应 | 结论 |
|--------|---------|------|
| Wan 2.2 GGUF I2V | `fl2va` 首末帧 | ✅ 完全覆盖 |
| LTX 2.3 MSR 多角色参考 | `ref2va` 参考驱动 | ✅ 完全覆盖 |
| IndexTTS2 配音 | 原生音频 | ✅ 顺带解决 |
| SCAIL2 换人（视频→视频身份替换） | 无此能力 | ❌ 不能替代，需保留 SCAIL2 + SAM3 + LTX + IC-LoRA |
| LTX 2.3 唱歌口型同步 | 未验证 | ❓ 需实测 |

## ✅ API 提交可行（2026-08 实测通过）— 用 UI Export (API) 格式

H3 节点是 ComfyUI 0.30.0 **新式 ComfyExtension 节点**（`comfy_api.latest` 的 `io.ComfyNode` 框架，源码 `comfy_extras/nodes_minimax_h3.py`）。**可以** /prompt API 提交，但有格式约束：

- ❌ **手写 payload 直接传数值**（`"width": 768`）→ `MiniMaxH3ImageToVideo 132: Exception when validating inner node: tuple index out of range`（根因：新式节点 `RETURN_TYPES` 在旧式路径下为空元组，`execution.py` L935 `r[val[1]]` 越界）
- ✅ **UI 配好 → Export (API) 导出 → 包 `{"prompt": <dict>}` 外壳 → scp+curl 提交** → `node_errors: {}` 干净通过（ep05 shot01 实测）

**关键差异**：导出格式里 width/height/length **走节点链接**（`ResolutionSelector` 输出 width/height、`ComfyMathExpression` 输出 length、`PrimitiveFloat` 提供时长秒数），不是直接数值。这是绕过验证崩溃的关键。

**提交链路**：
```bash
scp -q payload.json liuyi@192.168.178.104:"D:/tmp_h3.json"
ssh liuyi@192.168.178.104 'cmd /c curl -s -X POST http://127.0.0.1:8188/prompt -H "Content-Type: application/json" -d @D:\\tmp_h3.json'
# → {"prompt_id": "...", "node_errors": {}}  即成功
```

**已知可用完整 payload**：`minimax-h3-prompt` skill 的 `templates/h3-i2v-api-template.json`（改 LoadImage 图片名 + prompt + ResolutionSelector megapixels + PrimitiveFloat 时长即可复用）。调试记录见 `minimax-h3-prompt/references/h3-api-submission.md`。

**UI 操作步骤**（仍可用作手动兜底）：
1. ComfyUI 界面加载 `D:\MinimaxH3\video_minimax_h3_i2v.json`
2. `LoadImage` 换源图（先传 `ComfyUI/input/`）
3. `UNETLoader` 重选模型（模板文件名缺 `pruned`，见上节坑）
4. 改 prompt / 分辨率 / 时长，点 Run 或 Export (API) 提交

## 验证清单（"做视频的工作流还缺什么"）

1. 5 个模型文件存在且非 0 字节（`dir` 看 Size）
2. `curl :8188/object_info` 含全部 MiniMaxH3 节点
3. 模板拖入 UI → UNETLoader 重选 pruned 模型
4. 采样 res_multistep + beta/normal scheduler

## 2026-08 盘点（格式化后幸存/缺失）

- ✅ 幸存：Flux.2-Klein GGUF + qwen_3_8b CLIP + flux2-vae；Qwen-Image-Edit fp8mixed +
  qwen_2.5_vl_7b CLIP + Lightning LoRA；MiniMax H3 全套；Ace-Step 1.5；Qwen3-VL-8B GGUF（质检）；
  SCAIL2 + SAM3；wan2.2_vae
- ❌ 缺失：Wan2.2 GGUF 高/低噪、LTX 2.3、IndexTTS2、IC-LoRA（用户自行重新下载）
- 视频路径 → H3；SCAIL2 换人路径需补 LTX + IC-LoRA（SCAIL2 本体还在）
