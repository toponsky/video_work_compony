# z_image 文生图工作流（快速角色卡/道具备选）

用户提供的 Z-Image Turbo 文生图工作流（2026-08 EP08 实测提交通过）。**8 步出图**，比 Flux.2-Klein（28 步）快，可作角色卡/道具卡的快速备选；质量略逊于 Flux，角色卡正式版仍优先 Flux.2-Klein。

## 节点清单（提交通过版）

| 节点 | class_type | 关键字段 |
|------|-----------|---------|
| 66 | `UNETLoader` | `unet_name: "Qwen\\z_image_turbo_bf16.safetensors"`, `weight_dtype: "default"` |
| 62 | `CLIPLoader` | `clip_name: "Qwen\\qwen_3_4b.safetensors"`, `type: "lumina2"`, `device: "default"` |
| 63 | `VAELoader` | `vae_name: "ae.safetensors"` |
| 69 | `ModelSamplingAuraFlow` | `shift: 3`, `model: ["66", 0]` |
| 67 | `CLIPTextEncode` | 正提示词, clip=[62, 0] |
| 71 | `CLIPTextEncode` | 负提示词, clip=[62, 0] |
| 68 | `EmptySD3LatentImage` | 1024×1024（默认方形；角色卡可改 1024×1344 竖版） |
| 70 | `KSampler` | seed, **steps=8**, cfg=1.0, **res_multistep/simple**, denoise=1.0, model=[69,0], positive=[67,0], negative=[71,0], latent_image=[68,0] |
| 65 | `VAEDecode` | samples=[70,0], vae=[63,0] |
| 9 | `SaveImage` | filename_prefix, images=[65,0] |

## 与 Flux.2-Klein 差异

- **快**：8 步 vs 28 步；**但 1024×1024 默认方形**，角色卡要竖版需改 EmptySD3LatentImage 尺寸
- 负向 prompt 简单版即可：`low quality, bad anatomy, extra digits, missing digits, extra limbs, missing limbs, text, watermark`
- 提示词英文，结构同 Flux（`Pixar-style 3D animation, ...` 风格锚定开头）
- 提交链路同其他 ComfyUI API：scp payload → `cmd /c curl -X POST http://127.0.0.1:8188/prompt -d @D:\\tmp_xxx.json`，包 `{"prompt": {...}}` 外壳

## 适用场景

- 角色卡/道具卡的**快速试水**（先看造型方向对不对，再决定是否用 Flux 精修）
- 用户指定用该工作流时（用户偏好保留，勿擅自替换为 Flux）
- EP08 蛀牙菌测试：与 Flux 版（`ep08_char_bug.png`）对比选型
