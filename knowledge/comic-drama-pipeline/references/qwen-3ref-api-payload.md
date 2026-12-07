# Qwen Image Edit 2511 三图参考 API 提交格式

完整的 15 节点 API JSON 模板，可直接 scp + curl 提交。

## 完整模板

```json
{
  "prompt": {
    "1": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors", "type": "qwen_image"}},
    "2": {"class_type": "UNETLoader", "inputs": {"unet_name": "Qwen\\qwen_image_edit_2511_fp8mixed.safetensors", "weight_dtype": "default"}},
    "3": {"class_type": "VAELoader", "inputs": {"vae_name": "Qwen\\qwen_image_vae.safetensors"}},
    "4": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["2", 0], "lora_name": "Qwen-Image-Edit\\Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors", "strength_model": 1}},
    "5": {"class_type": "LoadImage", "inputs": {"image": "R1_character.png"}},
    "6": {"class_type": "LoadImage", "inputs": {"image": "R2_prop.png"}},
    "7": {"class_type": "LoadImage", "inputs": {"image": "R3_background.png"}},
    "8": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["1", 0], "vae": ["3", 0], "image1": ["5", 0], "image2": ["6", 0], "image3": ["7", 0], "prompt": "..."}},
    "9": {"class_type": "FluxKontextMultiReferenceLatentMethod", "inputs": {"conditioning": ["8", 0], "reference_latents_method": "index_timestep_zero"}},
    "10": {"class_type": "FluxKontextMultiReferenceLatentMethod", "inputs": {"conditioning": ["8", 0], "reference_latents_method": "index_timestep_zero"}},
    "11": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["10", 0]}},
    "12": {"class_type": "EmptySD3LatentImage", "inputs": {"width": 1280, "height": 720, "batch_size": 1}},
    "13": {"class_type": "KSampler", "inputs": {"model": ["4", 0], "positive": ["9", 0], "negative": ["11", 0], "latent_image": ["12", 0], "seed": 42, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
    "14": {"class_type": "VAEDecode", "inputs": {"samples": ["13", 0], "vae": ["3", 0]}},
    "15": {"class_type": "SaveImage", "inputs": {"images": ["14", 0], "filename_prefix": "output"}}
  }
}
```

## 节点映射

| 节点 ID | 类型 | 作用 | 需要修改 |
|---------|------|------|---------|
| 1 | CLIPLoader | 加载 qwen_2.5_vl CLIP | ❌ 固定 |
| 2 | UNETLoader | 加载 qwen_image_edit_2511 UNET | ❌ 固定 |
| 3 | VAELoader | 加载 qwen_image_vae | ❌ 固定 |
| 4 | LoraLoaderModelOnly | 加载 Lightning 4-step LoRA | ❌ 固定 |
| 5 | LoadImage | 参考图 1（主角） | ✅ `image` 文件名 |
| 6 | LoadImage | 参考图 2（道具/配角） | ✅ `image` 文件名 |
| 7 | LoadImage | 参考图 3（背景） | ✅ `image` 文件名 |
| 8 | TextEncodeQwenImageEditPlus | 提示词编码 | ✅ `prompt` 文本 |
| 9-11 | FluxKontextMultiReferenceLatentMethod ×2 + ConditioningZeroOut | 三图参考方法 | ❌ 固定 |
| 12 | EmptySD3LatentImage | 画布尺寸 | ✅ width/height |
| 13 | KSampler | 采样 | ✅ seed |
| 14 | VAEDecode | 解码 | ❌ 固定 |
| 15 | SaveImage | 保存 | ✅ filename_prefix |

## 常见错误

| 错误信息 | 原因 | 修复 |
|---------|------|------|
| `Required input is missing: prompt` | 文本字段名用了 `text` | 改为 `"prompt"` |
| `Invalid image file: R8_shot01_door.png` | 参考图未上传到 ComfyUI input | scp 到 `D:\ComfyUI_...\input\` |
| `Custom validation failed for node` | LoadImage 的 `image` 或 `upload` 参数格式错误 | 只保留 `"image": "filename.png"` |

## 提交命令

```bash
# 1. 上传参考图（D 盘格式化后新路径）
scp R1.png "liuyi@192.168.178.104:D:/Comfy_UI/ComfyUI/input/"

# 2. 写 payload（修改 image 文件名 + prompt）
write_file /tmp/payload.json '{"prompt": {...}}'

# 3. 提交（Windows 上从 127.0.0.1 提交，RTK 代理拦跨机 POST）
scp /tmp/payload.json "liuyi@192.168.178.104:D:/tmp/payload.json"
ssh liuyi@192.168.178.104 "cmd /c curl -s -X POST http://127.0.0.1:8188/prompt -H \"Content-Type: application/json\" -d @D:\\tmp\\payload.json"

# 4. 等待 + 下载（Qwen 源图落在 output/，不在 input/）
sleep 30
# 查 history → 拿 filename
scp liuyi@192.168.178.104:"D:/Comfy_UI/ComfyUI/output/<filename>" ./
```

**模型路径（D 盘格式化后新路径）**：
- UNET: `Qwen\qwen_image_edit_2511_fp8mixed.safetensors`（`models\diffusion_models\Qwen\`）
- CLIP: `qwen_2.5_vl_7b_fp8_scaled.safetensors`（`models\clip\`，type=`qwen_image`）
- VAE: `Qwen\qwen_image_vae.safetensors`（`models\vae\`）
- LoRA: `Qwen-Image-Edit\Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors`（`models\loras\`）

## 角色卡生成（照片→角色参考图，2026-08 验证：R13 McQueen / R14 Sally）

用户给角色照片要生成 Pixar 风格角色参考图时，**同一张图作 image1+image2+image3 三参考**（保证一致性），prompt 中文描述转换目标：

```
把图像中的这个[角色]转换成Pixar风格3D动画角色参考图。保留[关键特征：颜色/标志/五官]。完整[侧面/正面]展示，全身入镜，位于画面中央。纯白色干净背景，演播室灯光，产品展示风格。高清3D渲染。1280x720横版。
```

**⚠️ 小图先放大再喂 Qwen**：用户发的角色图常只有 200-300px。先用 4x-UltraSharp 放大（UpscaleModelLoader + ImageUpscaleWithModel，秒级）到 800+px 再作三参考，细节保真明显更好。SeedVR2 是慢速 AI 修复级超分（3B 模型，分钟级），小图快速放大用 4x 系即可。

**产出命名**：存 `_resources/shared/characters/R<编号>_<角色名>.png`，与 R1-R12 同系列。
