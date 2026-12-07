# 翻拍/模仿模式 — 管线适配指南

当项目不是原创剧本而是翻拍/模仿现有短视频时（如小红书搞笑视频翻拍），管线需要以下调整。

## 核心差异

| 维度 | 原创漫剧 | 翻拍模式 |
|------|---------|---------|
| 素材输入 | 手写剧本 | 源视频文件 |
| 风格 | Pixar 3D 动画 | 真人写实（或按需） |
| 阶段1 | AI 可行性评估 | 源视频分析→分镜映射 |
| 角色 | 从零设计 | 基于源视频角色描述 |
| 配音 | IndexTTS2 声音克隆 | EdgeTTS 或声音克隆（源视频音频作参考） |

## 通用步骤（可跨项目复用）

### 1. 源视频分析

```bash
# 获取元数据
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,duration,r_frame_rate,nb_frames -of json source.mp4

# 提取关键帧（每2秒1帧）
mkdir -p frames
ffmpeg -i source.mp4 -vf "fps=1/2" -q:v 3 frames/frame_%03d.jpg

# 提取音频
ffmpeg -i source.mp4 -vn -acodec pcm_s16le -ar 16000 -ac 1 audio.wav
```

### 2. 逐帧分析（本地 Qwen3VL）

用 `qwen3-vl-local` skill 的 llama-server 逐帧分析：
- 每帧问：人物数量/性别/年龄/着装/表情/动作/位置/背景/文字
- 对比相邻帧的变化
- 提取字幕文字（原文照抄）

### 3. 分镜映射

将源视频时间轴映射到新分镜表：
- 按情绪/动作转折切镜（非均匀切）
- 保留原字幕文字和时间点
- 景别根据画面内容决定（中景/特写）

### 4. 风格锚定

替换全局风格锚定提示词：
```
# Pixar 版（原漫剧）
Pixar-style 3D animation, warm morning sunlight, vibrant colors, 1280x720, high quality

# 真人写实版（翻拍）
Photorealistic, cinematic, natural lighting, 1280x720, high quality, film grain
```

所有后续 prompt（Flux/Qwen/Wan）的第一行都要替换。

### 5. 项目目录独立

不要混在 `happy_children/` 里。独立目录 + 独立 Git 仓库。

```bash
mkdir -p project/{_resources/{comfy_ui_api,shared/{characters,backgrounds,voices},scripts},ep01/{prompts,workflows,source,video,voice,bgm,final}}
```

## 注意事项

- **字幕烧录**：翻拍需要精确字幕时间轴 → 生成 SRT 文件，ffmpeg `subtitles` 滤镜烧录
- **声音克隆**：源视频音频可以作为 IndexTTS2 参考，保留原声特征
- **表情难度**：卡通夸张表情→真人需要收敛，用微表情+字幕推动叙事
- **竖版→横版**：源视频多为竖版（小红书），翻拍改为 1280×720 横版

### 真人写实表情表达要点 🌟

源视频的卡通夸张表情（大颗泪珠挂鼻尖、眼睛眯成缝、夸张鼻涕）在真人写实风格中会产生严重违和感。表达规则：

| 卡通表达 | 写实替代 |
|---------|---------|
| 眼泪滑落/大颗泪珠 | 眼眶微红湿润、含着泪光、泪珠不明显 |
| 鼻涕一大滴 | 眼眶微红、鼻尖微红（不画鼻涕） |
| 眯眼得意笑成缝 | 眯眼但保留自然弧度、嘴角上扬 |
| 夸张可怜表情 | 眉头微皱、眼神下垂、嘴唇抿起 |

**prompt 关键**：直接加否定句 `不要明显的大颗泪珠，不要卡通眼泪，不要夸张表情`。

### Qwen 三参考同角色多表情技巧 🌟

翻拍常需同一角色先后呈现不同表情（疲惫→得意→委屈→哭泣→微笑）。不需要为每个表情生成独立角色参考图。**将同一张角色参考图同时作为 ref1 和 ref2**，ref3 为背景，prompt 中详细描述目标表情即可。Qwen-Image-Edit 会根据文字描述调整面部表情同时保留角色身份。
