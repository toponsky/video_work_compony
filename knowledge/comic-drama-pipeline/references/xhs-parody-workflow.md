# 小红书搞笑视频真人翻拍工作流

基于 comic-drama-pipeline 管线的变体，用于反拍小红书搞笑短视频。

## 与原管线的差异

| 项目 | 原管线（Happy Children） | 小红书翻拍 |
|------|------------------------|-----------|
| 风格 | Pixar 3D 动画, 暖色 | **真人写实**, 1280×720 |
| 源图工具 | Flux.2-Klein + Qwen 三参考 | 同（但 prompt 改真人风格） |
| 视频生成 | Wan 2.2 GGUF I2V | 同（prompt 改 realistic photography） |
| 配音 | IndexTTS2 声音克隆 | EdgeTTS（年轻女声，情绪调节） |
| 项目结构 | `happy_children/` | 独立项目 `xhs_remake/` |
| 素材来源 | 原创剧本 | 小红书搞笑视频 → Qwen3VL 分帧分析 → 分镜映射 |

## 镜头模式选择

| 模式 | 适用场景 | 镜头数 | 示例 |
|------|---------|--------|------|
| **单人长镜头**（首选） | 单角色独白/吐槽/劝酒段子 | 1 镜 | EP01 胖女独白, EP03 劝酒 |
| **单人+听众** | 说话者+沉默听众（朋友对坐） | 1 镜（Qwen 双人合成） | EP03 烧烤摊 |
| 多镜切换 | 多场景/多情绪转折 | 3-5 镜 | — |

单镜头长镜头仅需 1 张 Qwen 源图 + 1 段 Wan I2V，流程最短。

## 双人场景（说话者+听众）

Qwen 三参考：角色A(说话者) ref1 + 角色B(听众) ref2 + 背景 ref3。prompt 要点：
- 左右平等分坐，避免上下级姿态
- 听众侧身朝向说话者，"手托下巴听""会意笑容"
- 只生成说话者配音，听众无声（视觉点缀）

## 角色设计教训

**社会/江湖气质**（烧烤摊、劝酒等）：显式描述 板寸头(buzz cut)、金链子(gold chain)、香烟(cigarette)、粗犷五官(rough features)。不加这些词→默认厚道老实脸。

**平等朋友关系**：用户反感"大哥小弟"模式。用"老朋友""buddy""equal relationship"等词，两人年龄外观相近。

## 配音

### EdgeTTS 长文本
长文本可能报 `UnboundLocalError: cannot access local variable 'audio_file'`。解决：
- 加 `--rate=+5%` 缩短输出时长
- 仍失败则分段生成后 ffmpeg concat

### 语音转录+校正
- Whisper medium 模型转中文语音（small 错字多）
- 转出后**必须让用户逐句校正**（容易有同音错字如"你们→你""关起来→端起来"）
- 校正后回写到 script.md

1. **视频分析**: Qwen3VL llama-server 分帧分析 → 提取故事线 + 画面特征
2. **分镜脚本**: 5镜10秒，每镜景别/字幕/表情
3. **源图生成**: Flux 背景+人物参考 → Qwen 三参考合成 5 镜源图
4. **视频生成**: Wan 2.2 I2V 单帧，16fps
5. **配音**: EdgeTTS 中文女声，ate/atch 情绪调节
6. **合成**: ffmpeg concat + adelay + 字幕烧录

## 关键 Pitfalls

### 表情类源图
- **杜绝大颗泪珠**: "眼泪滑落""泪珠"→Qwen 生成卡通泪。改"眼眶微红""含着泪光""泪痕"
- **微笑要自然**: 避免"苦笑"，用"无奈的释然微笑""认命的自嘲"
- **表情递进**: 5镜按情绪递进排列（困→得意→撒娇→委屈→释然），相邻镜头表情变化不宜过大

### 背景
- **室内夜景默认偏暗**: Flux 需显式写 "warm cozy bright""bright enough to see details"
- **床上场景**: 前景留空给人物，背景中床头灯/枕头/被子清晰可见

### 视频
- **Wan length 参数**: `WanImageToVideo` 节点 `length` 按 秒×16fps 手动设置
- **单帧 I2V 即可**: 床上固定镜头动作微小，不需要首尾帧

### 配音
- Shot 02（得意）无字幕 → 短语气词 "哼"
- 语速不匹配时用 atempo 拉伸（如 2.45s 音频 → 2.13s 视频 = atempo=1.15）
- EdgeTTS rate/pitch 参数调节情绪（如撒娇降速 -15%，委屈降 pitch -10Hz）

## 多角色街头采访模式（EP04）

多段式采访段子，同一记者反复出现，每段换一个受访路人。

### 角色设计
- **记者**：统一角色，出现在所有镜头中。Flux 生成时用 studio/纯色背景，不能在角色图上出现街道背景（会和 Qwen 三参考的 BG 冲突）
- **受访路人**：每段不同角色（大妈、小哥、大叔）。同样纯色背景
- **背景**：单独生成街道图，复用所有镜头

### 背景迭代要点
- 单边人行道，不要两边街道（显式写 "single sidewalk, one side only"）
- 路面（车道）占比小，人行道为主（"wide sidewalk dominating foreground, narrow road"）
- 地面不要太多，多留背景（"ground only bottom third"）
- 镜头高度与人眼齐平（"eye-level shot"）
- 不要路人、不要车（正负向都强调）

### 分镜
每段 12-14s（192-224f），多段 ffmpeg concat 拼接。配音：首段复用原音频，后续段 EdgeTTS 补。

## 项目模板

```bash
mkdir -p project/{_resources/{comfy_ui_api,shared/{characters,backgrounds,voices},scripts},ep01/{prompts,workflows,source,video,voice,bgm,final}}
cp happy_children/_resources/comfy_ui_api/* project/_resources/comfy_ui_api/ -r
cd project && git init && git add -A && git commit -m "🎬 项目初始化"
git remote add origin git@github.com:toponsky/<repo>.git && git push -u origin master
```
