# tela（MiniMax-H3 裸金属推理引擎）安装记录

> 2026-12-07 安装于 GPU 机（RTX 5090 / sm_120）｜v0.5.1 (abi v4)
> 用途：**短视频线提速**（15 秒单镜 / 首尾帧 / 多镜 storyboard）。**不做 MV**——它没有「喂一段音频驱动口型」这条路。

## 装在哪

| 项 | 路径 |
|---|---|
| 二进制 | `D:\tela\bin\tela.exe`（发布包 596 MB） |
| 模型根（写） | `D:\tela\models`（`TELA_MODELS`） |
| ComfyUI 回落（只读） | `D:\Comfy_UI\ComfyUI`（`COMFYUI_MODELS`） |
| 输出 | `D:\tela\out\` |
| 缓存 | `C:\Users\liuyi\.cache\h3` |

环境变量已用 `[Environment]::SetEnvironmentVariable(...,"User")` 持久化。

## 复用了 ComfyUI 的权重（0 GB 额外占用）

tela 只认**扁平目录**（`models\diffusion_models\<file>`、`models\text_encoders\<file>`、`models\vae\<file>`），而 ComfyUI 把 H3 权重放在子目录里，所以用 **hardlink**（同盘不占空间）接过去：

| tela 需要的文件 | 来源（ComfyUI） |
|---|---|
| `diffusion_models\minimax_h3_fl2va_pruned_int8_convrot.safetensors` | `models\diffusion_models\minimax_h3\...`（19.53 GB） |
| `text_encoders\qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | `models\clip\MiniMax-h3\...`（14.61 GB） |
| `vae\minimax_h3_video_vae_fp16.safetensors` | `models\vae\minimax_h3\...`（4.85 GB） |
| `vae\minimax_h3_audio_vae_fp32.safetensors` | `models\vae\minimax_h3\...`（0.56 GB） |

**唯一新下载**：`vae\minimax_h3_video_vae_int8_convrot.safetensors`（**2.81 GB**）——tela 的解码器只认 int8 版，fp16 那个它不拿。
（HF 源：`Comfy-Org/MiniMax-H3`，`vae/` 目录）

⚠️ 因为是 hardlink，**删 ComfyUI 里的源文件会让 tela 一起失效**。

## 实测（5090，2026-12-07）

| 测试 | 参数 | 结果 |
|---|---|---|
| 自检 | `tela doctor` | GPU `RTX 5090 (sm_120) supported`；ffmpeg/ffprobe ok |
| 0.9 秒 | 736×1312，17 帧，6 步 | **23.2 s**（DiT 4.7 / encode 12.2 / decode 4.9） |
| 15 秒 | 704×1280，**362 帧**，6 步 | **198.7 s**（DiT 181.0 / encode 7.8 / decode 7.9），13.2 s/输出秒 |
| 15 秒 + 中文口播 | 704×1280，362 帧，**25 步 + `--audio generate`**，生产原版 prompt | **773.8 s**（DiT 752.2）；口播 whisper 转写近乎逐字对 |
| 15 秒 + 首帧锁人物 | `--first-frame` 用 `content/output/day21-i01-egg-water/stills/s01.png` | **801.0 s**（DiT 776.5）；人物/服装/厨房与首帧一致，**无烧字幕**，动作强度 6.0 |
| 对照（现产线 ComfyUI） | 704×1280，15 秒，25 步 + 音频驱动 | **2139 s**，动作强度 8.3 |

推算：tela 用 25 步 ≈ `181 × 25/6 + 16 ≈ 770 s`（≈12.8 分钟），比现产线快约 **2.8×**；用 6 步快约 10× 但细节会掉。

## 常用命令

```powershell
# 自检
& "D:\tela\bin\tela.exe" doctor

# 15 秒单镜（首帧 + 尾帧 + 自带声音）
& "D:\tela\bin\tela.exe" render `
  --checkpoint minimax_h3_fl2va_pruned_int8_convrot.safetensors `
  --first-frame D:\path\start.png --last-frame D:\path\end.png `
  --prompt @D:\path\prompt.txt `
  --size 704x1280 --frames 362 --audio generate --steps 25 `
  -o D:\tela\out\shot.mp4

# 多镜 storyboard（模型常驻，一次出多镜）
& "D:\tela\bin\tela.exe" render --shots @D:\path\storyboard.json -o D:\tela\out\story.mp4
```

## 结论（2026-12-07）

| 维度 | tela | 现产线 | 判断 |
|---|---|---|---|
| 机时（15 秒/25 步） | 773–801 s | 2139 s | **2.7× 快** |
| 6 步草稿 | 199 s | — | 草稿机，一天试十几个方向 |
| 中文口播 | 近乎逐字对 | 98% | 持平 |
| 人物一致性 | `--first-frame` 锁住 | 人物卡锁 | **成立**（必须给首帧，纯文生会换脸） |
| 动作强度 | 6.0–6.5 | 8.3 | **弱一档**（过 4.0 门槛，但不如现产线） |
| 烧字幕 | 生产 prompt 下不烧 | 自己烧 | 可用 |

**用法**：tela 做草稿机 + 常规片；动作激烈的镜头仍走 ComfyUI。要进正式产线，必须先 `--first-frame` 喂合成静帧，否则换脸。

## 待办

1. ~~A/B 验证~~ ✅ 2026-12-07 完成（上表）
2. 接进产线：`scripts/tela_render.py`（spec → tela CLI），**`--first-frame` 必须传合成静帧**，保留 `motion_check` / `qc_check` 闸
3. 动作强度试验：加步数、换 sampler、开 `--spark`，看能不能从 6.0 提到 8 以上
4. 注意 H3 许可：tela 跑的还是 MiniMax H3 权重，EU 排除条款不变（`infra/model-licenses.md`）
