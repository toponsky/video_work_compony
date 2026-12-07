# Flux.2-Klein API 工作流格式

通过 ComfyUI API 提交 Flux.2-Klein 文生图工作流时的正确格式。

## ⚠️ 2026-08 实测：模型已迁移为 GGUF，必须用 UnetLoaderGGUF

D 盘格式化重装后，Flux.2-Klein 模型现在是 **GGUF 版**，位于 `models/unet/Flux/Flux.2-Klein/`（不是 `diffusion_models/`）：
- `Flux\Flux.2-Klein\flux-2-klein-9b-BF16.gguf`（unet 目录）
- CLIP: `Flux.2-Klein\qwen_3_8b_fp8mixed.safetensors`（clip 目录，`type: "flux2"`）
- VAE: `Flux\flux2-vae.safetensors`（vae 目录）

**旧 `FluxLoader` + `flux-2-klein-9b-fp8.safetensors` 方案已失效**：提交报 `value_not_in_list`（FluxLoader 的 model_name 列表只认 diffusion_models 目录下的模型，Flux 模型不在其中）。诊断方法：报错里的 `received_value` 就是你传的路径，`input_config` 列表显示 FluxLoader 实际只认 diffusion_models 下的模型——Flux 模型在 unet 目录 → 换 `UnetLoaderGGUF`。

## 节点清单（当前可用版，2026-08 实测通过）

| 节点 | class_type | 关键字段 |
|------|-----------|---------|
| 1 | `UnetLoaderGGUF` | `unet_name: "Flux\\Flux.2-Klein\\flux-2-klein-9b-BF16.gguf"` |
| 1b | `CLIPLoader` | `clip_name: "Flux.2-Klein\\qwen_3_8b_fp8mixed.safetensors"`, `type: "flux2"`, `device: "default"` |
| 1c | `VAELoader` | `vae_name: "Flux\\flux2-vae.safetensors"` |
| 2 | `CLIPTextEncode` | 正提示词, clip=[1b, 0] |
| 3 | `CLIPTextEncode` | 负提示词, clip=[1b, 0] |
| 4 | `EmptySD3LatentImage` | 画布尺寸（人物卡 1280×1664，横版 1280×720） |
| 5 | `FluxGuidance` | conditioning=[2,0], guidance=3.5 |
| 6 | `KSampler` | seed, steps=28, cfg=1.0, euler/simple, denoise=1.0, model=[1,0], positive=[5,0], negative=[3,0], latent_image=[4,0] |
| 7 | `VAEDecode` | samples=[6,0], vae=[1c,0] |
| 8 | `SaveImage` | filename_prefix, images=[7,0] |

**注意**：`cfg` 必须 `1.0`（Flux 用 FluxGuidance 而非 CFG）；steps≥25（28 实测稳）。

## API 提交格式

工作流 JSON 必须包在 `{"prompt": {...}}` 里：

```bash
curl -X POST http://HOST:8188/prompt \
  -H "Content-Type: application/json" \
  -d '{"prompt": <workflow_json>, "client_id": "..."}'
```

Windows 侧提交链路与 H3 相同：scp payload → `ssh liuyi@192.168.178.104 "cmd /c curl -s -X POST http://127.0.0.1:8188/prompt -d @D:\\tmp_xxx.json"`。SaveImage 的 filename_prefix 含子目录时（如 `ep08_char_mom`）输出在 `output/<prefix>_00001_.png`，取回时从 history 的 `subfolder` 字段拼路径（同 H3 monitor 脚本逻辑）。

## 提示词结构

```
[风格锚定英文] + [人物一致性关键词] + [场景动作描述]
+ bright warm colors, soft cinematic lighting
+ high quality CGI render, Disney Pixar inspired
```

人物卡模板（EP08 角色卡实测）：`Pixar-style 3D animation, [角色描述], standing upright facing camera, neutral friendly expression, full body, even soft lighting, high quality character reference, clean light gray studio background, 1280x1664`。**角色卡必须纯色背景**（light gray studio / pure white），负向加 `multiple people, group` 防多人。

负提示词统一：
```
realistic, photorealistic, dark, horror, scary, sharp angles,
thin, gritty, anime, 2D flat, low quality, blurry, deformed,
bad anatomy, extra limbs, missing limbs, text, watermark,
signature, ugly face, bad face
```
