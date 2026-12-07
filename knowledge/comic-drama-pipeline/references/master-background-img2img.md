# Master Background → Multi-Shot Compositing

## Problem

Generating each outdoor shot independently via Flux txt2img produces inconsistent environments — different pavement textures, different lighting angles, different tree placements. This breaks visual continuity across shots.

## Solution

Generate **one master background** (empty scene, no characters) first, then reuse it for ALL outdoor shots. Two approaches available:

| Approach | Tool | Best for | How |
|----------|------|----------|-----|
| **Qwen 3-ref** (首选) | Qwen-Image-Edit 2511 | 背景含道具、需精确保留背景细节 | 背景作参考图3，角色作参考图1/2，prompt 控制位置 |
| **Flux img2img** | Flux.2-Klein | 纯环境背景、不需精确道具复现 | 背景作 img2img 底图，低 denoise (0.55) 加角色 |

---

## Approach A: Qwen 三参考统一背景（首选）

### Step 1: Generate Master Background

先单独生成背景图，**不含人物**。关键要求：
- 建筑/道具在远处、占比小
- 前景地面占画面下方至少 1/3
- 留出足够空白供后续人物合成

可用 Flux 文生图或 Qwen 合成。例如 EP03 的消防站+R12消防车背景。

### Step 2: Upload to ComfyUI input

```bash
scp background.png "liuyi@192.168.178.104:D:/ComfyUI_Mie_2026_V8.0/ComfyUI/input/epXX_background.png"
```

### Step 3: Qwen 3-ref per Shot

所有镜头共用同一张背景作参考图3。仅改变 prompt 控制角色位置/大小。

**参考图配置**：
- 参考图1 = 角色（如 R11_fireman_sam.png）
- 参考图2 = 角色（同参考图1，增强一致性）
- 参考图3 = **统一背景图**

**Prompt 策略**：

| 镜头 | Prompt 要点 |
|------|------------|
| 远景 | "站在远处""小小的身影""远景镜头" |
| 中景 | "占据画面中央主体""在前景""占画面约40-50%" |
| 背对 | "背对镜头""转身走回远处" |

**统一结尾**："完全保留图像3全部背景场景。保持图像1角色的面部和服装。"

**工作流参数**：steps=8, cfg=1.0, denoise=1.0, euler/simple, Lightning 4-step LoRA。

---

## Approach B: Flux img2img (Legacy)

## Workflow

### Step 1: Generate Master Background

Flux.2-Klein txt2img, wide establishing shot, NO people:

```
WIDE ESTABLISHING SHOT of a quiet, tree-lined suburban neighborhood sidewalk
on a sunny morning. Gray asphalt pavement with subtle cracks, green grass strip
beside the sidewalk, a few leafy trees casting dappled shadows, distant houses
with fences visible but not prominent. Warm golden morning sunlight, soft shadows,
peaceful atmosphere. Pixar-style 3D animation, cinematic wide-angle composition,
empty street scene with no people or characters, clean background suitable for
character placement. Neutral colors, photorealistic pavement texture, 4K quality.
```

Negative: `woman, girl, female, man, boy, person, people, character, swimsuit, bikini, blurry, low quality, bad anatomy, watermark, text, signature, cars, vehicles`

Save as `00-characters/R_bg_street.png`.

### Step 2: Upload to ComfyUI input

```bash
scp R_bg_street.png "liuyi@192.168.178.104:D:/ComfyUI_Mie_2026_V8.0/ComfyUI/input/R_bg_street.png"
```

### Step 3: Flux img2img per Shot (FluxLoader-based, 9 nodes)

Same background, different prompt per shot. Template:

```json
{
  "1": {"class_type": "LoadImage", "inputs": {"image": "R_bg_street.png"}},
  "2": {"class_type": "FluxLoader", "inputs": {
    "model_name": "Flux\\Flux.2-Klein\\flux-2-klein-9b-fp8.safetensors",
    "weight_dtype": "default",
    "clip_name1": "Flux.2-Klein\\qwen_3_8b_fp8mixed.safetensors",
    "clip_name2_opt": ".none",
    "vae_name": "Flux\\flux2-vae.safetensors",
    "clip_vision_name": ".none",
    "style_model_name": ".none"
  }},
  "3": {"class_type": "VAEEncode", "inputs": {"pixels": ["1", 0], "vae": ["2", 2]}},
  "4": {"class_type": "CLIPTextEncode", "inputs": {"text": "SHOT PROMPT HERE — describe characters + action, add 'Keep the exact same background, same lighting, same pavement, same trees, same houses as the original image'", "clip": ["2", 1]}},
  "5": {"class_type": "CLIPTextEncode", "inputs": {"text": "woman, girl, female, swimsuit, bikini, blurry, low quality, bad anatomy, deformed, watermark, text, signature, black glasses, thick frames, plastic frames, sunglasses, different background", "clip": ["2", 1]}},
  "6": {"class_type": "FluxGuidance", "inputs": {"conditioning": ["4", 0], "guidance": 3.5}},
  "7": {"class_type": "KSampler", "inputs": {"seed": RANDOM, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 0.55, "model": ["2", 0], "positive": ["6", 0], "negative": ["5", 0], "latent_image": ["3", 0]}},
  "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["2", 2]}},
  "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "ep01_shotXX_i2i", "images": ["8", 0]}}
}
```

### Key Parameters

| Parameter | Value | Why |
|-----------|-------|-----|
| `denoise` | 0.55 | Enough to add characters, low enough to preserve background |
| `steps` | 8 | Fast, sufficient for img2img (not full generation) |
| `guidance` | 3.5 | Standard Flux value |
| Prompt ending | "Keep the exact same background..." | Critical — tells Flux to preserve the input environment |

### Shots Using Same Background

For Happy Children ep01, shots 03, 04, 06, 07, 08, 09 are all outdoor street scenes sharing the same master background.

## vs PIL Compositing

| Approach | When to use |
|----------|------------|
| **Master bg + img2img** | Generating entire scenes with characters interacting in environment (shots 03,07,08,09) |
| **PIL compositing + low denoise Flux** | Pasting a specific prop image exactly, when Flux would get the prop wrong (pitfall #25 in SKILL.md) |

## Submission Pattern

SSH submit via Windows localhost curl (bypasses RTK proxy):

```bash
scp -q workflow.json liuyi@192.168.178.104:D:/tmp_workflow.json
ssh liuyi@192.168.178.104 "curl -s -X POST http://127.0.0.1:8188/prompt -H 'Content-Type: application/json' -d @D:\\tmp_workflow.json"
```
