# Qwen-Image-Edit 纯文生图（无参考图）— 2026-08 验证

**用途**：一次性/非角色卡图片（用户随口要的图：哆啦A梦、河马森林跳舞、鳄鱼火山、鳄鱼驮长颈鹿等）。不需要角色/背景一致性 → 不需要三参考，直接文本生图。**用户偏好原话："用动画制作里的文生图去做"** —— 复用项目内已验证工作流，别另起炉灶折腾新加载器（如 Flux.2-Klein 已迁 GGUF，FluxLoader 选项里没有 Klein 模型时更别绕弯路）。

## 与三参考模式的区别

| 模式 | 参考图 | 用途 |
|------|--------|------|
| Qwen 三图参考 | 必须 3 张（ref1/2/3） | 角色一致性场景合成（EP 源图） |
| **纯文生图** | **无**（TextEncodeQwenImageEditPlus 的 image1/2/3 与 vae 全可选） | 一次性图片、随手图 |

## API payload（验证可用，~20-30s/张）

节点链（模板源头：`ep09/scripts/night_pipeline_v44.py` 的 `build_qwen()`，去掉 5/6/7 LoadImage + image1/2/3 + 9/10 FluxKontextMultiReferenceLatentMethod）：

```json
{
  "1": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors", "type": "qwen_image"}},
  "2": {"class_type": "UNETLoader", "inputs": {"unet_name": "Qwen\\qwen_image_edit_2511_fp8mixed.safetensors", "weight_dtype": "default"}},
  "3": {"class_type": "VAELoader", "inputs": {"vae_name": "Qwen\\qwen_image_vae.safetensors"}},
  "4": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["2", 0], "lora_name": "Qwen-Image-Edit\\Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors", "strength_model": 1}},
  "5": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["1", 0], "vae": ["3", 0], "prompt": "中文提示词"}},
  "6": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["5", 0]}},
  "7": {"class_type": "EmptySD3LatentImage", "inputs": {"width": 1280, "height": 1280, "batch_size": 1}},
  "8": {"class_type": "KSampler", "inputs": {"model": ["4", 0], "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0], "seed": 20260825, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
  "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
  "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": "doraemon_photo"}}
}
```

- 提交：包 `{"prompt": {...}}` 外壳 → `curl -X POST http://192.168.178.104:8188/prompt`
- 负向 = `ConditioningZeroOut` 掉 positive（不用写负向文本）

## 要点

- **prompt 用中文**（Qwen-Image 系列中文理解好，**中文文字渲染可用**——药盒上"康复药"三字一次成功，FLUX 做不到）
- 风格开头写 `Pixar风格3D动画渲染照片：` + 主体 + 氛围 + `高清细节，电影感景深`，效果稳定
- 尺寸：用户没指定时 1280×1280 方形；角色卡 1280×1664；场景 1280×720
- 批量模式：`copy.deepcopy` 模板 → 逐张改 `prompt` / `filename_prefix` / `seed` → 逐个 POST（队列串行）→ 轮询 `/history/{pid}` 下载。6 张连续出图无失败
- 下载：SaveImage prefix 无子目录时输出在 `output/` 根目录

## 坑

- **用户口述的人数/性别/颜色必须先逐项核对再提交** 🌟 — 用户要\"3个小朋友，两个男孩一个女孩\"，顺手按熟悉的主角团（EP10 Ella 白裙粉开衫 + 紫裙女孩 + 黄T恤男孩 = 1男2女）写反了，用户要求重出。提交前把用户说的数量/性别/特征在 prompt 里逐项写全（\"两个男孩一个女孩，共三个小朋友\"），对照原话自查一遍；不要用已有角色模板套用户的新要求，模板会带偏性别比例
- **用户随口要图：逐张交付，一条一图** 🌟 — 用户会一条条追加新要求（哆啦A梦→河马森林跳舞→鳄鱼火山→鳄鱼驮长颈鹿→警察消防员→…），每次只做当前这一张、MEDIA 直发，不要批量出多张备选、不要追问细节。\"做一张X的照片\"就是一次一张
- **urllib 轮询 GET 不能带 data** — `urllib.request.Request(url, data=...)` 会把 GET 变成 POST → `HTTP Error 405: Method Not Allowed`，监控脚本空转。用 `urllib.request.urlopen(url)` 不带 data
- 监控下载 scp 路径必须拼 `subfolder`（history outputs 的 `images[].subfolder` 字段；prefix 含子目录如 `ep10_sr/xxx` 时输出在 `output/ep10_sr/` 下，漏拼报 No such file）
- ComfyUI 队列串行：多张图按序执行，每张 ~20-30s，批量等最后一个 pid 即可
