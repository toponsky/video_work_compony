---
name: comic-drama-pipeline
description: AI漫剧制作管线 — Flux.2-Klein + Qwen三参考 + Wan 2.2 GGUF + IndexTTS2 完整生成工作流
triggers:
  - 漫剧
  - 视频生成
  - 分镜
  - 风格锚定
  - 人物设计
  - 配音
  - 声音克隆
  - 场景图
  - 源图
---

# AI漫剧制作管线

基于 ComfyUI 技术栈的完整漫剧生成工作流。从零生成动画片。

## 七步流程总览 🎬

```mermaid
graph LR
    A[1.剧本] --> B[2.分镜]
    B --> C[3.源图]
    C -->|审图| D[4.视频]
    D --> E[5.配音]
    E --> F[6.BGM]
    F --> G[7.拼接+上传]
```

| 步骤 | 环节 | 工具 | 产出 | 审查 |
|:--:|------|------|------|:--:|
| 1 | **剧本** | 手写 + AI 可行性评估 | 分镜表 + 对白 | 👤 |
| 2 | **分镜** | 按角色拆镜头 | 每镜景别/时长/动作 | 👤 |
| 3 | **源图** | Flux 人物+道具 / Qwen 三参考 场景图 | 1280×720 PNG | 👤 ⚠️ |
| 4 | **视频** | Wan 2.2 GGUF I2V 4步加速 | 16fps MP4 | 👤 |
| 5 | **配音** | IndexTTS2（回退 EdgeTTS） | 每镜台词 WAV/MP3 | — |
| 6 | **BGM** | Ace-Step 1.5 柔和背景音乐 | 30s MP3 | — |
| 7 | **拼接上传** | ffmpeg concat + adelay + amix → NAS | 成品 MP4 | 👤 |

**⚠️ 源图审图硬性要求** 🌟🌟 — 两步审图，缺一不可：
1. **助手初审**：用 `qwen3-vl-local` skill 的**提示词反推工作流**（Qwen3.5-27B 通过 ComfyUI，用户指定）或 llama-server（Qwen3VL-8B, ~3s/张），Yes/No 问卷式检查：景别是否正确？角色是否可见？站姿是否挺直？手势是否对？全部 yes 才进入下一步。自审流程见 `qwen3-vl-local` skill 的「自审工作流」节。
2. **用户复审**：助手初审通过后，**必须等用户亲自审查确认**，才能跑视频。不跳过用户审图环节。

- **禁止用云 Vision API**（频繁 503），始终用本地 Qwen3VL llama-server（Windows :8080）
- 第 3 步**先检查已有资产**，能复用的角色/背景不重复生成
- 第 5 步 IndexTTS2 节点常挂 → 直接切 EdgeTTS，不浪费时间排查
- Wan 提示词**不要用 ChatGPT 增强**（实测无效），写清楚动作即可

**项目仓库**: `git@github.com:toponsky/happy-children.git`（本地 Pi5: `/home/pi5/ai_cartoon/happy_children/`）
**模板来源**: `/home/pi5/YubAI-DramaFlow/`（仅作工作流模板参考，不推送至此）

**⚠️ 每次做漫剧必须先加载本 skill（`skill_view comic-drama-pipeline`），再加载 `comfyui` skill。按七步流程走，不跳步。**
**⚠️ 每集独立，不串问题** — 某集出现的特定 bug（如 EP03 白车）不自动适用于其他集。新集开始不要先入为主检索旧集问题并套用。先确认新集的实际状况再做诊断。（`skill_view comic-drama-pipeline`），再加载 `comfyui` skill。图片质量检查时加载 `qwen3-vl-local` skill（本地 Qwen3VL 替代云 Vision）。按五阶段流程走，不跳步。**

## 核心工具链（当前真实管线）

| 环节 | 工具 | 工作流文件 | 规则 |
|------|------|-----------|------|
| **人物/道具** | Flux.2-Klein 文生图 | `我的工作流/Flux.2-Klein-文生图.json` | 独立角色、道具用 Flux。⚠️ 2026-08 起模型是 **GGUF 版**（`models/unet/Flux/Flux.2-Klein/flux-2-klein-9b-BF16.gguf`），API 提交必须用 `UnetLoaderGGUF`+`CLIPLoader(flux2)`+`VAELoader` 三节点，旧 `FluxLoader` 报 `value_not_in_list`；详见 `references/flux-klein-api-workflow.md` |
| **人物/道具（快速备选）** | Z-Image Turbo 文生图 | 用户提供 `z_image 文生图.json` | 8 步快速出图（比 Flux 28 步快），1024×1024 方形默认；质量略逊，角色卡正式版仍优先 Flux。节点：UNETLoader(z_image_turbo_bf16)+CLIPLoader(qwen_3_4b, type=lumina2)+ModelSamplingAuraFlow(shift=3)+KSampler(8步 res_multistep)。详见 `references/z-image-txt2img-workflow.md` |
| **场景图** | Qwen-Image-Edit 三图参考 | `我的工作流/Qwan-Image-三图参考图生图.json` | 多角色+背景场景用三参考 |
| **视频** | Wan 2.2 GGUF I2V 4步加速 | `阿硕进阶工作流/031)Wan2.2全系列/wan2_2_14B_I2V _4步加速.json` → skill 模板 `templates/wan22-4step-i2v-template.json` | 16fps，双KSamplerAdvanced(0→2, 2→10000)，**提交前必改 frame_rate=16** |
| **视频（H3 首选 2026-08+）** | MiniMax H3 fl2va/ref2va | `D:\\MinimaxH3\\video_minimax_h3_{i2v,r2v}.json`（Windows 官方模板） | 768短边≤1344, 24fps≤15s, **原生音频**；模型齐零下载；⚠️ API 提交必须用 UI Export (API) 格式（width/height/length 走节点链接），直接传数值报 `tuple index out of range`；模板 UNETLoader 文件名缺 `pruned` 需重选；详见 `minimax-h3-prompt` skill + `references/minimax-h3-video-workflow.md` |
| **视频超分（H3 后必做 2026-08+）** | SeedVR2 VideoUpscaler 3B | 用户导出 API 版 `SeedVR2_HD_video_upscale (1).json`（无 torch.compile） | H3 输出 736×416 → **1910×1080**；batch_size=33, resolution=1080, temporal_overlap=3；**删 JoinImageWithAlpha**（alpha 必填坑）；详见 `minimax-h3-prompt` skill §8 |
| **视频（首尾帧）** | Wan 2.2 首尾帧 I2V | `wan2.2 首尾帧 图生视频.json` → skill 模板 `templates/wan22-firstlast-i2v-template.json` | WanFirstMiddleLastFrameToVideo, steps=6(0→3/3→1000), simple/beta |
| **配音** | IndexTTS2 声音克隆 | `阿硕进阶工作流/010)TTS文本转语音/Index-TTS2_自定义音色声音克隆.json` | 真实人声参考，AI合成音不行 |
| **质检** | Qwen3VL 本地视觉 | `qwen3-vl-local` skill（llama-server 或 ComfyUI） | 源图/视频逐帧审阅；始终用本地，云 Vision API 已弃用 |
| **合并** | ffmpeg（Pi5 本地） | 命令行 | concat + adelay + amix + BGM |

**⚠️ 旧管线（BERNINI + LTX 2.3 + smoothMix + FaceDetailer）已废弃。翻拍换脸模式不常用，见 `references/legacy-bernini-ltx.md`。**

## 源图生成决策

```
需要生成什么？
├─ 人物参考图（正面照）  → Flux.2-Klein
├─ 道具参考图（白底孤立）→ Flux.2-Klein  
├─ 场景图（多角色互动）  → Qwen 三图参考
│   ├─ 参考图1 = 角色A
│   ├─ 参考图2 = 角色B（或道具）
│   └─ 参考图3 = 背景
└─ 场景图（单角色简单）  → Flux.2-Klein 也可
└─ 一次性图片/随手图（非角色卡，无需一致性，如"哆啦A梦/河马跳舞"）→ Qwen-Image-Edit 纯文生图（~20-30s/张，中文 prompt 可渲染中文文字；详见 `references/qwen-image-edit-txt2img.md`）
```

---

## 项目管理：YubAI-DramaFlow 五阶段流程

**每个新项目必须按这五阶段走，每阶段结束自检。不要跳过。**

| 阶段 | 名称 | 任务 | 输出 | 自检 | 审查 |
|------|------|------|------|------|------|
| 1 | **故事层** | 创意→剧本 | 故事大纲 + 剧本 | AI可行性评估（必做！） | 👤 等用户确认剧本 |
| 2 | **风格层** | 定义视觉风格 | 风格锚定提示词 + 参考图 | 风格统一验收 | （沿用已有项目可跳过） |
| 3 | **设计层** | 人物+道具+场景 | 参考图 + 提示词库 | 资产库验收 | （新项目才需） |
| 4 | **分镜层** | 剧本→分镜表 | 分镜表 + 台词 | 每镜画面描述+时长 | 👤 等用户确认分镜 |
| 5 | **视频层** | 生成+拼接+配音 | 最终成片 | 成片质量验收 | 👤 每步源图/视频/配音输出后等审查

**模板位置**: `/home/pi5/YubAI-DramaFlow/templates/`

| 模板 | 用途 | 阶段 |
|------|------|------|
| `AI可行性评估模板.md` | 评估剧本 AI 生成难度 | 阶段1 |
| `故事大纲模板.md` | 故事结构 | 阶段1 |
| `剧本格式模板.md` | 标准剧本格式 | 阶段1 |
| `风格定义模板.md` | 视觉风格锚定 | 阶段2 |
| `人物设计模板.md` | 角色外观设计 | 阶段3 |
| `场景设计模板.md` | 场景设计 | 阶段3 |
| `分镜表模板.md` | 镜头分镜 | 阶段4 |

### 阶段1 必做：AI 可行性评估 ⚠️

**进入设计前必须完成**。评估维度：

| 维度 | 检查项 | 达标线 |
|------|--------|--------|
| 人物 | 主角单人镜头占比 | >60% |
| 场景 | 场景数量 | 5分短剧≤5个 |
| 动作 | 无复杂动作 | 打斗/舞蹈=🔴 |
| 运镜 | 固定镜头优先 | 快速运镜=慎用 |

**综合评分**: 4-5分🟢通过 / 2-3分🟡需优化 / <2分🔴重新设计

**⚠️ 故事从简原则**：用户偏好极简剧情。能用一个人物讲完绝不用两个；能用三个镜头绝不用五个。AI漫剧的核心是角色对镜头独白/互动，不是复杂叙事。先写极简版，用户如果要加再加。

**⚠️ 纯搞笑/儿童向短片优先做「无对白」** 🌟🌟 — 剧本阶段就默认无对白（动作 + 表情 + 音效 + 字幕式感叹词），这是绕开 H3 多人台词声音归属必错（pitfall 67）的唯一彻底解法，且"搞笑可爱"本来就靠夸张动作就够。写剧本时按"每镜一个视觉笑点"组织（弹飞/踩扁/拧成麻花/被自己咬到/假装睡），再配一条一句话故事线串起来。用户说要"无对白、搞笑、夸张"时不要再提议台词，成片音频 = H3 环境音降 0.5 + Ace-Step 搞笑 BGM；H3 提示词写清 `no talking, mouths closed` 防它自己生成乱语音轨。

### 阶段进度追踪

每个项目在 `02-storyboard/` 下创建进度文件：

```markdown
## 项目: Happy Children EP01
- [x] 阶段1: 故事层 — 剧本完成
- [x] 阶段2: 风格层 — Pixar 3D, 暖色调
- [x] 阶段3: 设计层 — R1 Michael, R2 王奶奶, R9 Shane
- [x] 阶段4: 分镜层 — 12镜, 约60秒
- [ ] 阶段5: 视频层 — Shot 01-12 视频生成 + 配音 + 拼接
```

```bash
mkdir -p project/_resources/{comfy_ui_api,shared/{characters,backgrounds,voices},scripts}
mkdir -p project/ep01/{script,prompts,source,video,voice,bgm,final}
```

- `_resources/shared/characters/` — 跨集复用角色参考图（R1_Michael.png 等）
- `_resources/shared/backgrounds/` — 跨集复用背景图（R7_street_bg.png 等）
- `_resources/shared/voices/` — 声音克隆参考音频
- `epXX/prompts/` — **每集提示词归档**（`source.md` + `video.md`），避免散落在 /tmp payload JSON 中
- `epXX/source/` — Qwen 三参考/Flux 源图
- `epXX/video/` — Wan I2V 生成的动画片段
- `epXX/voice/` — 配音 WAV/MP3
- `epXX/bgm/` — Ace-Step BGM
- `epXX/final/` — ffmpeg 合成成品 + 上传 NAS

**⚠️ 新集开始先检查 `_resources/shared/`**：角色/背景/参考音频已存在就复用，不要重复生成。

## 项目目录（Happy Children 项目）

当前项目目录: `/home/pi5/ai_cartoon/happy_children/`

```
happy_children/
├── PIPELINE.md               ← 七步制作流程手册（项目自包含）
├── .gitignore                ← 排除 *.png *.mp4 *.wav 等二进制大文件
├── _resources/               ← 跨集共享工具/模板/资产
│   ├── comfy_ui_api/         ComfyUI API JSON 模板（Qwen/Wan/Flux/Ace-Step/IndexTTS2）
│   ├── shared/               # 角色/背景/声音/skill参考文档
│   │   ├── characters/       R1_michael R2_grandma R3~R6道具 R9_shane R10_luke R11_fireman_sam R12_firetruck
│   │   ├── backgrounds/      R7_street_bg firestation_bg
│   │   ├── voices/           各角色声音克隆参考音频
│   │   ├── skill-references/ 技术参考文档（24篇）
│   │   ├── skill-scripts/    工具脚本（prop合成等）
│   │   └── skill-templates/  工作流模板
│   └── scripts/              提交/监控/修复脚本（16个）
├── ep01/
│   ├── script.md
│   ├── workflows/            Wan API JSON
│   ├── source/               10张源图
│   ├── video/                10段动画
│   ├── voice/                配音
│   ├── bgm/                  Ace-Step BGM
│   └── final/                14版成品 MP4
└── ep02/
    ├── script.md
    ├── prompts/              source.md + video.md
    ├── workflows/            Qwen+Wan+BGM API JSON
    ├── source/               9张源图
    ├── video/                5段动画
    ├── voice/                Shane配音
    ├── bgm/                  Ace-Step BGM
    └── final/                成品 MP4
```

**⚠️ 新集开始先检查 `_resources/shared/`**：角色/背景/参考音频已存在就复用，不要重复生成。

NAS: Synology `192.168.178.20`，SSH 用户名 **`toponsky`**（小写，免密；scp 必须 `-O`）。AI 漫剧归档: `/volume1/photo/孩子们的表演/2026/ai_cartoon/<epXX>/`（2026-08 EP06 实测归档位）。旧路径 `n8n_workflow/output/happy_children/` 仍可用。

**新集模板**: 
```bash
EP=ep03
mkdir -p $EP/{prompts,workflows,source,video,voice,bgm,final}
```

---

## 提示词工场：按模型填模板 🌟

**核心原则：每个模型有专属语法。不要跨模型混用。**

### 全局风格锚定（所有 prompt 第一行必须包含）

**Pixar 3D 动画风格（漫剧默认）：**
```
Pixar-style 3D animation, warm morning sunlight, vibrant colors, 1280x720, high quality
```

**真人写实风格（真人素材改编项目）：**
```
Realistic photography, [氛围描述], photorealistic, high quality, detailed, 1280x720
```
使用真人写实风格时：
- Flux 源图用 `Realistic photography` 开头，不用 Pixar-style
- Qwen 三参考 prompt 用中文描述真实场景，不用"Pixar风格3D动画"
- Wan 视频 prompt 去掉 Pixar-style，用 `Realistic video, [动作描述], natural motion`
- 负向 prompt 加 `cartoon, anime, 3d render` 防止动漫化

### Flux.2-Klein 文生图提示词

**语言**: English（中文理解差）
**结构**: `[风格锚定] + [主体描述] + [服装CAPS] + [光线/氛围] + [镜头景别]`
**Negative**: `no woman, no girl, no female, no swimsuit, blurred, low quality, bad anatomy, watermark, text`

| 场景 | 模板 |
|------|------|
| 人物正面 | `Pixar-style 3D animation, [角色描述], facing camera, neutral expression, BRIGHT RED HOODIE, blue jeans, even lighting, high quality character reference, 1280x1664` |
| 人物背面 | `Pixar-style 3D animation, back view of [角色描述], his back facing the camera, BRIGHT RED HOODIE, blue jeans, [环境], warm morning light, 1280x720` |
| 道具白底 | `Pixar-style 3D animation, isolated [道具] on pure white background, product photography, studio lighting, centered, 1280x1280` |
| 远景人物 | `Pixar-style 3D animation, wide shot, [角色] is a small distant figure in the center of [环境], [光线], 1280x720` |

**⚠️ Flux 专属坑**:
- 颜色用大写锁定：`BRIGHT RED HOODIE`
- close-up→面部过大，用 `medium shot showing upper body, natural composition, not too tight`
- 背对镜头必须在正面 prompt 写 `back view, back facing camera`，负面加 `facing camera, front view`
- steps≥25，guidance=3.5

### Qwen-Image-Edit 2511 三图参考提示词

**语言**: 中文（效果更好）
**结构**: `图像3的[背景]上，图像1中的[角色A][位置][动作]。图像2中的[角色B][位置][状态]。保持图像1[角色A]面部和[服装]。保持图像2[角色B]面部、衣服和[特征]。完全保留图像3[背景]。`
**参数**: steps=8, cfg=1.0, denoise=1.0 (搭配 Lightning 4-step LoRA)

| 场景 | 模板 |
|------|------|
| 两人物+背景 | `图像3的[地点]上，图像1中的[角色A][动作/姿态]，[位置描述]。图像2中的[角色B][状态]，[位置描述]。[角色A]不在[错误位置]。保持图像1[角色A]面部和[服装]。保持图像2[角色B]面部、衣服和[特征]。完全保留图像3[背景]。` |
| 远景单人 | `图像3的[地点]远景，图像1中的[角色]站在远处，小小的身影，[朝向]。这是远景镜头，[角色]在画面中占比很小。保持图像1[角色]的面部和[服装]。完全保留图像3[背景]。` |
| 单人挺直站姿 | `图像3的[地点]上，图像1中的[角色]笔直地站在[位置]，[朝向]。腰背挺直，站姿端正挺拔，双肩平齐。身体没有前倾没有弯腰。保持图像1[角色]面部和[服装]。完全保留图像3[背景]。` |
| 背对镜头 | `图像3的[地点]上，图像1中的[角色]背对镜头，[动作]。保持图像1[角色]面部和[服装]。完全保留图像3[背景]。` |

**⚠️ Qwen 专属坑**:
- 远景必须写 "站在远处""小小的身影""远景镜头"，否则人物太大
- 站姿必须写 "腰背挺直，身体没有前倾没有弯腰"
- 显式否定错误位置："[角色]不在[错误位置]"
- 三句"保持"收尾：保持图1+保持图2+完全保留图3
- **画面中每个出镜角色必须有角色卡参考（EP09 a3_s04 实测）** 🌟 — 三参考只有 3 个槽位，但场景里每个需要一致性的角色（尤其台词角色/被救角色）都必须占一个槽。EP09 a3_s04（消防员把孩子递给老板娘）用了 FF+RESTAURANT+BABY 三参考，**老板娘不在参考里** → Qwen 自由发挥生成"多余的妇女"，用户当场否决"老板娘换人，应该保持一致"。修复：参考改为 FF+BOSS+BABY（老板娘角色卡进参考）。规则：prompt 里点名的每个角色，参考图必须包含其角色卡；槽位不够时（>3 角色）改用 ref2va 多参生视频直出（见 minimax-h3-prompt）
- **背景自带的结构元素必须显式点名位置（EP09 a2_s02c 实测）** 🌟 — 源图/背景参考图里有滑杆、梯子等结构元素时，prompt 只说"从滑杆滑下"不够——Qwen 会在画面右侧**另造一根新杆**而不是用背景中央那根。修复：点名"从车库中央那根金属滑杆上滑下，右侧没有其他杆子或梯子"。规则：结构元素动作（滑/爬/挂）必须写"从背景中[位置]的那根[元素]"+ 否定新增（"画面中没有其他杆子/梯子"）。**背景资产本身不对时先改背景再出人物**：用户"先更改背景图，把左侧的铁柱子改成 sliding pole，然后再生成消防员从那个 pole 上滑下来"——用 Qwen 编辑原背景图生成修正版（garage_v2），再以修正版作 ref3 出人物场景，两步走，不要一步硬拗
- **背景内嵌道具的跨镜一致性：复用已审查背景图，不用独立道具卡（EP09 a3_s01a 实测）** 🌟🌟 — 场景里出现的道具如果**已经在某张已审查背景里内嵌过**（如 garage 背景里的红色泵浦消防车），新镜头要复用该道具时（消防车停在店铺前），必须**用那张背景图作参考**（prompt 写"造型与图像2车库中那辆完全一致：红色车身、白色条纹、车顶红蓝警灯"），**不要用独立道具卡**——独立道具卡是另一个造型（EP09 用了云梯车卡 → 与出警那辆泵浦车不一致，用户否决"消防车不一致"）。规则：道具外观的权威来源 = 它第一次通过审查的那张图；跨镜引用时锁定同一张参考，道具卡只在无背景内嵌/需特写时独立生成。**⚠️ 即使参考图对了，Qwen 仍会摆错空间关系（EP09 a3_s01a 三轮迭代实测）** 🌟 — 用已审查背景图作 ref 后，Qwen 仍连续三轮摆错：① 着火点跑偏（火在"车库门"不在餐馆厨房窗，元素错位像拼贴）→ 修复：**用 a3_s01 已通过的那张源图作 ref1/ref3**（场景+着火点位置已被用户认可），不要用最初的背景资产图；② 消防车贴着店铺/停在店铺里 → 显式写"停在店铺前方的街道马路上，与店铺隔着马路，店铺在画面右侧，消防车在街道中央偏左"；③ 车身侧面对镜头 → 显式写"斜向停放，车头朝向镜头方向，能看到车头正面、前挡风玻璃和车顶警灯"。规则：**Qwen 合成"已审查场景 + 新元素"时，场景侧参考用已通过的源图而非原始背景资产，新元素的空间位置/朝向必须逐项点名（隔着马路/车头朝镜头/着火点在厨房窗），不能只写"停在店铺前"**。空间关系迭代成本高，第一版就把位置朝向写死
- **多角色场景两段式：干净背景源图（无人物）+ H3 ref2va 补人物（EP09 用户指定）** 🌟🌟 — 场景角色 >3 个、Qwen 三参考塞不下时，用户方案（原话）："图片就是消防车停在店铺前边就行。h3生成视频的时候，把消防员加进去参考图" / "你生成一个店铺冒烟，没有火的背景，然后在h3做视频的时候，加入消防员，孩子和老板娘"。做法：① 源图只出**纯场景/背景**（无人物，Qwen 三参考或 Flux）；② H3 用 **ref2va 4 参考**直出（背景图 + 各角色卡作 ref_images），人物在视频层合成。好处：绕开 Qwen 三参考"多角色互相污染/换人"的老问题，人物一致性由角色卡直控。ref2va 细节见 `minimax-h3-prompt` skill
- **★ 判据：同一批静帧反复出现「孩子换脸／多加一个／同一个孩子出现两次」→ 整批改走 ref2va + 逐角色卡，别再调 Qwen prompt** 🌟🌟 — 实测 3 个孩子 + 背景（4 个元素）：把「各角色卡 PIL 拼板」当第三槽，Qwen 仍会把第三个孩子画成第四个、把同一张脸复刻两次、甚至换成完全不同的族裔脸（用户否决：「这几针都孩子长相都不对…按照片长相做」）。可靠做法：① **复用上一集已审查通过的单角色卡**（一人一张，脸就是照片做的），H3 ref2va 四槽 = 背景/道具 + 角色A + 角色B + 角色C（模板节点 `137/139/140/141`，`ref_images.ref_image_N`）；② subject_definitions 逐人写 `is X from <Picture N>, preserved exactly` + `a DIFFERENT child from <Subject N>`，retention_analysis 写 `exactly three children, no duplicated child, no fourth child`；③ **降低单帧角色数是治重复的另一个杠杆**：修道具的镜只拍帮手不拍孩子、送礼镜只拍手、观望镜只拍背影；④ 换方案后不要再混跑 Qwen 静帧，纯场景镜（降落/焊接/升空）继续 i2v。

### Wan 2.2 GGUF I2V 图生视频提示词

**语言**: English
**结构**: `[风格锚定] + [人物]在源图中的[动作]，持续[描述运动]。No other people, only the character.`
**参数**: 16fps, 双KSamplerAdvanced(start=0→2/2→10000), cfg=1.0

| 场景 | 模板 |
|------|------|
| 走路 | `Pixar-style 3D animation, [角色] walking toward the camera on [环境]. Smooth confident stride, arms swinging gently in sync with each step, posture upright, walking in a straight line. Mouth firmly closed, not speaking, no facial movement. Only walking motion. No limp, no stagger. Warm morning sunlight. No other people.`

**Wan 负向 prompt 标准模板**（所有镜头共用基础 + 按需扩展）：

```
基础: blurry, distorted, low quality, bad anatomy, ugly, deformed, extra limbs,
      jittery, body swaying, rocking, leaning, slouching, shaking,
      text, watermark, woman, female, swimsuit, motionless, still

走路镜头追加: talking, speaking, mouth moving, mouth open, lips moving, lip sync,
              lip movement, facial animation, jaw moving, articulation, chatting,
              words, singing

对话镜头追加: (不加嘴部禁用词)
``` |
| 站立说话 | `Pixar-style 3D animation, [角色] standing on [环境], talking with a warm smile, slight natural head movement. Mouth moving naturally while speaking, gentle lip sync. His posture remains straight and confident throughout. Warm sunlight. No other people.` |
| 奔跑 | `Pixar-style 3D animation, [角色] seen from behind running toward [目标] in the distance on [环境]. Natural running motion, arms pumping, smooth stride. Warm morning sunlight. No other people.` |
| 敬礼 | `Pixar-style 3D animation, [角色] raising right hand to salute, smooth arm movement, standing at attention on [环境]. Posture straight and confident throughout. Warm sunlight. No other people.` |

**⚠️ Wan 专属坑**:
- 走路 80f 不够→112f（7秒），否则一瘸一拐
- 视频时长≠帧数/fps，拼接前必须 ffprobe
- GGUF 干净无泳装，但也别写 "woman/female" 相关
- **不要用 ChatGPT/GPT 增强 Wan prompt** 🌟🌟 — 实测 GPT 版效果不如手写版。Wan I2V 是图生视频，源图决定 80%+ 视觉内容，prompt 只管运动描述。GPT 加的视觉细节（光照、阴影、纹理、运镜）Wan 改不了，甚至可能误导（如 "camera zooms in" — Wan 镜头固定）。写清楚动作即可：smooth stride, posture straight, no limp, no swaying。

### 角色/人物参考图必须纯色背景 🌟🌟 (Pitfall #52)

**Qwen 三图参考合成时，角色参考图如果有场景背景（街道、室内等），会与参考图3（场景背景）冲突**，导致画面杂乱、背景合成失败。Flux 生成角色正面参考图时：

- **正向必须写**：`studio lighting, clean plain light grey background`（不是 "standing on a street"）
- **负向必须加**：`street, building, outdoor, background scene, complex background`
- 纯灰/纯白背景的角色图作为 ref1/ref2，场景背景作为 ref3

错误示例：`Realistic photography, Chinese man standing on a city street...` → 人物自带街道背景
正确示例：`Realistic photography, Chinese man, studio lighting, clean plain light grey background...`

此规则适用于所有需要 Qwen 三参考合成的项目（漫剧、翻拍等）。

生成前逐条对照：

- [ ] 风格锚定在第一句
- [ ] 服装颜色 CAPS（Flux）/ 显式描述（Qwen）
- [ ] 背对镜头→正面 prompt 写 "back view" 或 "背对镜头"
- [ ] 远景→写 "小小的身影" 或 "small distant figure"
- [ ] 站姿→写 "腰背挺直""posture straight"
- [ ] 走路→写 "smooth stride, no limp, no stagger"
- [ ] Negative 包含 `no woman, no female, no swimsuit`
- [ ] Prompt 语言匹配模型（Flux/Wan→English, Qwen→中文）

所有镜头统一用 Wan 2.2 I2V。首选 GGUF 模型（干净无泳装），GGUF 缺失时用 safetensors smoothMix。

**safetensors 版 API payload（GGUF 缺失时的替代）**：
- 模型加载：`UNETLoader`（非 UnetLoaderGGUF），path: `Wan2.2\smoothMixWan2214BI2V_i2vV20High.safetensors` / `...Low.safetensors`
- 不需要 LoRA 节点
- `ModelSamplingSD3` → `KSamplerAdvanced` 链路与 GGUF 版相同
- Latent 用 `WanImageToVideo`（非 EmptyARVideoLatent），输出 positive/negative/latent 三路
- 加入 `ImageResizeKJv2` 统一分辨率（keep_proportion=stretch, crop_position=center）
- 完整 payload: 见 `/tmp/submit_wan3.py`（ep05 验证通过，8/8 成功提交）

| 参数 | 值 | 说明 |
|------|-----|------|
| 模型 | `Wan2.2-I2V-A14B` GGUF Q8_0 (HighNoise + LowNoise) | 双模型，`models/diffusion_models/Wan2.2/I2V/` |
| LoRA | `high_noise_model.safetensors` + `low_noise_model.safetensors` | 4步加速必需，strength=1 |
| 采样 | 双 KSamplerAdvanced：0→2 (enable) + 2→10000 (disable) | steps=4 总, cfg=1.0, euler/simple |
| fps | 16 | VHS_VideoCombine，**模板原值 72.33 必须改** |
| crf | 24 | VHS_VideoCombine |
| 分辨率 | 1280×720 | ImageResizeKJv2 → WanImageToVideo |
| 帧数 | 秒×16 | 4s=64f, 5s=80f, 7s=112f, 15s=240f |
| shift | 5.0 (高噪) / 4.99 (低噪) | ModelSamplingSD3 |
| cfg | 1.0 | 双 KSampler 都是 1.0 |

**工作流文件**: `阿硕进阶工作流/031)Wan2.2全系列/`（GGUF+LoRA 变体）

## Wan 工作流选择规则 🌟

三个 Wan I2V 模板，按镜头复杂度自动选择。模板都在 `_resources/comfy_ui_api/wan22-firstlast/` 和 skill `templates/`。

| 工作流 | 锚点 | 适用场景 | 稳定性 |
|--------|------|----------|--------|
| **单帧 I2V** | 1（起点） | 固定镜头说话、简单站立 | ⭐⭐ |
| **首尾帧 I2V** | 2（起+终） | 走路、移动、走位变化 | ⭐⭐⭐ |
| **首中尾帧 I2V** | 3（起+中+终） | 转身、场景跨度大、复杂走位 | ⭐⭐⭐⭐ |

**决策树**：
```
有走位/移动？
├─ 没走位（固定位置说话/站立） → 单帧 I2V
└─ 有走位
   ├─ 简单直线（走向镜头/走远） → 首尾帧 I2V
   └─ 复杂走位（转身、折返）   → 首中尾帧 I2V
```

**首尾帧参数**：`WanFirstMiddleLastFrameToVideo`, mode=NORMAL, steps=6, simple(0→3)+beta(3→1000), 帧数=秒×16+1
**加中间帧**：新增 LoadImage+ImageResizeKJv2 → 连 `middle_image`

**⚠️ 不要用 smoothMix**（社区微调模型，会随机生成泳装美女）。GGUF Q8_0 干净无污染。

**⚠️ Wan I2V 无法做多人交替对话（Pitfall #53）** 🌟🌟 — 单帧 I2V 只能从一张源图推演运动，**不会切换说话者**。多人对话/采访场景中，Wan 只会让一个人动嘴说话，另一个人保持静止。无递话筒、无眼神交流、无自然互动动态。在 EP04 实测中，5 段 Wan 视频（记者+不同被采访者）全部失败：只有记者嘴动，被采访人静止，麦克风有运动模糊。

**解决方案**：多人对话场景用 SCAIL2 换人管线（原视频驱动 + SAM3 跟踪 + SCAIL2 换人），保留原视频的自然对话动态、口型同步、肢体互动。Wan I2V 仅适合单人独白、简单站立、走路等单人运动场景。

**⚠️ 视频实际时长 ≠ 帧数/fps** — VHS 输出比理论值短（80f→4.81s 非 5.0s）。拼接配音前必须 `ffprobe` 逐镜实测时长计算 adelay。详见 `references/audio-sync-recalculation.md`。

---

## 管线流程

### Phase 0: 项目初始化

```bash
# 每集独立目录 + 共享资产
mkdir -p project/_resources/{comfy_ui_api,shared/{characters,backgrounds,voices},scripts}
mkdir -p project/epXX/{prompts,workflows,source,video,voice,bgm,final}

# Git 版本管理 — 排除二进制大文件，只追踪代码/文档/JSON
cat > project/.gitignore << 'EOF'
*.png
*.mp4
*.wav
*.flac
*.mp3
*.ogg
*.jpg
*.jpeg
*.gif
*.webp
EOF

cd project && git init && git add -A && git commit -m "🎬 项目初始化"
```

**目录结构**：
| 目录 | 内容 | 生命周期 |
|------|------|----------|
| `_resources/shared/characters/` | 角色参考图 | 跨集复用 |
| `_resources/shared/backgrounds/` | 场景背景图 | 跨集复用 |
| `_resources/shared/voices/` | 声音克隆参考音频 | 跨集复用 |
| `_resources/comfy_ui_api/` | ComfyUI API JSON 模板 | 跨集复用 |
| `_resources/scripts/` | 提交/监控/修复脚本 | 跨集复用 |
| `epXX/script.md` | 剧本+分镜表 | 每集 |
| `epXX/prompts/` | `source.md` + `video.md` 提示词归档 | 每集 |
| `epXX/workflows/` | ComfyUI API JSON payload 存档 | 每集 |
| `epXX/source/` | Qwen/Flux 源图 PNG | 每集 |
| `epXX/video/` | Wan I2V 动画 MP4 | 每集 |
| `epXX/voice/` | 配音 WAV/MP3 | 每集 |
| `epXX/bgm/` | Ace-Step BGM MP3 | 每集 |
| `epXX/final/` | ffmpeg 合成成品 + NAS 上传 | 每集 |

**⚠️ 新集开始先检查 `_resources/shared/`**：角色/背景/参考音频已存在就复用，不要重复生成。
**⚠️ 扁平旧结构（`00-characters/` `05-source/`）已废弃** — EP01-02 已迁移到新结构。

### Phase 1: 风格定义（必做）

参考 `YubAI-DramaFlow/templates/风格定义模板.md`：

1. **选择主风格** — 日漫/仿真人/CG/国风等
2. **生成风格锚定提示词** — 中英文各一份，每次生图/生视频必须包含
3. **准备风格参考图** — 至少3张

输出到 `project/00-style/style-anchor.md`

### Phase 2: 人物 & 道具 & 场景设计

#### 2a. 清单梳理（先列后跑）

确定剧本后，先列出所有需要独立生成的元素：

| 类别 | 内容 | 示例 |
|------|------|------|
| 人物 | 每个角色的正面参考图 | Michael（5岁半男孩，红卫衣） |
| 人物变体 | 同一个角色不同状态 | 王奶奶（不戴眼镜）、王奶奶（戴眼镜） |
| 道具 | 关键道具的独立参考图 | 眼镜、轮椅、书包 |
| **场景** | **统一背景图（多镜头复用）** | **街道/人行道背景** |

**输出清单**：编号列表（R1/R2/R3...），每个条目标注角色名、关键特征、用途。

#### 2e. 场景背景图（多镜头复用 🌟）

当多个外景镜头共享同一环境时，**先生成一张空场景背景图**，后续所有镜头共用它。这样保证环境一致性（路面、光照、树木位置等），比每个镜头独立文生图效果好得多。

**两种复用方案**：

| 方案 | 工具 | 适用场景 | 说明 |
|------|------|----------|------|
| **Qwen 三参考（首选）** | Qwen-Image-Edit 2511 | 背景含道具（如消防车）、需精确保留背景细节 | 背景图作为参考图3，角色作为参考图1/2，prompt 控制角色位置大小 |
| **Flux img2img** | Flux.2-Klein | 纯环境背景、不需精确道具复现 | 背景图作为 img2img 底图，低 denoise (0.55) 加角色 |

**Qwen 三参考统一背景模式**：
1. 先生成纯背景图（可用 Flux 文生图或 Qwen 合成），**确保前景留出足够空间**
2. 背景中建筑/道具位于远处、占比小，前景地面占画面下方至少 1/3
3. 所有镜头源图都用同一张背景作参考图3，仅改变 prompt 控制角色位置/大小
4. 远景写"站在远处""小小的身影"；中景写"占据画面中央主体""在前景"

详见 `references/master-background-img2img.md`。

#### 2b. 道具参考图（必须先跑）

道具用 Flux.2-Klein 生成，提示词格式：
- **白底孤立**（isolated on pure white background）
- **产品摄影风格**（product photography, studio lighting）
- **1:1 方形**（1280×1280）
- 独立对象，无人物、无背景杂物

#### 2c. 人物参考图（道具之后）

人物正面照，Flux.2-Klein，竖版（1280×1664）：
- 正面视角，中性表情
- 光线均匀、高分辨率
- 服装颜色用大写强调（如 `BRIGHT RED HOODIE`）

**🌟 用户发照片做角色时**：用 Qwen-Image-Edit 三参考（照片作 ref1+ref2+ref3），prompt 写"把图像中的这个人物转换成Pixar风格3D动画角色。保留原人物的发型、脸型、五官特征、服装颜色款式。" 输出 1280×1664 竖版。详见 pitfall #41。

#### 2d. 人物变体 + 道具一致性（关键 🌟）

当人物需要**穿戴/使用**某个道具时，不能独立生成——必须保证道具外观一致：

```
正确流程：
1. 先生成道具（如眼镜 R4）
2. 用 Flux img2img，以 R4 为参考图，生成"戴眼镜的人物"（如 R3）
   → 提示词描述人物戴眼镜，img2img 会保留眼镜的形状/颜色
3. 验证两张图中的眼镜一致
```

**错误做法**：人物和道具各自独立文生图 → 眼镜长得不一样。

存到 `project/01-characters/`：
- `R1_michael.png` — Michael 正面
- `R2_granny_no_glasses.png` — 王奶奶不戴眼镜
- `R3_granny_with_glasses.png` — 王奶奶戴眼镜（img2img 用 R4 参考）
- `R4_glasses.png` — 眼镜道具
- `R5_wheelchair.png` — 轮椅道具
- `R6_bag.png` — 红色书包

### Phase 3: 源视频分析与分镜映射

> 完整翻拍模式流程见 `references/parody-remake-workflow.md`

#### 3a. 提取元数据 + 关键帧
```bash
# 元数据
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,duration,r_frame_rate,nb_frames -of json source.mp4

# 关键帧（每2秒1帧，10s视频→5帧）
mkdir -p frames
ffmpeg -i source.mp4 -vf "fps=1/2" -q:v 3 frames/frame_%03d.jpg

# 音频
ffmpeg -i source.mp4 -vn -acodec pcm_s16le -ar 16000 -ac 1 audio.wav
```

#### 3b. 逐帧分析（本地 Qwen3VL）

用 `qwen3-vl-local` skill 的 llama-server 逐帧分析画面内容、字幕文字、情绪变化。

#### 3c. 分镜映射

按情绪/动作转折切镜，保留原字幕文字和时间点，输出分镜表 + SRT 字幕文件。


### Phase 4: 场景图生成（Qwen 三图参考） 🌟

场景图（多角色+背景）用 **Qwen-Image-Edit 三图参考工作流**。

**工作流文件**: `我的工作流/Qwan-Image-三图参考图生图.json`

**关键参数**:
| 参数 | 值 | 说明 |
|------|-----|------|
| Model | `qwen_image_edit_2511_fp8mixed.safetensors` | Qwen Image Edit 2511 |
| CLIP | `qwen_2.5_vl_7b_fp8_scaled.safetensors` | **必须是 VL 模型**，不能用纯文本 CLIP |
| LoRA | `Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors` | 4步加速 |
| KSampler | steps=8, cfg=1.0, denoise=1.0, euler/simple | |
| 分辨率 | 1280×720 | EmptyLatentImage |

**提示词模板**:
```
图像3的[背景描述]上，图像1中的[角色A]和图像2中的[角色B]在[动作]。
Pixar风格3D动画，[光线/氛围描述]。1280×720。
```

**⚠️ 三张参考图必须 scp 到 ComfyUI input/ 再提交**。
**⚠️ 远景需显式写「在远处」「小小的身影」「远景镜头」否则人物太大**。
**⚠️ 站姿需写「腰背挺直，身体没有前倾没有弯腰」否则角色驼背**。
**⚠️ 背对镜头需写「back view, back facing camera」否则默认面对镜头**。
**⚠️ 编辑器格式转 API 后必删节点**: `MarkdownNote`, `Note`, `PrimitiveNode`, `Fast Groups Muter (rgthree)`, `Fast Groups Bypasser (rgthree)`, `SeedVR2VideoUpscaler`, `SeedVR2LoadVAEModel`, `SeedVR2LoadDiTModel`, `ImageConcanate`, `PreviewImage`, `ImageConcatMulti`。这些是 UI 辅助节点，API 提交会报 `missing_node_type`。

详见 `comfyui` skill 的 `references/qwen-image-edit-multi-reference.md`。

**⚠️ 生成后立即归档提示词 + API JSON** — 把每个镜头的 Qwen prompt 保存到 `epXX/prompts/source.md`，Wan prompt 保存到 `epXX/prompts/video.md`，API payload JSON 保存到 `epXX/workflows/`。不要在 `/tmp` 里丢失，翻拍/改参数时直接复用。

### Phase 5: 视频生成（MiniMax H3 首选 / Wan 2.2 GGUF 备用）

**⚠️ 2026-08 起视频主力切换为 MiniMax H3**（模型零下载、原生音频、ref2va 多参考可跳 Qwen 源图）。完整模型清单、节点参数、API 提交要点见 `references/minimax-h3-video-workflow.md` 和 `minimax-h3-prompt` skill。H3 生成后自带音轨（aac），配音环节通常可省。

**Wan 2.2 GGUF I2V（备用，H3 效果不满意时回退）**：
**工作流文件**: `阿硕进阶工作流/031)Wan2.2全系列/`（GGUF+LoRA 4步加速变体）

**API 提交**: 从 `/tmp/` 缓存模板中复用（ep01 已验证），修改 LoadImage + 帧数 + VHS filename_prefix 后 scp+curl 提交。

**关键参数**:
- 帧数 = 秒×16fps（4s=64f, 5s=80f, 7s=112f）
- 双 KSamplerAdvanced: start=0→2 (高噪) + start=2→10000 (低噪), cfg=1.0
- 模型: UnetLoaderGGUF × 2（HighNoise + LowNoise Q8_0）
- LoRA: LoraLoaderModelOnly × 2
- VHS_VideoCombine: 16fps, h264

**⚠️ VHS 输出时长 ≠ 帧数/fps** — 拼接配音前必须 ffprobe 实测。

### Phase 6: 拼接 + 配音 + BGM
# 帧数计算公式：时长秒 × 16fps = 帧数
# 示例：5s→80帧, 4s→64帧, 3s→48帧, 6s→96帧

# 拼接所有视频段
for f in project/06-video/ep01_shot*_anim.mp4; do
  echo "file '$f'" >> segments.txt
done
ffmpeg -f concat -safe 0 -i segments.txt -c copy project/07-final/video_nosound.mp4
```

**⚠️ concat 列表路径坑（EP10 实测）** — concat 列表里的 `file 'xxx.mp4'` 相对路径是**相对 ffmpeg 当前工作目录**解析的，不是相对列表文件位置。若列表在 /tmp 而视频在别处（或反过来），报 `Error opening input: No such file or directory`。**写法：列表里用绝对路径**（`file '/home/pi5/.../s01.mp4'`），或 cd 到视频目录再跑。合并前先 `ffprobe` 确认各段编码一致（同 h264+aac）再 `-c copy` 无损拼。
ffmpeg -i project/07-final/video_nosound.mp4 -i project/03-source/source.mp4 \
  -c:v copy -c:a aac -map 0:v -map 1:a -shortest \
  project/07-final/final.mp4
```

**BGM 生成**：用 Ace-Step 1.5（`ace_step_v1_3.5b.safetensors`），提示词 `"playful xylophone, 108 bpm, cheerful, bright, whimsical, lighthearted, children cartoon, Pixar style background music, instrumental"`，时长匹配视频总长。BGM 混入时音量降到 0.25。

**成品归档**：所有完整版输出自动复制到 Synology NAS（用户名 **toponsky** 小写，scp 必须 `-O`，先 `ssh toponsky@192.168.178.20 mkdir -p` 建目录）：
```bash
ssh toponsky@192.168.178.20 "mkdir -p '/volume1/photo/孩子们的表演/2026/ai_cartoon/ep06'"
scp -O project/07-final/ep01_final.mp4 toponsky@192.168.178.20:"/volume1/photo/孩子们的表演/2026/ai_cartoon/ep06/"
# 上传后 ssh ls -la 校验大小一致再报告完成
```
**⚠️ NAS 用户名/路径坑（2026-08 EP06 实测）**：SSH 用户是 `toponsky`（不是大写 TopOnSky，也不是 root/admin）；scp 必须带 `-O`（legacy 协议）；归档目标 `photo/孩子们的表演/2026/ai_cartoon/<epXX>/` 比旧 `n8n_workflow/output/` 更适合动画成片（用户相册目录）。上传后必须 `ssh ls -la` 校验文件大小与本地一致，不能只看 scp 退出码。

**⚠️ happy_children 系列成片 NAS 路径（EP10 用户指定）**：用户明确把动画成片传到 `/volume1/photo/n8n_workflow/output/happy_children/`（ep01-ep04 已在该目录），不是 `孩子们的表演` 路径。上传前先 `ssh toponsky@192.168.178.20 ls` 看该目录确认既有文件（epXX_final.mp4），用 `scp -O` 传后 `ls -la` 校验字节数一致。

**收尾两步（每集必做）**：
1. **成片归档 NAS**（按上面 NAS 路径，`scp -O` 传后 `ls -l` 校验字节数）
2. **写入 tracker**（`/home/pi5/media_tracker/tracker.json`）——结构 `{"updated": "YYYY-MM-DD HH:MM", "videos": [...]}`，每个成片一条：
```python
import json, datetime
p = "/home/pi5/media_tracker/tracker.json"
d = json.load(open(p))
d["videos"] = [v for v in d["videos"] if v["id"] != NEW_ID]  # 幂等：同 id 先删
d["videos"].append({
    "id": NEW_ID,                    # 如 "hc_ep12"
    "name": NEW_NAME,                # 中文名
    "file": LOCAL_FINAL_MP4,         # 本地成片绝对路径
    "nas": "yes",                    # 已归档 NAS
    "douyin": "no", "sph": "no", "xhs": "no",   # 发布状态，一律 no
    "note": "已归档 NAS",
    "updated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
})
d["updated"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
json.dump(d, open(p, "w"), ensure_ascii=False, indent=2)
```
工作流到此结束，不包含任何平台发布环节。

**配音时间轴**：IndexTTS2 CLI 生成每段台词 WAV，按分镜表的时间轴用 ffmpeg adelay+amix 混入：
```bash
# 配音 adelay 值 = 当前镜号之前的累计时长(毫秒)
# 例：shot05 在第25.8秒 → adelay=25800
[shot05]adelay=25800|25800[a5];[shot07]adelay=34900|34900[a7];
[a5][a7][a8][a10][a11][a12]amix=6:normalize=0[voices];
[bgm]volume=0.25[bgm_low];[voices][bgm_low]amix=2:normalize=0[a]
```

#**IndexTTS2 Windows 正确调用**：
```bash
# Python 在 myvenv\python.exe（不是 myvenv\Scripts\python.exe — uv venv 格式）
# 必须 cd 到项目根目录（相对路径 checkpoints/config.yaml）
ssh liuyi@192.168.178.104 'cmd /c "cd /d D:\index-tts2.0 && myvenv\python.exe D:\tmp\tts_script.py"'
# 脚本中确保: sys.path.insert(0, 'D:/index-tts2.0'); tts.gr_progress = lambda *a,**kw: None

**工作流文件**: `阿硕进阶工作流/010)TTS文本转语音/Index-TTS2_自定义音色声音克隆.json`

**可用参考音频**（`ComfyUI/input/`）:

| 参考音频 | 适用角色 |
|---------|---------|
| `可爱儿童男声.flac` | Michael, Luke |
| `可爱儿童女声.flac` | 小女孩 |
| `沉稳男声.flac` | 警察, 成年男性 |
| `成熟女声.flac` | 王奶奶, 成年女性 |

**⚠️ 音色质量关键**: IndexTTS2 忠实克隆参考音频音色。AI合成音（OpenAI TTS 等）听起来像成年人，克隆出来也是成年人。儿童角色必须用真实儿童录音。

**⚠️ IndexTTS2 节点缺失时的回退**: ComfyUI Mie 版可能未安装 `easy downloadIndexTTSAndLoadModel` 等节点。此时直接用 Pi5 本地 EdgeTTS：
```bash
edge-tts --voice zh-CN-YunxiNeural --text "台词" --write-media output.wav
```
可用男声：`zh-CN-YunxiNeural`（青年）, `zh-CN-YunjianNeural`（成熟）。女声：`zh-CN-XiaoxiaoNeural`, `zh-CN-XiaoyiNeural`。

**API 提交要点**:
- 节点: `easy downloadIndexTTSAndLoadModel` → `LoadAudio` → `easy indexTTSGenerateSimple` → `SaveAudio`
- `gr_progress = noop` 必须设（否则 Gradio 阻塞）
- 输出: `output/audio/ep01_shotXX_character_Index-TTS.wav`

---

## SSH 提交模式

ComfyUI API 在 Windows `192.168.178.104:8188`。RTK 代理会拦截跨机 POST，必须用：

```bash
scp payload.json "liuyi@192.168.178.104:D:/tmp_payload.json"
ssh liuyi@192.168.178.104 "curl -sS -X POST http://127.0.0.1:8188/prompt -d @D:\\tmp_payload.json"
```

**⚠️ 不要用 embedded Python 通过 SSH 调 API**（静默返回空输出）。用 `cmd /c curl` 最可靠。

**Windows SSH 文件列表技巧**: `cmd /c "dir /b D:\path\"` 经常返回 "The specified path is invalid"（SSH 路径转义问题）。用 PowerShell 替代：
```bash
ssh host "powershell -Command \"Get-ChildItem 'D:\path\' | Select-Object Name\""
```

### 取回文件（Windows → Pi）：scp 拉不动就 base64 走 ssh

Pi→Windows 推送 `scp -O payload.json liuyi@host:D:/tmp/x.json`（正斜杠带盘符）没问题；**反方向从 Windows 拉文件不可靠**——`scp -O "liuyi@host:D:\Comfy_UI\...\a.png"` 报 `protocol error: filename does not match request`，换成 `'D:/Comfy_UI/...'` 报 `No such file or directory`（Windows OpenSSH 的 scp 对盘符路径的语义）。**可靠做法：PowerShell 转 base64，本地解码**：

```bash
f="D:\\Comfy_UI\\ComfyUI\\output\\chb\\ep01\\char_croco_00001_.png"
ssh liuyi@192.168.178.104 "powershell -Command \"[Convert]::ToBase64String([IO.File]::ReadAllBytes('$f'))\"" \
  | base64 -d > ./char_croco.png
python3 -c "from PIL import Image; print(Image.open('char_croco.png').size)"
```

- 2.6MB 图 → ~3.5MB base64，几秒钟，够快；批量下载写成 python 循环，**不要在 `sh -c` 字符串里再嵌套单引号**（报 `Syntax error: "(" unexpected`），直接拼整条 bash 命令交给 shell。
- `base64 -d` 会在末尾报 `invalid input`（base64 输出带换行）但文件是完整的——用 PIL 打开校验尺寸即算成功，别因为这条警告重下。
- 下载前先 `ssh liuyi@host "cmd /c dir /s /b D:\\Comfy_UI\\ComfyUI\\output\\<prefix>"` 确认真实路径：history 返回的 `subfolder` 可能是 `chb\\ep01`（反斜杠混正斜杠），直接拼进 scp 路径必错。

## 已知 Pitfalls


1. **帧数计算** — 始终用 `时长秒 × 16fps`。5s=80帧, 4s=64帧, 3s=48帧, 6s=96帧。
2. **分镜剧本是活的** — 跑新轮之前先确认剧本是否最新。
3. **批量提交 + 后台监控** — 多镜头一起 API 提交，bash 脚本轮询 + 自动 SCP 下载。
4. **Wan I2V 不创造源图没有的内容** 🌟🌟 — 如果源图是空轮椅就不会凭空生成老奶奶。故事剧情改动时，**必须先用 Flux 或 Qwen 重新生成正确的源图**，再提交 Wan I2V。
5. **道具跨镜头一致性** — Flux 文生图无法精确复制道具外观。PIL 合成 + 低 denoise Flux 融合方案见 `references/prop-compositing.md`。
6. **从零生成必须先跑参考图再跑场景** 🌟 — 不要跳过 Phase 2。必须先：清单 → 道具参考图 → 人物参考图 → 场景图。
7. **SSH 提交流可靠模式** — 用 Windows 原生 `curl`，不用 embedded Python。
8. **监控下载必须验证 scp 返回码** 🌟 — scp 失败时不标记完成，文件系统检查比 history API 更可靠。
9. **Flux close-up 导致面部过大** 🌟 — 用 "medium shot" 替代 "close-up"。
10. **人物默认面对镜头** — 需背对镜头时，prompt 写 "back view, back facing camera"。
11. **道具跨场景一致性** 🌟 — PIL 合成 + 低 denoise Flux 融合两步法，详见 `references/prop-compositing.md`。
12. **API格式→编辑器格式转换不可靠** 🌟 — 不要尝试转换。直接 API 提交或让用户提供编辑器格式文件。
13. **Wan 2.2 GGUF + LoRA 4步加速（首选）** 🌟 — GGUF Q8_0 干净无泳装问题。4步加速，1280×720 直接输出，无 RIFE。
14. **多镜头环境一致性** — 统一背景图复用，两种方案：Qwen 三参考（背景作参考图3，首选）或 Flux img2img。详见 `references/master-background-img2img.md`。
15. **分镜后期重组** 🌟 — 调换/删除/新增对白 + ffprobe 实测 adelay 重算，详见 `references/shot-reordering-workflow.md`。
16. **Qwen 三图参考图需先上传 ComfyUI input/** — 3 张参考图必须 scp 到 input/ 再提交 API。
17. **TextEncodeQwenImageEditPlus 文本字段名是 `prompt`** 🌟 — 不是 "text"。
18. **Qwen 三图 KSampler 参数固定** — steps=8, cfg=1.0, denoise=1.0。
19. **复杂动作序列需多张源图** 🌟 — 单源图无法表达多阶段动作，主动建议分镜。
20. **远景提示词必须显式写** 🌟 — "站在远处""小小的身影""远景镜头"，否则人物太大。
21. **走路动画需要更多帧 + 自然步态** 🌟 — 80f→112f，提示词写 "smooth confident stride, no limp, no stagger"。
22. **VHS filename_prefix 子目录需匹配** 🌟 — scp 路径必须包含子目录。
23. **跨镜服装一致性** 🌟 — 同角色镜头用同一种工作流 + 同参考图。
24. **站姿必须写"挺直"** 🌟 — 默认会驼背，提示词加"腰背挺直，身体没有前倾没有弯腰"。
25. **视频实际时长 ≠ 帧数/fps** 🌟🌟 — 拼接配音前必须 ffprobe 逐镜实测时长计算 adelay。
26. **调换配音不调换视频** — 改 ffmpeg 音频输入顺序，视频 concat 不变。
27. **GPT/LLM 增强正向 prompt 对 Wan I2V 无用，但负向 prompt 是关键行为控制** 🌟🌟 — 正向视觉细节 Wan 改不了（源图决定 80%+）。但负向 prompt 是控制角色行为（嘴部、摇摆、手势）的主杠杆——负向词会被 Wan 直接抑制。如果你发现角色做了不该做的事（走路时嘴动、身体摇晃），优先改负向 prompt，不要只改正向。
28. **Synology NAS scp 需 -O 参数** — `scp -O` 用 legacy 协议，默认 SFTP 模式对某些 NAS 版本不兼容，报 `subsystem request failed`。
29. **Qwen 源图输出在 output/，Wan LoadImage 需要 input/** — Qwen 三参考生成的源图在 `output/` 目录，Wan 工作流的 LoadImage 节点从 `input/` 读取。提交 Wan 前必须 `copy output\*.png input\`。
27. **始终用本地 Qwen3VL，云 Vision API 已弃用** 🌟 — Hermes 内置 Vision 云 API 频繁 503 不可靠。所有视觉任务（源图质检、视频帧分析）统一通过 `qwen3-vl-local` skill 的 llama-server（Windows :8080，~3s/张）。不使用 cloud Vision API。
28. **每阶段结束必须等用户审查通过再继续** 🌟🌟 — 剧本写完后不要直接开始生成。先出示剧本等用户说"可以"。源图生成后先出示等确认。用户说"我还没审查通过那"就是你没等。宁愿多等一轮，不要白跑一管。
29. **Qwen 输出在 output/，Wan LoadImage 需要 input/** 🌟 — Qwen 三参考的输出图直接落在 `ComfyUI/output/`，但 Wan 工作流的 LoadImage 节点从 `ComfyUI/input/` 读文件。生成源图后必须 `copy output/xxx.png input/` 再提交 Wan。否则报 `Invalid image file`。
30. **Wan 输出 MP4 无音轨** 🌟 — Wan 生成的视频文件不含音频流。拼接配音时不能用 `[0:a]` 引用视频音轨（不存在）。必须先用 `anullsrc` 生成静音轨：`ffmpeg -f concat -i list.txt -f lavfi -i anullsrc=r=24000:cl=mono -shortest -c:v copy out.mp4`，再混音。
31. **配音时长 ≠ 视频时长时用 atempo 加速** — EdgeTTS 生成的配音时长可能与视频镜头时长不匹配。用 `atempo` 滤镜缩放：`ffmpeg -i voice.mp3 -filter:a \"atempo=1.16\" -c:a libmp3lame out.mp3`。注意 atempo 范围 0.5-2.0，超出需链式 `atempo=2.0,atempo=1.1`。
32. **每集归档提示词 + payload JSON** 🌟 — 生成完成后立即把该集的 Qwen/Wan/BGM prompt 和 API JSON 从 `/tmp/` 复制到 `epXX/prompts/` 和 `epXX/workflows/`。翻拍时直接改参数复用，不用重写。
33. **扁平目录不可扩展** 🌟 — `05-source/` `06-video/` 混放多集文件后期失控。新集必须用 `epXX/{prompts,workflows,source,video,voice,bgm,final}` 格式，跨集资产放 `_resources/shared/`。
35. **Qwen 三图参考会继承参考图的手势/姿势** 🌟 — 负向约束（"没有举手""没有大拇指"）无效。Qwen 会优先复现参考图中角色的姿势。如果参考图角色手抬着，生成的场景图也会抬手。**修复**：用正向描述（"双手自然下垂紧贴身体两侧""手臂垂在身侧"），而不是禁止性描述。如果多次迭代仍改不掉，考虑换参考图（生成一版手臂在身侧的版本）或改用 Flux 文生图绕过。
36. **Wan 2.2 高帧数 (>160f) 可能导致队列卡死** 🌟🌟 — 2026-07 EP03 实测：240帧(15s)提交后跑了一个多小时未完成，ComfyUI 队列卡死（/interrupt 和 /queue clear 均 500 错误），只能重启。**建议**：单次 Wan 提交不超过 120-160 帧（7.5-10s）。长镜头拆成多段或用 WanVideoLooper。
37. **审图两步流程（硬性要求）** 🌟🌟 — 1) 助手用本地 Qwen3VL（llama-server）初审 → 2) 必须等用户亲自复审确认 → 3) 通过后才跑 Wan。不允许跳过用户审图环节。
38. **Wan 模板 frame_rate 必须是 16 + shift 双值不同** 🌟🌟 — 用户权威模板 `wan2_2_14B_I2V _4步加速.json`（已存至 `templates/wan22-4step-i2v-template.json`，frame_rate 已修正为 16）中 VHS_VideoCombine 原值 72.33 是编辑器残留，提交 API 前必须改为 16。高噪阶段(0→2) shift=5.0，低噪阶段(2→10000) shift=4.99，不要统一。

39. **Wan 跑完后显存不释放 — ComfyUI 模型缓存** 🌟🌟 — Wan 2.2 I2V 的双 UNet GGUF（HighNoise Q8_0 ~15GB + LowNoise Q8_0 ~15GB）跑完任务后仍驻留在 VRAM 中。队列空、GPU 利用率 0%，但 nvidia-smi 显示 ~28-31GB 占用。ComfyUI 设计是模型用完即缓存、不主动释放，且没有 API 可查看「哪些模型在缓存里」或单独卸载。`/free` 端点不一定完全清空。**唯一可靠释放方法：重启 ComfyUI**。诊断两步：① `ssh liuyi@192.168.178.104 "cmd /c nvidia-smi"` 看 memory.used；② `curl -s http://192.168.178.104:8188/system_stats` 看 vram_free。如果只有一个 python.exe 进程且队列空 → 就是模型缓存。

40. **背景图比例控制（先背景后人物）** 🌟 — 当背景包含建筑/道具时，先单独生成纯背景图（不含人物），确保建筑和道具在远处、占比小，前景留出至少 1/3 画面空白供人物行走。背景通过后再用 Qwen 三参考将人物合成上去。一步合成容易导致建筑/人物比例失调。

41. **用户发照片做角色参考（照片→Pixar转换）** 🌟 — 用户直接发真人或卡通照片作为新角色参考时，用 Qwen-Image-Edit 三参考：把照片作为 ref1+ref2+ref3 全部三张参考图，prompt 写"把图像中的这个人物转换成Pixar风格3D动画角色。保留原人物的发型、脸型、五官特征、服装颜色款式。Pixar-style 3D animation, full body character reference, facing camera, warm smile, studio lighting, clean white background, 1280x1664 portrait"。输出竖版角色参考图存到 `_resources/shared/characters/`。背景照片同理，改为横版 1280×720。

41b. **小图先 4x 放大再入三参考** 🌟 — 用户发的照片常很小（200-700px）。先跑 `UpscaleModelLoader(4x-UltraSharp.pth) → ImageUpscaleWithModel → SaveImage`（秒级完成，比 SeedVR2 快得多），放大后 scp 到 input/ 再作三参考。种子图小会拉低 Qwen 角色卡细节。**载具/汽车角色用横版 1280×720**（车是宽的，竖版 1280×1664 会变形）；人形角色保持竖版。2026-08 实测：R13 McQueen / R14 Sally / R15 Strip 均按此流程出卡，Qwen3.5 反推验证通过。

41c. **照片→场景背景（赛车场等）：多角度参考分组** 🌟 — 用户发赛道/场地照片要求"生成背景"时（非角色卡）：
- 先逐张跑 Qwen3.5 反推确认每张的角度与内容（航拍全景 vs 弯道近景 vs 俯视竞速），角度差异大的图**不要混进同一个三参考**——Qwen 会折中成混合构图四不像
- 分组用法：主角度作 ref1+ref2，补充细节的图作 ref3；或分别生成多张背景（如 track_daytona 航拍 + track_curve 弯道）各司其职
- 背景 prompt 末尾写"无赛车占据画面中央，无文字水印"，保证留出前景供后续 Qwen 合成角色
- 产出存 `_resources/shared/backgrounds/`（1280×720 横版）

41d. **角色卡/背景生成后标准验证环** 🌟 — 每次 Qwen 三参考产出后，先 PIL 快检再 Qwen3.5 复核，两步都过才给用户看：
1. **PIL 快检**（秒级）：`Image.open()` 查 size（角色卡应 1280×720/1664）、四角像素（白底卡四角应 ~255,255,255）、`np.array(im).mean(axis=(0,1))` 平均色（对照预期主体色，如红色车 ~210,177,175，蓝色车 ~182,192,204）
2. **Qwen3.5 反推复核**：scp 到 input/ → 反推工作流 system_prompt 改审查问题（"Describe this image briefly: what character, key features, background, style. Answer in Chinese"）→ 核对描述 vs 预期（角色/特征/白底/风格全对上才通过）
- 反推工作流存档：`_resources/comfy_ui_api/qwen35-reverse/qwen35_提示词反推.json`（27B 稳定，文本在 node 85 输出）
- **⚠️ 把它当质检器用时三个必改字段** 🌟：① `preset_prompt` 不能传空串（枚举值，报 `value_not_in_list`）——用 `"Empty - Nothing"`；② `max_size` 默认 256 会把图缩得看不清细节，质检改 **1024**；③ 复核问题写进 node 85 的 `system_prompt`、`custom_prompt` 写"按系统要求描述并核查这张图"，文本从 history 的 **node 74（PreviewAny）/87** 取，不是 85。
- **角色卡/背景质检问句模板**（6 条，客观描述不做创作建议）：主体是什么动物/角色+数量？主体颜色（皮肤/毛色/肚子）？背景是纯色底还是场景？3D 还是 2D/写实？有无文字/水印/多余第二个角色/畸形（多余肢体、错位眼睛）？整体可爱吗、有无明显缺陷？——输出仍是"说了什么"而非"好不好"，最终判断留给用户。

42. **Qwen 坐姿合成必须显式定位** 🌟 — 当人物需要坐在沙发/椅子上时，Qwen 容易让人物悬浮半空或站着。prompt 必须写"臀部落在沙发坐垫上，身体完全在坐垫上方，双腿自然垂在沙发前"。不能只写"坐在沙发上"——Qwen 会理解成"站在沙发旁边"。如果第一版位置不对，别微调——直接回第一版的 seed 重写 prompt 强调坐姿。浮空调整比站姿调整更废迭代。

43. **辅助服务用完后必须杀进程释放 VRAM** 🌟🌟 — llama-server（Qwen3VL）和 IndexTTS2 用完后若不杀进程，会持续占用 VRAM（llama-server ~7GB, IndexTTS2 ~2-3GB），导致 ComfyUI 生成时 OOM 或队列卡死。每次用完后：`taskkill /F /IM llama-server.exe` 和 `taskkill /F /PID <IndexTTS2 PID>`。提交 ComfyUI 任务前先 `nvidia-smi` 确认显存足够。

44. **真人写实风格避免卡通表情** 🌟 — Qwen/Flux 生成真人写实图时，卡通化的表情描述（大颗泪珠、夸张鼻涕、过度眯眼）会产生违和感。真人写实的哭泣描述应为："眼眶微红湿润，含着泪光，泪珠不明显"而非"眼泪从眼角滑落"；写实委屈是"眼眶微红、鼻尖微红"而非"鼻涕一大滴"。prompt 中直接加否定句："不要明显的大颗泪珠，不要卡通眼泪，不要夸张表情"。

45. **Qwen 三参考同角色多表情技巧** 🌟 — 当只有一个角色参考图但需要不同表情时，将同一张参考图同时作为 ref1 和 ref2，ref3 为背景，prompt 中详细描述目标表情。Qwen 会根据 prompt 调整角色面部表情，同时保留角色身份。这比生成多张不同表情的角色参考图更高效。

46. **Wan 模板修改帧数必须同时改两个 length 参数** 🌟🌟 — 部分 Wan 模板用 `WanImageToVideo`（非 `EmptyHunyuanLatentVideo`）作为 latent 生成节点，其 `length` 参数直接决定生成帧数。修改帧数时必须 grep 所有节点中有 `length` 的字段，确保全部更新。仅改 `EmptyHunyuanLatentVideo.length` 而漏掉 `WanImageToVideo.length` → 所有镜头都会生成模板原始帧数（如 80f），浪费 VRAM 和时间，需要后期 ffmpeg 裁剪。批量脚本应遍历所有节点的 inputs 找 `length` 字段统一赋值。

43. **跨项目 VRAM 残留清理** 🌟 — 每完成一个 ComfyUI 任务后，旧进程（IndexTTS2 python、llama-server.exe）可能残留占用 VRAM 不释放。提交新任务前先 `nvidia-smi --query-compute-apps=pid,process_name --format=csv,noheader` 检查，用 `taskkill /F /PID <pid>` 杀掉非 ComfyUI python 的进程。ComfyUI 的 `/free` 端点对 GGUF 模型释放效果有限，不如直接杀进程。

44. **Wan模板 length 参数在 WanImageToVideo 节点** 🌟 — 模板 JSON 中 `WanImageToVideo` 节点（非 `EmptyHunyuanLatentVideo`）的 `length` 参数控制生成帧数。提交前必须手动修改该节点的 `length` 为目标帧数（秒×16fps）。不改的话默认 80 帧（5 秒），浪费时间和 VRAM。

45. **Qwen 三参考面部表情：禁止大颗泪珠** 🌟 — "眼泪从眼角滑落""泪珠挂在脸上"等描述会让 Qwen 生成卡通风格的大颗泪珠，真人写实场景下违和感极强。哭泣场景改用"眼眶微红湿润""含着泪光""泪痕"等含蓄描述，或干脆去掉眼泪只靠表情（抿嘴、皱眉、颤抖）传达悲伤。用户多轮反馈真人眼泪太假。

46. **Flux 室内背景默认偏暗** 🌟 — Flux.2-Klein 夜景卧室文生图容易整体偏暗。prompt 必须显式写 "warm cozy bright lighting""bright enough to see details clearly""soft golden bedside lamp glowing"，负向加 "dark, dim, cold"。避免生成后再调亮（浪费时间）。

47. **Qwen 三参考默认拉远景** 🌟🌟 — Qwen 三参考场景合成默认生成远景（人物很小）。需要近景/中景时必须显式写 "近景镜头""中景半身镜头""两人上半身占据画面大部分""不是远景不是小身影"。近景需同时写 "背景模糊虚化" 防止 Qwen 保留细节过多的背景。

48. **Flux 背景文字/招牌乱码** 🌟 — Flux 生成的店铺招牌、路牌等文字是 AI 乱码。prompt 必须正负向都去文字：正向写 "no signs, no banners, no text, no Chinese characters, no shop names"；负向加 "sign, banner, Chinese characters, letters, words, shop name, store sign, menu"。

49. **Wan I2V 半身人脸运动模糊** 🌟🌟 — Wan 2.2 4步加速对半身人脸的动态细节保留差，人物说话时面部容易虚化模糊。这是模型固有限制，负向 prompt 加 "blurry, motion blur, out of focus, soft focus, smeared, ghosting" 可缓解但无法根治。近景对话镜头考虑用满步版 Wan 或接受一定柔和度。

50. **Wan 提交前先给用户看 prompt** — 生成视频前把提示词列出来等用户确认，不要先斩后奏。

51. **Wan 分段测试先跑一镜** — 多段拼接前先跑单个测试段（128f/8s），用户确认视频质量后再铺开全部段。避免跑完才发现源图或 prompt 有问题。

52. **Qwen 三参考角色图必须纯色/无背景** 🌟🌟 — 用于 Qwen 三参考的角色参考图如果带有具体场景背景（街道、室内等），会和参考图3的场景背景冲突，Qwen 会混出奇怪的合成结果。角色参考图必须用 studio/plain/clean background 生成，背景信息完全由参考图3提供。Flux prompt 中显式写 "studio lighting, clean plain light grey background"，负向加 "street, building, outdoor, background scene, complex background"。

53. **Qwen 三参考输出偏暗/偏灰 — 模型版本漂移后的色彩校正** 🌟🌟 — Qwen Image Edit 模型更新后可能导致输出整体偏暗（RGB 均值 ~90，正常应为 130-180）。即使三张参考图都正常，输出仍灰暗。**修复（PIL 后处理）**：
```python
from PIL import Image, ImageEnhance
import numpy as np

def adjust_gamma(im, gamma=0.55):
    a = np.array(im).astype(float) / 255.0
    a = np.power(np.clip(a, 0.001, 1), gamma) * 255
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))

im = Image.open('shot.png')
im = adjust_gamma(im, 0.55)          # 大幅提亮暗部
im = ImageEnhance.Color(im).enhance(1.3)     # 饱和度 +30%
im = ImageEnhance.Brightness(im).enhance(1.15) # 亮度 +15%
im.save('shot_fixed.png')
```
**诊断**：用 PIL 读图后 `np.array(im)[:,:,:3].mean(axis=(0,1)).round(1)` 查看 RGB 均值。EP03 成功案例 ~157–197，EP05 问题案例 ~87–93。校正目标：150–200。

47. **Qwen 三参考默认拉远景** 🌟🌟 — Qwen 三参考场景合成默认生成远景（人物很小）。需要近景/中景时必须显式写 "近景镜头""中景半身镜头""两人上半身占据画面大部分""不是远景不是小身影"。近景需同时写 "背景模糊虚化" 防止 Qwen 保留细节过多的背景。

48. **Flux 背景文字/招牌乱码** 🌟 — Flux 生成的店铺招牌、路牌等文字是 AI 乱码。prompt 必须正负向都去文字：正向写 "no signs, no banners, no text, no Chinese characters, no shop names"；负向加 "sign, banner, Chinese characters, letters, words, shop name, store sign, menu"。

49. **Wan I2V 半身人脸运动模糊** 🌟🌟 — Wan 2.2 4步加速对半身人脸的动态细节保留差，人物说话时面部容易虚化模糊。这是模型固有限制，负向 prompt 加 "blurry, motion blur, out of focus, soft focus, smeared, ghosting" 可缓解但无法根治。近景对话镜头考虑用满步版 Wan 或接受一定柔和度。

50. **Wan 提交前先给用户看 prompt** — 生成视频前把提示词列出来等用户确认，不要先斩后奏。

51. **Wan 分段测试先跑一镜** — 多段拼接前先跑单个测试段（128f/8s），用户确认视频质量后再铺开全部段。避免跑完才发现源图或 prompt 有问题。

52. **Qwen 三参考角色图必须纯色/无背景** 🌟🌟 — 用于 Qwen 三参考的角色参考图如果带有具体场景背景（街道、室内等），会和参考图3的场景背景冲突，Qwen 会混出奇怪的合成结果。角色参考图必须用 studio/plain/clean background 生成，背景信息完全由参考图3提供。Flux prompt 中显式写 "studio lighting, clean plain light grey background"，负向加 "street, building, outdoor, background scene, complex background"。

53. **Qwen 三参考输出偏暗/偏灰 — 模型版本漂移后的色彩校正** 🌟🌟 — Qwen Image Edit 模型更新后可能导致输出整体偏暗（RGB 均值 ~90，正常应为 130-180）。即使三张参考图都正常，输出仍灰暗。**修复（PIL 后处理）**：
```python
from PIL import Image, ImageEnhance
import numpy as np

def adjust_gamma(im, gamma=0.55):
    a = np.array(im).astype(float) / 255.0
    a = np.power(np.clip(a, 0.001, 1), gamma) * 255
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))

im = Image.open('shot.png')
im = adjust_gamma(im, 0.55)          # 大幅提亮暗部
im = ImageEnhance.Color(im).enhance(1.3)     # 饱和度 +30%
im = ImageEnhance.Brightness(im).enhance(1.15) # 亮度 +15%
im.save('shot_fixed.png')
```
**诊断**：用 PIL 读图后 `np.array(im)[:,:,:3].mean(axis=(0,1)).round(1)` 查看 RGB 均值。EP03 成功案例 ~157–197，EP05 问题案例 ~87–93。校正目标：150–200。

46. **Flux 室内背景默认偏暗** 🌟 — Flux.2-Klein 夜景卧室文生图容易整体偏暗。prompt 必须显式写 "warm cozy bright lighting""bright enough to see details clearly""soft golden bedside lamp glowing"，负向加 "dark, dim, cold"。避免生成后再调亮（浪费时间）。

47. **Ace-Step 1.5 不支持男女对唱** 🌟🌟 — 3 次尝试均失败：全女声、性别混错、噪音输出。分轨生成（男声+女声各一条）方案未验证。单人翻唱正常，对唱场景改用其他方案（EdgeTTS 配音 + 原曲 BGM，或等模型升级）。

48. **Flux 生成乱码招牌/文字** 🌟 — AI 生图的店铺招牌、菜单、路牌上的中文全是乱码鬼画符。修复：正向 prompt 加 "no signs no banners no text no Chinese characters"，负向加 "sign, banner, Chinese characters, letters, words, shop name, store sign, menu"。如果无法去除招牌元素，就换一种不含招牌的场景描述。

49. **Qwen 三参考默认出远景** 🌟 — Qwen Image Edit 即使 prompt 描述中景近景，仍倾向把人物缩小成远景。必须写"近景镜头""上半身占据画面大部分""不是远景不是小身影""两个人物都很大很清楚，是画面的主体"。远景则写"站在远处""小小的身影""远景镜头"。

50. **Qwen 三参考正确 API 节点** 🌟 — API 提交用 UNETLoader（非 CheckpointLoaderSimple）、VAELoader（非内置 VAE）、CLIPLoader(type="qwen_image")。LoRA 路径 `Qwen-Image-Edit\Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors`。必需 2 个 FluxKontextMultiReferenceLatentMethod 节点 + ConditioningZeroOut。TextEncodeQwenImageEditPlus 接受 clip、vae、image1/2/3、prompt 五个输入。

51. **提交 Wan 前向用户展示 prompt** 🌟 — 用户审查流程新增：提交视频生成前，必须先把正负向 prompt 以可读文本展示给用户。用户可能要求调整表情、动作、氛围——源图改完再跑 Wan。

54. **新式 ComfyExtension 节点（H3/LTX）API 提交：格式决定成败** 🌟🌟 — MiniMax H3、LTX 2.3 这类 ComfyUI 0.30 新式节点（`comfy_api.latest`/`io.ComfyNode`）**可以** /prompt API 提交，但 width/height/length 必须走节点链接（ResolutionSelector + ComfyMathExpression + PrimitiveFloat），直接传数值会报 `Exception when validating inner node: tuple index out of range`（RETURN_TYPES 空 → `execution.py` 越界）。**正确做法**：在 UI 里配好 → Export (API) 导出 → 包 `{"prompt": ...}` 外壳提交（2026-08 ep05 实测 `node_errors: {}` 通过）。详见 `minimax-h3-prompt` skill 的 `templates/h3-i2v-api-template.json` + `references/h3-api-submission.md`。

55. **Qwen 场景合成：prompt 不要描述不想要的杂物/道具** 🌟🌟 — 2026-08 EP06 实测：Shot 03 prompt 写了"轮胎堆和油桶环绕"，Qwen 忠实渲染出轮胎和油桶 → 用户否决（"不要mcqueen左右的轮胎和汽油桶"）。**修复**：prompt 改为显式否定句"周围空旷干净，没有轮胎堆和油桶，没有杂物"，重跑通过。**规则**：① Qwen 三参考 prompt 只描述想要的内容——背景参考图（ref3）里已有的杂物，若不想要必须显式写"没有XX"否定；② **跨镜审计**：一个镜头被用户否掉某个元素后，立刻 grep 其余待提交 payload（`/tmp/ep06_shot*.json`）里相同的元素描述并同步删改——本次 Shot 03 被否后，Shot 04 payload 里也预埋了"轮胎堆"，已提前改掉，避免下个镜头重蹈覆辙。

56. **Flux.2-Klein 模型已迁 GGUF — FluxLoader 失效** 🌟🌟 — 2026-08 D 盘重装后模型在 `models/unet/Flux/Flux.2-Klein/flux-2-klein-9b-BF16.gguf`（非 diffusion_models safetensors）。旧 `FluxLoader`（7 字段一站式）提交报 `value_not_in_list`。**修复**：`UnetLoaderGGUF`(unet_name 指 GGUF) + `CLIPLoader`(clip_name 指 qwen_3_8b, `type: "flux2"`) + `VAELoader`(flux2-vae) 三节点，CLIPTextEncode 接 [1b,0]、KSampler model 接 [1,0]、VAEDecode vae 接 [1c,0]。完整 payload 见 `references/flux-klein-api-workflow.md`。EP08 妈妈/牙医/蛀牙菌三张角色卡此方案一次通过。

57. **反派/阴森场景必须暗色背景，亮色=用户否决** 🌟🌟 — EP08 蛀牙菌登场镜（口腔微缩世界）首版背景 avg RGB 193（暖亮梦幻），用户当场否决："1.5 的背景太亮了。没有邪恶的氛围"。**修复**：重新生成暗色版背景（prompt 加 `dark moody`/`deep purple and blue shadows`/`ominous villain lair`/`creepy mysterious atmosphere`，负向加 `bright, cheerful, sunny, daylight`），PIL 验证 avg RGB 明显下降（193→35 ✅）后，**用暗色背景重做该镜源图**（Qwen 三参考 ref3 换成暗色版，prompt 同步加"四周昏暗，只有微弱诡异绿光"）。教训：① 剧本里反派登场/恐怖氛围镜头，背景生成时就该走暗色调，不要等用户否决；② 背景氛围与镜头情绪必须匹配，暖亮背景默认只适合温馨/日常镜头。

58. **监控脚本本地输出目录必须先 mkdir -p** 🌟 — 新开 epXX/source、epXX/video 等目录时，后台监控脚本 scp 到不存在的本地目录会无限报 `scp: open local "...": No such file or directory` 直到 TIMEOUT（EP08 Act 1 源图监控踩坑）。启动监控前先 `mkdir -p /home/pi5/ai_cartoon/happy_children/epXX/{source,video,final}`，或让监控脚本开头自动 `os.makedirs(local_dir, exist_ok=True)`。

59. **用户工作流文件在 Windows workflows 目录** — 用户说"在我的工作流文件夹里"指 `D:\Comfy_UI\ComfyUI\user\default\workflows\`（含中文名子目录：H3 系列、Flux.2-Klein、z_image、qwen3.5 反推等）；另有 `D:\Comfy_UI\` 根目录的 `video_minimax_h3_{i2v,r2v,t2v}.json`。找用户提供的 UI 工作流先查这两处（`dir /s /b` 列全），中文文件名 SSH 下乱码为 `?`，用 `dir /s /b` 拿到路径后直接 scp 拉回 Pi5 分析。

60. **用户直接看 ComfyUI 界面，生成图不用下载重发** 🌟 — 用户能在 Windows ComfyUI 界面直接看到 output/ 里每张生成图（原话："我能看见comfy ui生成的照片"、"不用下"、"我自己能看见"）。批量生成后只报文件名路径（如 `output/ep10/characters/ep10_char_ella_00001_.png`），**不要 scp 下载 + 发附件**，除非用户明确要求。审图闭环 = 生成 → 报文件名清单 → 等用户口头结论（"可以/通过/要改"）→ 才进下一步。本地留档仍需 scp 一份到 `epXX/` 对应目录（留档 ≠ 发图）。**⚠️ 例外：视频要主动发到对话**（EP10 实测）——图片用户自己看 ComfyUI，但**生成的视频用户会要求"发过来"看**（"把两个视频发过来""发到这里，我看看"）。视频生成后 scp 到本地并用 MEDIA: 路径发到对话让用户审，别只报文件名。

60b. **用户可能没收到 MEDIA 附件 → 主动重发并确认** 🌟 — 用户说"发过来""发到这里，我看看"但没评价内容时，可能是附件没送达。重发时：① 先 `ls -la` 确认本地文件存在；② 用 MEDIA: 绝对路径再发一次；③ 明确标注文件名+内容+大小（如 "s14_v3（1.2MB，14秒）：Ella 自我介绍→小明回应→Mia 邀玩"），让用户知道要看什么。多次"发过来"= 用户侧没收到附件，不是文件问题。

61. **同一角色多状态变体卡（睡衣/换装/带不带道具）** 🌟🌟 — 剧情里角色有多个服装/道具状态时（EP10 Ella：起床睡衣 → 洗漱睡衣 → 穿新衣无书包 → 出门背书包 → 睡觉抱小熊），为每个状态**单独生成变体卡**，分镜表按镜标注每镜用哪张变体。变体生成用 Qwen 三参考：**同一张角色卡作 ref1/ref2/ref3**（三槽全同图），prompt 中文描述改服装/去道具/加道具（"把图像中的这个人物换成穿睡衣的版本。保留发型、脸型、五官特征。换成粉色睡衣…去掉书包"），输出 1280×1664。比重新 Flux 文生图保脸稳得多（用户确认形象后只说"改状态"，不重roll脸）。不要用一张卡硬套所有镜头——起床穿睡衣的镜头给背书包的卡会被用户当场抓出（EP10 用户纠正"是那着书包的。ella起床，睡衣，洗漱，然后穿是新衣服，出门的时候才背上书包"）。道具同理：书包/水壶/小熊各自独立白底道具卡，需要"角色+道具"同框的镜头要么用带道具的变体卡、要么三参考里道具占一个槽。

62. **源图合成方案表：批量跑 Qwen 前先列表给用户审** 🌟 — 分镜定稿后、批量跑 Qwen 源图前，先产出「源图合成方案表」：每镜一行（镜名、ref1/ref2/ref3 用哪张卡、提示词要点），列成 markdown 发用户确认再开跑（EP10 13 镜方案一次通过）。要点：① 三参考槽位 = 2 角色/道具 + 1 背景，角色卡必须纯色底；② **群像镜（角色+背景 >3 元素，如 Ella+老师+小朋友×2+教室）在方案表阶段就标"H3 ref2va 直出，跳过 Qwen 源图"**，不要硬塞三参考——方案表里明确标注哪些镜走 Qwen、哪些镜直出，用户确认后批量执行；③ 提示词固定三句"保持"收尾（保持图1+保持图2+完全保留图3）；④ 批量脚本里 ref 路径统一走 `ep10/` 子目录常量表，先确认所有引用图已 copy 到 Windows input/（output→input 同机 copy 即可，跨机才 scp）。

63. **源图画面与对白必须一致（EP10 s05 用户抓出）** 🌟 — 源图里删掉的元素，对白里不能再提。EP10 s05（街道镜）源图去掉了两只小鸟（用户"那两个小鸟多余了"），但分镜对白原本是"妈妈你看，小鸟！"——画面无鸟+台词提鸟=矛盾，用户会否决。**修复**：对白同步改为画面实际有的东西（改"妈妈你看，花花！早上好！"，指着路边花）。规则：① 写 H3 提示词/分镜对白前先核对对应源图实际内容；② 源图元素增减后，grep 相关镜的对白与提示词同步修改（与 pitfall 55 跨镜审计同理，但 55 是道具-画面一致性，这里是**对白-画面一致性**）；③ 给用户审 H3 提示词时**主动标注这类改动**（如"画面已去鸟，对白改为花花"），让用户确认改得对不对。

64. **H3 ref2va 空间关系必须逐项写死：坐姿/朝向/跑动方向（EP10 s07/s08 用户两次否决）** 🌟🌟 — ref2va 群像镜里，参考图只保证"长什么样"，**不保证"怎么坐/朝哪边/往哪跑"**。EP10 实测：
- **坐姿悬浮**：s07 小明"坐着的，但是没有凳子"——ref2va 把角色画成悬空坐姿。修复：subject_definitions 里写 `SITTING on a small wooden chair with his legs hanging`（大写强调），retention_analysis 里补 `he sits ON a small wooden chair, not floating`，detailed_description 里再写一遍"臀部在椅子上、腿自然垂下"。三个 section 都要有，只写一处不够。
- **背对镜头**：s08 用户要求"妈妈应该是背对着镜头。ella从幼儿园里边跑向妈妈(跑向镜头)"——ref2va 默认让所有角色面向镜头。修复：subject_definitions 里妈妈写 `seen FROM BEHIND as she kneels with arms open wide`，detailed_description 里写 `kneeling with her back to the camera` + Ella `runs out of the kindergarten gate TOWARD THE CAMERA`。**朝向（背对/面向）、运动方向（跑向镜头/跑远）必须在定义和描述里各写一次**。
- **通用规则**：ref2va 提示词对空间关系极敏感（skill 已记"必须明确哪个参考驱动哪个部分"，这里补充**动作/姿态/朝向同样必须显式**）。写 prompt 时对照分镜表逐镜检查：坐姿？朝向？跑动方向？位置（左/右/中）？每个都写死，第一版就写对，不要等用户否决再改（每轮重跑 10-15 分钟）。

65. **H3 对白音频质量单独审核（EP10 s09）** 🌟 — H3 视频"画面没问题但对白声音乱"可能单独发生：s09 画面通过、音频是胡乱声音。审核清单要分**画面**和**音频**两项；用户会分开报（"视频没有问题，但是s09的对话胡乱的声音"）。修复：重跑整镜（H3 音视频一体无法只重生成音频），对白改得更简单清晰、口语化，避免长句/生僻词；重跑后让用户确认音频。对白有"回声/含糊/错词"时同样处理。

66. **群像镜编号 vs 剧情顺序（EP10 s14/s15 用户提问）** 🌟 — ref2va 群像镜单独成批提交时，编号容易脱离剧情顺序：EP10 群像镜（s14 自我介绍、s15 搭积木）在剧情上位于 s07（老师欢迎）和 s08（放学）**之间**，但按"先 I2V 后 ref2va"的提交顺序编到了 s13 之后，用户当场问"你打算放在 s07和s08之间吗？"。**提交/队列顺序不影响生成内容，但合并（concat）顺序必须按分镜表剧情时间线**——分镜表定稿时就给每镜固定剧情序号（s01-s15 按剧情排），ref2va 镜也沿用剧情序号而非按批重排；提交脚本和合并脚本都引用同一 ORDER 列表（剧情序）。合并前对照分镜表人工核对一遍（与 pitfall ⑭ 同理）。

67. **H3 单镜 3 人轮流说话 = 语音归属不可靠（EP10 s14 六版实测）** 🌟🌟 — ref2va 一镜 3 角色轮流说台词，H3 会把台词分配给错的声音（Mia 的台词反复由小明的声音说出）。试过的修复全部无效：压短台词（每句≤10字）、显式声线描述（low-pitched boy / high-pitched sweet girl voice）、提示词写 "exactly three children" 防双人。画面能对，**声音归属必错**。验证方法：faster-whisper 本地转写（`uv venv /tmp/whisper_env` + `uv pip install faster-whisper`，tiny 模型 CPU int8 秒级）能确认"说了什么内容"，但**听不出"谁在说"**——声音归属只能靠用户耳朵判定（用户"还是不对，mia 的台词还是小明说的"）。**止损策略（EP10 用户拍板）**：3+ 次失败后**不要继续堆配音方案**（IndexTTS2 克隆/ Qwen3-TTS VoiceDesign 对口型都是重活），先问用户能否直接砍掉该镜——用户原话"实在不行，不要这段了"。砍镜前检查：① 剧情链去掉该镜仍连贯（EP10：s07 老师欢迎 → s15 搭积木 → s08 放学，缺自我介绍不影响理解）；② 邻镜里该角色是否还有戏份且无台词（s15 里 Mia 在画面但不说话 = 安全，不会带出声音问题）；③ 分镜/对白/合并清单同步删该镜，重合并（ffmpeg concat 绝对路径列表）→ 重超分 → 重拼 → 重传 NAS；。**工作脚本和产物放持久目录**（项目目录或 `~/xxx_patch/`），不要依赖 /tmp——本机 /tmp 会莫名被清空（payload/脚本/下载的插件副本全丢过一次）。

68. **Windows→Pi 取图：scp -O 对 OpenSSH for Windows 的深路径会失败，改用 base64 走 ssh** 🌟🌟 — `scp -O liuyi@win:'D:/a/b/c.png'` 报 `protocol error: filename does not match request`，改用反斜杠路径报 `No such file`。可靠做法：`ssh win "powershell -Command \"[Convert]::ToBase64String([IO.File]::ReadAllBytes('D:\path\file.png'))\"" | base64 -d > local.png`。**坑**：这条命令套进 Python `subprocess(shell=True)` 时，内层单引号会被 `/bin/sh` 吃掉，报 `Syntax error: "(" unexpected` —— 必须用**列表式**调用 `subprocess.run(["ssh", host, ps_cmd])` 绕开 shell 解析，或直接在 bash 里跑。向 Windows 上传仍可用 `scp -O`（Pi→Win 方向正常）。

69. **Qwen3.5 反推工作流当质检器：preset_prompt 必须用枚举值** 🌟 — `qwen35_提示词反推.json` 的 `llama_cpp_instruct_adv` 节点，`preset_prompt` 传空串报 `value_not_in_list`，合法值含 `Empty - Nothing`；做看图质检时设 `preset_prompt="Empty - Nothing"` + 自写 `system_prompt`（问动物种类/颜色/背景/风格/有无文字畸形/观感六问，要求中文一行一答）+ `custom_prompt` 一句指令，并把 `max_size` 从 256 提到 1024（默认 256 会大幅降采样看不清细节）。文本从 history 节点 74/87 取。

70. **用户要「变身」→ 落成两张表情卡，不要做体型变形** 🌟🌟 — 角色定了「憨傻」→ 又被要求「更邪恶更大更吓人」→ 看完否决「太吓人」→ 再要「平时正常、生气时可以变身」→ 最终口径「不要变身，都一直用这只，平时表情放松正常，生气时这样」。**可复用结论：同一角色出两张卡——平时（放松正常表情）+ 生气（嘟嘴圆眼、鼻孔冒热气、握拳），体型/肤色/配件完全一致，不做膨胀变身。**理由：① 体型变形跨镜极难保一致，H3 分不清两个尺度；② 剧本写「变身」要额外镜位+翻车桥段，用户更容易嫌吓人而反复回退；③ 只换表情卡，一句「生气时这样」就能落地。写剧本时把「变身/黑化/暴走」一律改写成「换表情卡 + 后果笑点」（例如生气暴走→踩空卡进泥坑），既保留戏剧张力又不增加资产。角色卡迭代顺序：先给方向性提案（体型/表情/配件）→ 用户逐轮微调 → 每张过 PIL+Qwen3.5 自审 → 报**文件名**让用户在 ComfyUI 里自己比稿（同一个角色保留多个版本文件 `char_x_v2/v3/normal/rage`，让用户直接指认「最后这个」）。

71. **密集创意点子 → 汇总成「搞笑机制表」，并在分镜表里指明谁用/哪几镜/怎么翻车** 🌟 — 用户会在几分钟里连续抛梗（「兔子河马怎么跑得快」「鳄鱼也想办法跑得快」「拿石头当轱辘」「兔子带萝卜首饰」）。**做法：不下沉成散落的单镜描写，而是抽成贯穿全片的机制表**（机制 | 谁用 | 出现镜 | 翻车方式），例如：河马团成球+兔子站球顶抓耳朵当舵手 / 石头当轱辘+尾巴扫地当马达（鳄鱼） / 兔子照抄同一招反杀（把卡住的鳄鱼滚走）。机制表的两个硬要求：① **同一个道具/招式至少回收一次**（谁先用的招，后面被对手拿来治他），观众才有「原来如此」；② 每个机制都带翻车点，机制本身不能成功。写进 `script.md` 并在方案表里同步标出哪些镜用哪个机制。

72. **设定改动要做「影响面清查」，不只改剧本** 🌟 — 用户中途改设定（去掉变身、换角色卡、改表情口径）时，必须一次性清查并同步四处：① `script.md` 分镜（删/改镜，重算每幕与总时长，头注时长跟着改）；② `prompts/source_plan.md` 的资产代号表与逐镜参考映射（CROC_N/CROC_R 这类代号随设定改名，别留旧代号）；③ 生成脚本顶部的 `REFS` 映射（代号 → 本地图 → Windows input 文件名）；④ **已经跑出来的源图**——用了旧角色卡的镜必须重跑（并在同一 `ep01/source/<shot>.png` 覆盖存档，Windows 侧保留 `_00001_/_00002_` 版本号供用户指认）。漏掉 ③④ 的后果是方案表写着新卡、实际跑出来还是旧卡。⑤ **Windows `input/` 里的同名首帧也要重传**——质检器按 basename 上传过图，本地重生成后 input/ 里仍是旧版，I2V 会拿旧图当首帧；批量脚本对每个 i2v 镜提交前无条件 `scp` 首帧到 `input/<shot>.png`。

73. **Qwen 三参考必丢小配件细节：用「形状+颜色+否定错误物」三件套 + 单点定向追问验收** 🌟🌟 — 折角耳朵、项链吊坠这类小配件在场景合成里反复丢失或画错（胡萝卜吊坠被画成叶子/花/宝石）。**写法**：`脖子上挂着一条橙色胡萝卜形状的项链吊坠：橙色锥形小胡萝卜、顶端有绿色小缨叶，吊坠垂在胸前，清晰可见，不是叶子、不是花、不是宝石`——形状 + 颜色 + 显式否定错误物，三者缺一就会被替换；同理「嘴里咬的是尖头红辣椒，绝对绝对不是胡萝卜」。**验收**：六问式全图质检会漏掉这类问题（只说「有项链」），必须再发一次**单点定向追问**（「嘴里咬的物体是什么颜色、什么形状、更像胡萝卜还是尖辣椒」「脖子上的吊坠是什么形状什么颜色」「两只耳朵是一只直立一只折下吗」），一问一物才能问出实情。脚本实现：质检器支持 `QC_MODE=scene`（分镜六问）与 `QC_CUSTOM="<自定义追问>"` 两种模式，见 `scripts/qwen35_qc.py`。

74. **并发写同一本地文件的竞态：本地图可能被更早的后台任务覆盖** 🌟 — 用户中途改需求时，我先启动的批量出图任务还在后台跑，新任务跑完写入 `ep01/source/s01.png` 后，**旧任务收尾时又把它覆盖回旧图**，导致「报给用户的文件名」和「本地文件」不是同一版。**规则**：① 报图前用 Windows 侧版本号（`s01_00002_.png` 这类自增后缀）+ 本地 `md5sum` 与从 Windows 重新拉取的文件对哈希，确认本地就是最新那版；② 改需求重生成时，先等/停掉旧后台任务再起新的（或直接换 shot 名），不要两条流水线写同一路径。

75. **Qwen 静帧画不了自指扭曲动作：连环笑话留给视频层** 🌟 — 「咬住自己的尾巴、身体拧成麻花、转圈」这类自指/自缠绕姿势，Qwen 三参考连续两版都画不出来（只出到「身体后仰转圈 + 头顶小星星」的近似状态）。**规则**：静帧只要求「能看出状态的画面」（转圈发懵 + 脚印圈 + 星星 + 旁边看笑话的对手），咬尾巴、拧麻花这类连续形变交给 H3 在视频层演（提示词写 `bites his own tail and spins`）。判断标准：动作需要身体自相交（自己咬自己、自己打结、被自己缠住）或需要两个以上时间点才能看懂时，不要再堆静帧 prompt——两次失败就换视频层。

76. **混合模式批量脚本：提交成功后的任何异常都会让该镜「跑了但没人认领」** 🌟 — i2v 与 ref2va 的 job 字段不同（i2v 没有 `refs`），脚本里 `print(f"... refs={job['refs']}")` 在**提交之后**抛 KeyError → 进程死掉，该镜已在 ComfyUI 队列里跑完却没人轮询/下载，只能在 `output/<prefix>` 里发现多出来的 `_00003_` 版本手工补拉。规则：① 所有日志/打印走 `job.get("key")`，不要直接下标；② 提交成功后立刻把 `{shot: prompt_id}` 追加写入 `epXX/workflows/state.json`，崩溃后按 state 续跑而不是重新提交；③ 一个脚本内用 `job["mode"]`（i2v / ref2va）分支选模板与节点号（i2v 用 `MiniMaxH3ImageToVideo`：LoadImage→`first_frame`、prompt 在节点 132、时长 PrimitiveFloat；ref2va 用 `MiniMaxH3ReferenceToVideo`：`ref_images.ref_image_N` 最多 9 个），别维护两套脚本各改一半；④ 时长预期：同分辨率下 **ref2va（多参考）比 i2v 慢 2-3 倍**（10s / 0.3MP 实测 i2v ~3-5min、ref2va ~8-12min），给用户的排期按 ref2va 估；⑤ 批跑用 `nohup python3 -u ... > log 2>&1 &`，每镜日志至少要有 submitted / DONE / 本地落盘 三行，缺任一行就说明该镜没走完，别只看进程退出码。

77. **单 GPU 多项目抢工期：只在「当前段」排队，别把长批量一口气排满** 🌟🌟 — 一台 5090 同时服务两个片子（成片超分 + 新一集）时，用户随时改优先级（"can't wait for the final video" → "I mean <另一个片> that video"）。规则：① 长批量（逐幕超分 / 批量镜）**一段一段提交**，一段完成后再决定是否续跑——把 4 段全塞进 ComfyUI 队列后想换项目，只能干等或白杀；② 换优先级时**只杀 driver 脚本，让 in-flight 那段跑完**（杀掉在跑的等于扔掉 30-45 分钟 GPU 时间），杀完 `GET /queue` 确认 `pending:0`，再起新项目的任务；③ **别用 `pkill -f <脚本名>` / `pgrep -f <脚本名>`** —— 模式串会匹配到你自己那条 shell 命令行，等于把自己 kill 掉（SIGTERM/SIGKILL，实测连中两次而 driver 反而活着）。**heredoc 正文里出现脚本名同样会命中**：`pkill -f "[a]uto_pick.py"` 后跟 `python3 - <<'PY' ... p='auto_pick.py' ... PY` 写在同一条命令里，`-f` 会匹配到这条 shell 自己的命令行，脚本还没改就被 SIGTERM 打断——`pkill` 单独一条命令，改脚本另起一条。用启动时记下的 PID，或 `ps -eo pid,args | grep "[s]r_batch"` 这种括号字面量先看清再 kill；④ 用户问"在等什么/卡住了吗"时直接报当前段号 + 剩余段数 + ETA，不要只回"在跑"。

78. **跨集克隆批量脚本：JOBS 赋值顺序 + 质检提示词必须按项目重写** 🌟 — 新一集复用上一集的 `flux/qwen/h3` 脚本（只改 `ROOT`/`REFS`/`JOBS`）时：① **不要把 `JOBS = JOBS_NEW` 插在原 `JOBS = {...}` 字面量之前**——文件后半段原字典会把它整个覆盖，脚本仍在旧 job 表上跑（报 `KeyError: 'char_cat'` 之类）。放到字面量之后（如 `def main()` 前一行），或直接删掉旧字典；② 克隆后先 dry-run 打印每镜 `mode/dur/节点号`，确认 i2v 与 ref2va 两条分支的键都命中（i2v：114 图 / 131 时长 / 132 prompt / 128 seed / 92 前缀）再真跑；③ 质检提示词同样是项目专属：上一集的"分镜六问"写死了鳄鱼/兔子/河马，拿去审儿童剧只会得到"无鳄鱼无兔子"的废话——换项目必须传 `QC_CUSTOM="<本项目检查项>"`；④ Qwen3.5 会先复述问题清单再给多份重复答案，**只读文件末尾最后一段编号块**（`grep '^[0-9]\.'` 只抓到复述表头，会误判成"没答"）。
    ⑤ **Qwen 三参考模板 `qwen_shot01.json` 外层套了 `prompt` 壳**——自己新写 `cards.py`/`qwen_src.py` 时若直接 `tpl = json.load(...)` 再取 `tpl["5"]` 会 `KeyError: '5'`。必须 `TEMPLATE = TPL.get("prompt", TPL)`。节点号：`5` LoadImage（image1；`6` 作第二参考 image2）、`8` TextEncodeQwenImageEditPlus（字段名 `prompt`）、`12` EmptySD3LatentImage（`width/height`）、`13` KSampler（`seed`，步数 8/cfg 1.0）、`15` SaveImage（`filename_prefix`）。
    ⑥ **改 job 表文件别硬覆盖，也别用 `s.index('}', i)` 切字典** 🌟 — `write_file` 对「本轮没完整读过」的既有文件会拒写（`stale_write_blocked`），此时把新表写成 `h3_jobs_<proj>_v2.py`，再用 `patch` 改运行脚本的一行 import 指向新模块，比先读几百行再整覆盖更快更安全。用脚本按索引替换 `REFS = {...}` 这类字典时，结束位置必须锚行首 `s.index('\n}\n', i)`：字典值里的 f-string（`f"{ROOT}/characters/x.png"`）本身含 `}`，用 `s.index('}', i)` 会在第一个 f-string 收尾处截断，写出的文件报 `SyntaxError: unterminated string literal`；写完立刻 `ast.parse` 再跑。

79. **真人孩子照片 → 角色卡 → 群像参考：群像别让 AI 重画，用 PIL 拼板** 🌟🌟 — 用户拿自家孩子照片做剧（EP11）时的可靠链路：① **一张单人照做一张卡**（`kid_cards.py` 模式：Qwen-Image-Edit 单图参考，prompt 写"保留脸型/五官/眼睛形状颜色/发型发色/肤色/衣服款式颜色 + 干净浅灰白底 + 全身正面微笑 + 不要照片写实风格 + 画面里只有一个孩子"）；② **照片里有多个孩子时绝不能整张当参考**——先 PIL 按横向三等分裁剪（`im.crop((0,0,int(W*0.36),H))` 等，留重叠），再逐张出卡，并在 prompt 里点名"只保留这一个孩子，不要保留照片里的其他孩子"；③ **群像参考图用 PIL 把各卡横向拼**（同高 resize、白底 canvas、gap 40px）当 ref 用，**不要让 Qwen 生成"三人合照"**——AI 重画群像会改衣服、混脸，还会把领带画成两条（提示词写"只有一个结"两轮都治不好）；拼板是确定性的，脸/衣服 100% 等于卡。
    **照片↔角色映射必须逐个确认**：不要按发图顺序假设谁是 Michael/Luke/Ella。用户会连发多张（单人照、合照、车里照、校服照），先让用户指认（"这个是 Ella"），生成卡后再让用户选版本。实测踩过：按顺序假设 kid1/kid2/kid3 → 三张卡全是男孩，女孩 Ella 根本没进来，白跑一轮。
    **合成前先验证**：`group_card` 之类的 AI 群像若出现"双领带/多结/混脸"，立刻换拼板方案，不要继续在第 3、4 版 prompt 上耗。

80. **真人照片角色卡的「一轮一改」迭代协议** 🌟🌟 — 用户看着生成图逐条挑细节时（太老／没胡子／下巴窄一点／头发短一点／戴眼镜／没这么瘦／狗有黑斑／换成卡宴），按下面的节奏走，否则每轮都在重跑整条产线：
    - **一轮只改一项**：把用户这一句话翻成 prompt 里一条硬约束（`他是 40 岁：不要皱纹、不要法令纹、不要眼袋` ／ `脸上完全干净，没有胡子、没有胡渣` ／ `肚子平坦，没有啤酒肚` ／ `头发很短：板寸，两侧推短露出耳朵` ／ `戴黑色细框方形眼镜，镜片透明`），**其它已确认的约束全部原样带上**——否则改 A 丢 B，用户会觉得「又变回原样」。
    - **一拍两版**：同一张参考图跑两个 seed／措辞变体，命名 `char_x_vN`，一次只发两张让用户挑（用户回「第二个好」「最后这个好」）。比一版一版试少一半往返。
    - **像不像优先于卡通化**：单图直接「变成 Pixar 角色」会被拉成标准卡通脸。改成「相似度第一优先：脸型轮廓、五官比例、鼻子、眉眼形状、眼镜款式、发际线全部照图像1还原，只把皮肤和质感做成 3D 卡通渲染」，并**显式写出年龄与体型数值**（40 岁／中等壮实、肩膀宽、手臂有肉、肚子不凸出）——不写数值，模型会自由发挥成老人或胖子。
    - **多参考锁脸**：用户补发第二张正脸时，用双图参考（`photos=[a,b]`）比单图准得多。
    - **一轮失败就换参考照片**，不要在同一个形容词上连调三轮——「还是不像」的根因几乎总是参考照片只有背影／太糊／被截断，换到用户新发的正脸照立刻对。
    - **宠物／道具同理**：按「严格照图像1还原毛色/毛长/脸型/耳型 + 不要狐狸脸/不要长毛/不要黑斑」逐项写否定，用户会连说「毛长一点→太长了→不像→用这张」——每轮把新照片当权威参考，别在旧图上叠加形容词。**毛色斑纹也必须显式否定**（`毛色均匀的单一浅金黄，身上没有任何黑色、褐色或深色斑块/斑点/花纹`）——不写就会自己加斑点。用户中途每发一张新照片就是「这张才是权威」：立刻以它为单图参考重出，旧卡作废，**含该宠物的静帧、拼板参考、已启动的视频批全部一起重来**。

81. **Qwen 三参考模板槽位固定 3 个：不足要补位，超了要拼板** 🌟🌟 —
    - 某镜只有 2 张参考时，模板的 image3 LoadImage 仍指向旧文件名 → 提交报 `Custom validation failed ... Invalid image file: R7_street_bg.png`。提交前补位：`while len(imgs) < 3: imgs.append(imgs[0])`（或用第一张填满），别留着旧文件名。
    - 需要 4 个元素（背景＋角色A＋角色B＋宠物）时，**用 PIL 把「角色B＋宠物」横向拼成一张组合参考**占第三槽（与群像拼板同一招）。让模型自己补出来的宠物，毛色／体型每镜都不一样。
    - 脚本加第二张参考（`photos=[a,b]`）时，**不要先 `pr.pop("6")` 再往节点 6 写图**——KeyError 直接崩；先判断要不要 image2，再决定 pop 哪些节点。

82. **角色卡还在改的时候不要开整片视频批跑** 🌟🌟 — 用户逐轮微调角色时，每改一次卡，所有含该角色的静帧和视频都得重跑。规则：① **只有用户明确说「做视频吧／按这个做／开始」才启动 H3 批量**；② 启动前自检这张卡是否还被描述为不对——「第二个好一点」只是方向认可，「可以了／就这个」才算过；③ 批量跑起来后又要改卡，**立刻 kill driver + `curl -X POST /interrupt` + `GET /queue` 确认 running/pending 都 0**，别让它跑完再重跑（8 镜 ≈ 20-50 分钟 GPU）；④ 用 `stills && videos` 链式后台任务时，杀掉前半段后**后半段可能已经启动**，pkill 完再 `ps` 确认残留 driver 并一并杀；⑤ 链式命令的日志用 `| tee log` 且再套 `grep` 时，上游异常会被吞成「正常结束」——成败看日志里每镜 `DONE` 与 `local ->` 两行是否齐全，不要只看退出码；⑥ 进程状态以 `ps -ef | grep "[脚]本名"` 和日志文件为准，`DONE` 计数与本地 `video/*.mp4` 的 mtime 是唯一硬证据。

⑦ **用户回「继续／做视频吧／太棒了」却没有回答你悬着的那个问题**（如「孩子用旧卡还是照新图重做」）：不要停下再问一遍，按**已经审查通过的资产**做默认直接开跑，消息里一句话声明「我用了 X，要换成 Y 几分钟能改」——重复追问会卡住整条产线，声明式默认既推进又留了回退口。

83. **中途换载具/道具 = 背景卡 + 全部静帧 + 视频批 三级连锁重做** 🌟🌟 — 用户临时说「把她的车换成卡宴」这类改动时，牵连面比想象大：
    - **先重出该道具的专用背景卡**：有车内景/外观类背景资产时，用 Qwen 以**旧背景卡为参考**整张重绘（prompt 只写新车型特征：`黑色保时捷卡宴 SUV、米色真皮座椅、三辐方向盘带盾形车标、中控大屏、金属饰条`），1280×720 横版、无人物；不要只在旧图上加一句「换成某车」——会得到半新半旧的拼贴。
    - **载具描述必须写品牌+车型+外观词**：只写「豪华车/一辆车」会得到随机车型，用户一眼认出不是那台。
    - **重出该批全部静帧**（不只「看得到车」的镜）：同批静帧共享光照与风格，混着新旧两版会出现色温/影调不一致，只补几镜反而更容易被挑出。
    - **已在跑的 H3 批立即停**（pitfall 82 的 kill + `/interrupt` + `GET /queue` 三件套），否则旧资产白烧 20-50 分钟 GPU。
    - 剧本/台词里提到旧车的字句同步改（与 pitfall 72 影响面清查同一动作）。

84. **非人形角色（机器人/机甲）默认会被画成「人形直立」：尺度+支撑结构+姿态三写死** 🌟🌟 — 用户发一张机器人照片要求做成角色卡时，Qwen/Flux 默认输出高个子直立人形。必须在 prompt 里分三点写死，每点配显式否定：
    - ① **尺度**：`圆润的白色小机身，只有儿童膝盖那么高`；
    - ② **支撑结构**：`从机身两侧伸出 4-6 条细长的金属腿，向外张开呈蜘蛛式支撑，关节带金黄点缀，脚尖撑地`（否定：`不要三脚架式直腿、不要人形双腿`）；
    - ③ **姿态**：`趴伏贴地、重心很低`（否定：`不要直立站姿、不要抬起机身`）。
    - 只改一项会来回三四轮（用户会连说「不是这样高」「腿像蜘蛛一样」「不是站立的」）；**第一版就把三点写全**，仍不确定时**一拍两版**（矮身多腿 / 更贴地趴伏）让用户指认编号，比逐轮微调省一半往返。
    - 卡更新后：含它的静帧、拼板参考（`角色+宠物/机器人` 横向拼一张占第三槽）、已启动的视频批全部重拼重出。
    - ④ **腿/支点数量必须照参考图，多一条少一条都算错**：用户会接着说「太像蜘蛛了」——写死 `只有 4 条细长金属腿（前两根、后两根），不要 6-8 条、不要多腿、不要蜘蛛感`；仍不收敛时**用用户新发的那张参考图当唯一权威重出卡**（`photo="r4.jpg"` + `严格照图像1还原腿的数量与形态`），旧卡作废。参考图里机器人本身很迷你时顺带把尺度写进去（`只有儿童膝盖高`），用户对「高度」特别敏感。
    - ⑤ **改名要一次全局替换**：用户把 Meep 改成 Meap 这类改名，`script.md` + `cards.py` + `qwen_src.py` + `h3_jobs_*.py` 里所有出现处（含英文 prompt 正文）同一轮 `s.replace("Meep","Meap")` 全改，再重建拼板参考与文件名常量；只改一处会导致静帧/视频提示词里的名字和卡片名分叉，后面很难对账。

85. **剧本里的每个「生物/角色」都必须在资产表里；多角色静帧出图后必须点数** 🌟🌟 — 两个配套坑，合起来才不漏：
    - **① 资产对账到「名词级」**：剧本写「找外星人／外星人来帮忙修好／送礼物给外星人」时，资产清单里如果没有外星人卡，成片里就真的一个外星人都不会出现（用户直接问「没有看到外星人 能不能加外星人」）。分镜定稿后把剧本里出现的每个人物、生物、关键道具与角色卡/背景表逐项对账，缺的补卡；补生物卡时先给一张设计提案卡（矮胖绿皮肤、大黑眼、触角、银背心＋小扳手这类具体描述）让用户点头，不要写「外星人」让模型自由发挥。
    - **② 加了新帮手角色要重排镜序**：新角色至少占 2-3 镜（登场 → 动手帮忙 → 道谢/送礼），并在提示词里写清「谁修火箭」（外星人 + 机器人一起 vs 只有机器人），否则剧情因果在画面上说不通。改动后逐镜时长、总时长、台词归属同步重算。
    - **③ 群像静帧先点数**：Qwen 三参考合成多孩子场景会**多加一个**（实测三个孩子画成四个，同一张脸出现两次 → 用户「里面最后有两个 Luke 你删掉一个」）。prompt 必须写死人数与性别构成：`画面里只有三个孩子：两个男孩、一个女孩，不要第四个孩子，不要重复出现同一个孩子`；出图后 **ffmpeg 抽帧 + Qwen 点数**验收：`ffmpeg -y -ss 1.5 -i video/s10.mp4 -frames:v 1 qc/s10.png`，追问「画面里有几个孩子，男孩女孩各几个？有没有两个长得一样的男孩（同一个人出现两次）？」。点数这一步要在跑视频批之前对每张多人静帧做，跑完再发现等于整镜重来。

86. **多角色长片（3 分钟级 / 30+ 镜）的稳定路线：全体走 i2v，别用 ref2va 硬撑** 🌟🌟 — 《火星上的 Meap》38 镜实测：ref2va 4 参考在 736×416 单镜要 10-20 分钟（比 i2v 慢 5-8 倍），38 镜要跑 5 小时以上且中途极易被用户改设定打断。**可行路线**：① 每镜先出 Qwen 静帧（3 参考：背景/场景 + 角色拼板 + 机器人或外星人卡），② 全部 H3 i2v 从静帧起（~2-3 分钟/镜，38 镜约 1.5-2 小时），③ 这样**单镜内人脸完全锁定**（视频就是静帧的延展），跨镜差异只剩静帧本身的差异——用户对「同一镜中途换脸」最敏感，i2v 直接消灭这类问题。
    **静帧人数验收：单数字点数只在「纯孩子镜」可用，有成年人的镜改用拼板总览** 🌟🌟 — Qwen 合成三人场景约 1/5 概率多画一个孩子，但**点数本身的边界要先认清**：画面里同时有家长/老师/教练时，问「画面里有几个孩子（成年人除外）？只回答数字」会把大人算进孩子里——实测同一批 43 镜报出 4/5/6，与剧本完全对不上，这种镜的数字等于噪声，拿它判重做只会白跑。做法：① prompt 首行写死 `画面里只有三个孩子——两个男孩和一个女孩，一共三个人；多画一个孩子就是错误`；② **纯孩子镜**（无成年人出镜）才用 Qwen3.5 单数字点数，其余镜改结构化追问 `分别回答：小孩几个、成年人几个、有没有两个长得一样的孩子`，只有「小孩数 > 剧本人数」才判重做；③ 每次点完**每镜出两个 seed 备选**（`<shot>_a`/`<shot>_b`），挑对的那版覆盖 `source/<shot>.png` 再跑该镜视频；④ **最终裁决走拼板总览**：PIL 把所有静帧拼成带镜号标签的缩略图集（3 列 × ~11 镜，`ImageDraw.text` 标 `sNN`，一张 1278×1064 约 4 张全片），一次发用户扫，让用户报镜号——43 镜自己逐张看要半小时，总览只要几十秒，且用户对「全片一致性」只认这种一眼对比；⑤ 出片后对成片再抽 3-4 帧复核。**点数脚本化**：`for f in s02_a s02_b ...; do printf "%s: " $f; QC_CUSTOM="…" qc_reverse.py ...; done`。
    **权威孩子卡（用户自家孩子、照片做的，新片直接引用）**：Michael = `mars_meep/characters/char_g1.png`（小麦色皮肤/黑色两侧铲短/淡黄长袖衬衫+白长裤）、Luke = `char_g2.png`（浅棕/黑短发/蓝白条纹衬衫+深蓝裤）、Ella = `char_g3.png`（白皙/齐肩波波头/红针织帽/米白毛衣+深蓝背带裤）；三人 PIL 拼板 `char_kids3n.png` 用作 Qwen 单槽群像参考——**但只在「三人都要出镜」的镜用**；单人或两人的镜必须换用对应的单人卡/双人拼板，否则三个孩子全被塞进芭蕾教室/球门（见 pitfall 91）。旧 EP11 的 `char_michael4/luke5/ella3` 已被用户否决（“这几针都孩子长相都不对…不是黑人孩子”），别再拿来开新片。
    **注意 h3 批量偶发 `no mp4 in outputs`**：该镜没落盘但已消耗 GPU，批跑结束后逐个数 `grep -c "DONE mm/"` 对比镜数，缺的单独重跑一次即可（重跑前确认 `video/<shot>.mp4` 的 mtime 已更新，不要看 `ls --time-style` 之类的包装输出）。

87. **没有参考照片时怎么造背景和配角：拿已有卡当「底图」重画，别空写 prompt** 🌟🌟 — 新片常要一堆本片专属资产（芭蕾教室/足球场/泳池/马场/车内后排/餐厅/客厅/卧室、芭蕾老师/足球教练/马术教练），用户不会为每个都发照片。两招都用 Qwen-Image-Edit 单图参考（不需要真照片）：
    - **背景**：拿一张已有场景卡当参考图，prompt 写 `把图像1完全改画成[新场景]（不要保留原本内容）：[具体陈设]；画面里不要出现人，Pixar 风格 3D 动画场景`。开头必须写「完全改画成…，不要保留原本内容」，否则会把旧场景元素（红沙、陨石）带进新场景。一次 11 张背景实测全部可用，风格也和主角卡一致。
    - **配角**：拿已有的成年人卡当底图（`base_woman` = 已有的妈妈卡、`base_man` = 已有的中年男卡），prompt 写 `把图像1里的女士/男士改成[职业+年龄+发型+服装+道具]，保留友好的面部风格，只保留他一个人，全身站姿正面微笑，干净浅灰白色纯色背景`。这样不用照片也能拿到与主角同画风的成年人，且不需要跑 Flux。
    - 两招的卡都存 `characters/char_<key>.png`，`cards.py` 里 `JOBS[key] = dict(photo=..., win=..., seed=..., size=...)`：背景 `(1280,720)`、角色 `(1280,1664)`，一次批量跑完再统一发用户审。

88. **角色族裔/肤色/年龄必须写进 prompt，并配显式否定** 🌟🌟 — 只写职业（「足球教练」）模型会自由发挥成任意族裔；用户会当场纠正（「足球教练是白人」）。凡是用户在意的人种/肤色/年龄段，第一版就写成 `她是白人，皮肤白皙、浅棕色头发` / `他是亚洲人，黄皮肤、黑色短发` / `约 40 岁、不要皱纹`，并补一句否定 `不要深色皮肤、不要黑人特征`（或反向）——改卡时**只改这一项、其余已确认约束全部原样带上**（见 pitfall 80）。改完只发那一张新卡，不要重发整批。

89. **加长片长靠「加一幕」，不靠拉长单镜** 🌟 — 用户说「能不能再长一点」时，正确做法是**插一整幕新场景**（新地点 + 5-6 镜 + 一句过场台词，约 +25-30s），而不是把每镜从 4s 拉到 6s（单镜变长会让节奏拖、H3 也更容易崩）。流程：① 在剧本里插入新幕并**重排全部镜号**（后续幕整体顺移，别留空号）；② 重算总时长并改文件头注（用户会拿「三分钟」对账）；③ 新幕需要的背景/角色卡一次补齐再开跑；④ 合并 ORDER 列表按新剧情序写一遍（别只按文件名排序）。用户按「场景」提需求（「他们三个去骑马」）时默认给 5-6 镜：到达 → 各自体验 → 一个翻车笑点 → 集体合影/告别。

90. **从 Pi 直连 ComfyUI 提交 payload：urllib POST 最省事，参考图仍要走 input/** 🌟 — `{"prompt": payload, "client_id": "..."}` 直接 POST 到 `http://192.168.178.104:8188/prompt`（urllib.request），body 不用落盘也就没有 Windows 路径/引号问题；提交失败时把 HTTPError 的 body 读出来，`node_errors` 会精确点名缺哪张图。**注意两个必须做对的点**：① 参考图/首帧必须 `scp -O` 到 `D:/Comfy_UI/ComfyUI/input/<name>`（LoadImage 只认 input 目录，传到用户家目录会报 `Invalid image file`）；② 新写 `cards.py`/`qwen_src.py` 时模板外层有 `prompt` 壳（`tpl = raw.get("prompt", raw)`）；③ **克隆上一部片子的 `h3_run.py` 时，`client_id` 和 `filename_prefix` 必须一起改**（如 `mm/`→`kd/vid_`、`marsmeep`→新项目名）——只改 `ROOT` 会让新片产物落进旧片的 Windows output 子目录，取回时和旧片同名镜头混在一起，事后分不清哪份是哪版。

    ⑦ **改卡/补镜的 fix 脚本必须先校验 key 再动手** 🌟 — 「挑几镜重出」的脚本常写成 `for k in keys: refs,seed = UPD[k]`，一旦命令行多传一个不在表里的镜号就在**循环第一步**抛 `KeyError`，整批一镜未跑而日志已被清空；先 `missing=[k for k in keys if k not in UPD]` 打印并过滤，再进入生成。批跑中途静默退出（日志停在某镜、进程消失、ComfyUI 队列里还留着没人认领的任务）也是常态：恢复时**用期望镜号列表减日志里的 `DONE` 行**算出缺口，只补跑缺的那几镜，并把已完成镜号写进 state 文件，别从头重跑（每镜 1-3 分钟 GPU）。

92. **多孩子同框的人数收敛：拆分参考 + 自动重试，别指望一句「只有三个孩子」** 🌟🌟 — 「背景 + 三孩拼板 + 大人卡」的组合里，Qwen 会把第三个孩子画成第四个（同脸复刻或凭空多加），实测约一半概率；把拼板换成「两个男孩拼板 + 单个女孩卡」（3 参考上限让位给人数正确，大人只写文字）后仍需掷 1-2 次种子才中。可执行的做法：
    - ① **参考按镜拆分**（见 pitfall 91）：群像镜 = `[背景, BOYS2 双人板, ELLA 单卡]`，成年人只写文字描述（教练/家长外貌靠 prompt，不占槽）；prompt 首行 + 结尾各写一次 `小孩必须正好三个：两个男孩 + 一个女孩；只有一个女孩，不要第二个女孩，不要第四个孩子`。
    - ② **每镜多出 1-2 个种子备选**（`<shot>_c` / `<shot>_d`），用 `scripts/group_shot_autopick.py` 的循环：出图 → QC 点数 → 命中目标人数就 `os.replace` 覆盖 `source/<shot>.png` → 未命中换下一个种子（默认上限 3-4）。整片 40+ 镜时这是唯一省人力的方式。
    - ③ **QC 判据要分层用**：单数字追问（「有几个小孩？成年人不算，只回答数字」）**只作粗筛**——画面里有家长/教练或在水里时会报 5/6/8/22 这类纯噪声（把成人算进去、或数水花），不能拿来判重做；`逐个人列出：儿童还是成年人、性别、上衣颜色` 在陆地场景可靠、水景仍会抽；**最终裁决永远是拼板总览让用户扫一遍报镜号**（剪一张带 sNN 标签的缩略图集，用户几十秒就能点出问题镜）。
    - ④ **3 个种子还不中就改构图，不要继续掷骰子**：把同框孩子减到 2 个（近景/背身/局部）、换机位、或让第三个只露出半个身子——构图收窄比反复换 seed 稳定得多，也省 GPU。
    - ⑤ **静帧人数没全绿之前不要开整片视频批**：H3 每镜 2-3 分钟、40 镜就是 2 小时，静帧改一次全批白跑；先 `grep -c "DONE"` 对账镜数、拼板总览过用户眼，再起视频。

93. **角色年龄/体型改设定：写比例数值 + 两张卡，别只改年龄数字** 🌟🌟 — 用户说「她只有两岁半」时，只把「7 岁」改成「2 岁半」会得到「缩小版大孩子」（用户直接回「你做的太成熟了」）。写法：`严格按照幼儿体型比例：头更大、身体更短更圆、四肢短粗、脸颊圆润有婴儿肥、身高只有哥哥们的一半`，并显式否定 `不要学龄儿童身材、不要长腿`；同一角色**出两张卡**——日常服一张、剧情专用服（芭蕾练功服等）一张，场景服卡用「服装照 + 该角色卡」双参考生成（pitfall 91 末段）。改完的连锁面与任何换卡一样：重建 `char_kids3` 拼板、`grep` 出所有含她的镜换 ref + 新 seed 重出静帧、剧本角色行注明年龄/发型、再重跑这些镜的视频。用户会接着补细节（「ella 是长头发」）——每轮只改这一项、其余已确认约束原样带上（pitfall 80）。

## 长剧（5 分钟级）制作模式 🌟（2026-08 EP08 实测）

用户做 5 分钟长剧（《Michael 的牙齿保卫战》）时采用的结构，与 30-60s 短剧不同：

- **分幕制作，逐幕审查**：5 分钟拆 4 幕（每幕 ~75-90s），每幕 6-7 镜。**先做第一幕（~30-60s）完整跑通试水**，用户确认效果后再铺开后续幕——避免 5 分钟白跑。机器时间预估要提前对齐：5 分钟 ≈ 20-30 段 H3（单段上限 15s）+ 对应超分，纯机器 5-8 小时 + 逐段审查交互，实际 2-4 天。先给用户现实预期再开工。
- **新角色卡先行**：长剧常引入新角色（妈妈/牙医/蛀牙菌）。先生成角色卡（Flux.2-Klein 1280×1664 或 z_image 快速试水，见上表）→ 反推自审 → 用户确认 → 再建背景。同系列角色卡服装/风格描述要锚定已有主角（如 Michael 红卫衣，妈妈就米色针织衫+牛仔裤）。
- **群像镜头要"队友"角色卡（EP09 实测）** 🌟 — 训练场、社区宣传这类多人场景，画面里只有主角一个人会显得空旷（消防站只有一名消防员）。用户主动问"消防员要不要多生产几个"→ 补 3 张同制服队友卡（不同年龄/体型：年轻瘦高男/中年壮实男/年轻女消防员）用于群像镜头，配角不需要台词。规则：剧本里出现"集体/团队"场景（训练场、集会、教室、广场宣传）时，主动补 2-3 张同风格配角卡（复用主角制服/服装描述 + 差异化年龄体型性别），避免画面冷清。
- **资产盘点先行**：动工前列清单——已有角色（R1_michael）/背景（ep01_bedroom_bg）/声克隆（michael_kid.mp3）直接复用，缺的（浴室/牙科诊所/口腔微缩世界背景）才新建。
- **逐镜背景映射表（EP08 教训）** 🌟 — 分镜表定稿后，**把每一镜用到哪个背景列成映射表**（镜 1.1/1.2/1.4/1.5 → 卧室，1.3 → 浴室，2.x → 口腔微缩，3.x → 诊所），和背景清单对账：清单里没有的背景 = 漏建。EP08 用户当场抓出"Act 1 卧室镜×4 没有卧室背景"——剧本里 4 个镜头要用的背景根本没进生成清单。映射表在写剧本时就同步维护，背景生成前先对账，别等镜头要用了才发现缺背景。
- **资产查漏+去重双审计（EP09 实测）** 🌟 — 用户要求"仔细读脚本查漏 + 去掉重复的道具/背景"时：①**查漏用全量映射表**：不只背景——逐镜列「道具+人物+背景」三列（1.3 叠放消防服→缺防护服道具；4.2 架云梯→缺云梯道具），对白/动作里提到的实体都要有资产对应；说话人表（S1/S2/S3...）逐个核对角色卡是否齐全（EP09 老板娘 S4 有台词但角色卡漏建）。②**去重用生成提示词当 ground truth**：vision 不可用时（413/503），把每张图的**生成 prompt 当权威内容清单**互相比对——背景 prompt 已内嵌的实体，独立道具卡就是冗余：garage 背景含 "red fire truck parked inside" → truck 道具卡删；plaza 背景含 "promotion booth + red banner + posters" → blackboard 道具卡删。**执行手段**：全部资产批量跑 Qwen 反推「看图」（`qwen3-vl-local` skill 批量反推模式，13 图一次 ~15-20min），反推文本能抓 prompt 之外的问题（EP09 blackboard 反推发现拼写错误 "FIRE SAFENTY"）。③**规则**：独立道具卡只在该道具需要特写/或任何背景都不含它时才生成；生成前先扫一遍背景 prompt，避免做重复卡。
- **批量源图提交前：参考图全集预检（EP09 Act 1 实测）** 🌟 — Qwen 三参考批量提交前，把**所有镜头引用的参考图文件名**（含旧资产/跨集共享资产）与 Windows `input/` 实际文件做 diff。EP09 首轮只上传了 4 张新角色卡就提交 Act 1 三镜，漏了老卡（firefighter/granny/cat），3 镜全报 `Custom validation failed ... Invalid image file: ep09_char_firefighter.png`——**node_errors 会点名缺失文件**，按名补传重提即可，不损坏队列。预检命令：`ssh liuyi@192.168.178.104 'cmd /c dir /b D:\Comfy_UI\ComfyUI\input'` 列全 input，把 shots 引用的 img1/2/3 集合与清单比对，缺哪个补哪个（一次 scp 全补齐）。规则：**新集开工首轮源图提交前先做一次 input/ 全集核对**——角色/背景/道具分散在多个历史批次上传，别假设都传过。
- **蛀牙菌等原创怪物**：给用户"紫色圆胖小恶魔+白牙护甲"这类具体设计提案让用户点头，不要只写"小怪物"让模型自由发挥（Flux 会自由发挥成四只角）。
- **夜间批量流水线 + 早晨审查模式（EP08 定案）** 🌟🌟 — 用户授权"你继续生成所有的Act，我明天早上审查"时，写**断点续跑流水线脚本**（模式见 `references/night-batch-pipeline.md`）：`epXX/scripts/night_pipeline.py` 每阶段完成写 `night_state.json`（act2_done/act3_src_done/...），重跑自动跳过已完成阶段；脚本末尾自动生成 `NIGHT_SUMMARY.md`（分幕列 ✅/❌ 文件清单）；再配 **cron no_agent 看门狗**（`~/.hermes/scripts/epXX_night_watchdog.py` 每 30 分钟：完成→stdout 输出总结自动推送微信，未完成→静默，>8h→报诊断+进程存活状态）。**两个必踩的坑**：① 流水线内 Qwen 源图生成后**必须 scp 上传到 Windows `input/`**（H3/反推按文件名读图），不能只在本地落盘——EP08 首跑 Act 4 H3 全报 `Invalid image file`、反推 0/6；② **失败不能标记 done**——`submit()` 返回 None（node_errors 非空）时跳过该段且不置 done 标志。EP08 首跑把失败阶段无条件置 true，导致"看似 18/18 完成、实为 6/18"（Act 3/4 视频全缺）。修完重跑前先核对 `night_state.json`，把实际失败的阶段重置为 false。**③ 监控健康检查 curl 的 `%%{http_code}` 经 SSH→cmd 传递会变字面量**，`comfy_ok()` 永远 ≠"200" → `wait_pid` 死循环空转（日志零输出、队列空但进程活着）。修复：用双引号形式 `cmd /c curl -s -o NUL -w "%{http_code}" ...`（EP09 实测）。**④ Qwen 源图 `filename_prefix` 必须用完整镜头名**（如 `ep09/ep09_a2_s01`），不能截尾（`name[-4:]`→所有幕的 s01 都叫 `s01`，Windows output 挤成 `_s01_00001_` 递增编号、跨幕冲突难取回）。**⑤ 后台跑流水线用 `python3 -u`** 否则 stdout 缓冲导致日志长时间为空、无法判断是否卡死。**⑥ 剧本"总时长"头注常与逐镜标注秒数矛盾**（EP09 头注 840s vs 逐镜合计 283s）——生成前先算总和与用户对齐，别默认头注为准；用户选"按剧本标注"时以逐镜秒数为准。**⑦ 幂等跳过检查是全量重做的毒药（EP09 v2 重跑实测）** 🌟🌟 — `os.path.exists(local) and getsize>50000` 跳过逻辑对"同版本断点续跑"安全，但对"换了主模型/改了 prompt 的全量重做"是灾难：EP09 v2 用新主模型重做 28 段，脚本发现 `video/ep09_*.mp4` 旧文件已存在→**25/28 段直接跳过**，只生成了 3 个新命名的段就报"完成"（H3 段 29/28 虚高=glob 把旧文件也算进去了）。**修复**：换方案/换模型全量重做前，先 `mv video/ep09_*.mp4 video/v1_backup/` + `rm source/ep09_a[2-7]_*.png`（清掉旧产出）+ `rm night_state_v2.json`（重置状态），再启动；改完脚本后核对**产出文件时间戳/计数**而不是只信状态标志和总结（`ls video | wc -l` + 对比新旧文件 mtime）。**⑧ 超分延后到用户审核后（EP09 用户偏好）** — 用户明确"不需要超分，等我全部审核通过再做超分"：流水线加 `--sr` 命令行开关，默认只跑 源图→反推→H3，超分+合并阶段 `if '--sr' in sys.argv` 才执行。审核通过后 `python3 scripts/night_pipeline.py --sr` 续跑剩余阶段（state 里 `sr_v2_done` 未置，断点续跑天然支持）。**⑨ 用户中途叫停（EP09 实测）** — 用户说"先停止跑所有的视频"/"停下所有h3的工作流"时：① `kill` 本地流水线后台进程；② **必须再 `curl -X POST http://127.0.0.1:8188/interrupt`**——kill 本地进程只停提交端，**已提交进 ComfyUI 队列的 H3 任务仍会继续跑完**（ref2va/多段排队时尤其明显）；③ `GET /queue` 验证 `running:0 pending:0` 才算停净；④ 已产出的部分产物（源图/已完成的视频）保留，重启用断点续跑从断点继续。

**⑩ 按幕超分可行（EP09 实测，修正早期"整幕会崩"结论）** 🌟🌟 — 2026-08 EP09 把 29 镜先按幕硬切合并成 7 段（每幕 35-65s），逐幕 SeedVR2 超分（每幕 ~45-60 分钟），**7/7 全部成功**（act1-7 = 17/25/33/22/21/17/10MB）。**整片（5 分钟 314s）单次超分会崩，但 30-65s 的幕级分段安全**。用户明确偏好"按幕做超分，然后合并"：先按幕合并 → 逐幕超分 → 再合并成片，**不要逐镜超分**（29 次太慢）。超分产物命名 `final/ep09_sr_act{1..7}.mp4`（不是逐镜 `_s01` 那种），合并清单按幕序写。

**⑪ 超分前先确认最终交付版本（EP09 用户纠正）** 🌟🌟 — 用户质问"你确定只超分需要的幕，不是所有版本的幕都要超分"：EP09 有**两个成品方向**（硬切版 vs 幕间转场版），我先盲目把 7 幕超分（硬切用途），但用户要的是转场版。**教训：超分是长耗时 GPU 活，动手前必须确认最终交付哪个版本**——转场版用未超分版本先做（用户指定"用不超分的版本做一个带转场版本"，ffmpeg xfade 滤镜层转场，重编码 34MB/5分11秒），超分只对最终选定的版本执行。交付时列出全部版本表（分辨率/转场/时长/大小）让用户选。

**⑫ ComfyUI 崩溃恢复：稳健等待模式（EP09 实测）** 🌟🌟 — 长任务（每幕超分 ~1h）期间 ComfyUI 可能崩溃重启（`/system_stats` 仍 200 但 **history 清空、队列丢任务**，日志显示重新加载所有 custom_nodes = 重启过的铁证）。死等 history 超时会卡死（旧脚本 wait 7200s 干等）。**稳健版 wait 逻辑**：① `comfy_ok()` 失联 → 打印"等待恢复" sleep 30 继续；② history 查到 completed → 取回；③ **队列空（`queue_running+pending==0`）但 history 里 pid 未完成持续 >2 分钟 → 判定任务被崩溃吞掉，返回 False 让上层重提交**（最多 3 次 attempt，间隔 90s）；④ 每幕完成后立即 scp 取回落盘（act1-4 崩溃后已保留，只需续跑 act5-7）。**崩溃后续跑脚本**：跳过已存在产物（`getsize>50000`），只提交缺失幕。诊断崩溃：`powershell Get-Content user\comfyui.log -Tail 300 | Select-String error/OOM/Traceback`（但重启后的日志只显示启动记录，崩溃前报错已被覆盖）——判断崩溃与否用**队列空 + history 丢 pid + 日志时间戳断档**三者结合。

**⑬ ffmpeg 幕间转场（EP09 实测）** 🌟 — 用户要"幕间淡入淡出"版：镜头间保持硬切（动画片节奏），**幕与幕之间 0.5s fade**。做法：① 7 幕各自硬切 concat（`-c copy`）；② `xfade=transition=fade:duration=0.5:offset=X` 滤镜链（**必须重编码**，不能 -c copy）；③ offset 计算：`offset_k = sum(dur[0..k]) - 0.5*k`（前 k 次过渡已缩短 0.5s）；④ 总时长 = 硬切总长 - 0.5×(幕数-1)（EP09: 314.4s → 311.4s）；⑤ **音频处理**：7 幕音频 concat 后比视频长 2.5s，mux 时 `-t <视频时长>` 截断对齐。H3 prompt 内转场另见 `minimax-h3-prompt` skill（cut/dissolve/fade/wipe 措辞）。

**⑭ 插幕顺序核对：字母后缀镜名排序陷阱（EP09 用户抓出）** 🌟 — 新增插幕用字母后缀命名（a3_s01 和新增的 a3_s01a），合并 ORDER 列表时**按字典序/手写顺序容易把 s01a 排到 s01 前面**（EP09 合并时 `ep09_a3_s01a ep09_a3_s01` 顺序颠倒，用户抓出"3.1 和 3.1a 的顺序是不是颠倒了"）。正确剧情顺序：3.1（老板娘呼救）→ 3.1a（消防车赶到停路上）→ 3.2（拉水带救火）。**教训：合并清单必须按剧情时间线人工核对，不能按文件名排序**；插幕（a/b/c 后缀）在 ORDER 列表里的位置要对照分镜表逐项检查，合并后抽查过渡点衔接是否合理。
91. **演员按镜分配：每镜只给「这镜该出现的角色」的参考卡，群像拼板只用于全员同框** 🌟🌟 — 用户说「分开」（「小女孩芭蕾，两个男孩去踢球」）时，问题不在 prompt 而在参考图：若所有镜都拿三人拼板当参考槽，Qwen 会把没戏份的孩子一起画进教室/球场（实测芭蕾单人镜出 4 个孩子）。做法：① 为每个孩子各建一张**单人卡**（`char_michael/luke/ella`，从已定版卡 copy）+ 需要时 PIL 拼**双人板**（`char_boys2`）；② `JOBS` 里逐镜写 `refs=[背景, 该镜角色卡, 该镜大人卡]`——芭蕾镜 = `[BALLET, ELLA, 教师]`，足球镜 = `[FOOT, BOYS2, 教练]`，车上/晚上全家镜才用三人拼板；③ 描述文字逐镜切换（`KIDTXT = {KIDS/BOYS2/MICHAEL/LUKE/ELLA}` 按 refs 命中的那个拼进 prompt），不能所有镜都写「三个孩子」；④ 单人镜补一句「画面里只出现 X 一个孩子（另外两个孩子不在这个场景）」。
    **角色设定变更 = 换卡 + 该角色全部静帧重出**：用户中途改设定（「妈妈长头发」「足球教练是白人」「游泳教练白人光头」）时，① 先只重出那一张卡（变体命名 `char_lisa_long`/`char_football_coach`），改完只发那一张让用户确认，不要重发整批；② 用户点头后 `grep -l` 找出所有引用该卡的镜（妈妈：早餐/接人/泳池边/骑马/晚饭/盖被子/关灯），**逐个换 ref + 换新 seed 重出静帧**，再重跑这些镜的视频，最后重拼；③ 剧本里的角色行同步改（注明「长发」「白人光头」便于对账）。
    **开车的人必须是成年人** 🌟 — 车外/驾驶座镜头模型会把小孩放进驾驶位；prompt 写死 `驾驶座上是一位成年男性（40 岁、黑框眼镜、寸头），双手握方向盘` + 否定 `开车的人必须是成年人，绝对不能是小孩；后排孩子看不清、不要出现孩子的脸`，并把成年人卡放进参考槽。
    **用户发服装照时做「服装+角色」双参考卡** 🌟 — 用户发一张芭蕾服/校服照说「穿这样」时，不要只靠文字描述色彩：Qwen-Image-Edit 双参考（ref1 = 服装照，ref2 = 该角色卡）+ prompt `严格保留图像2里角色的脸/发型，服装完全照图像1：同样款式、同样颜色和细节，不要自己改颜色加装饰`，输出 1280×1664 的 `char_<role>_<outfit>.png`，确认后用这张替换该角色在该场景的参考槽，并重出该场景的静帧与视频。
    **跨片复用同一批孩子时，先复述一次「一共三个孩子，两个男孩一个女孩」** — 用户换新片但沿用上一部的人物时（照片做的 `char_g1/g2/g3`），静帧阶段还会反复纠正人数与长相；开工前一句话确认「继续用这三张卡、两男一女」，能把后面的返工减一半。

## 参考文档

- `references/web-workbench.md` — 网页工作台（/home/pi5/cartoon_studio）：FastAPI+SQLite 数据模型、版本链/审核队列/流水线阶段、**审核→打回→改提示词→重提→再审 闭环**、重跑模板 patch 三坑（`{"prompt":...}` 解包 / class_type 继承 / seed 随机化防缓存）、agent 辅助（`hermes chat -q ... --oneshot --format stream-json`）、权限与 UI 坑。要改工作台或加页面先读它。

- `references/production-lessons-2026-11.md` 🌟🌟 — **生产实战教训合集（2026-11）**：NAS/OpenSSH 10 兼容与 paramiko 方案、H3 参数只认节点链接、超分必须按幕拆段、背景要求干净空旷（禁轮胎堆/油桶）、**步步人工审核纪律**、tracker 唯一真相源、长任务进度汇报、显存进程卫生、发布环节另见 publishing skills。新接手的人先读这篇。
- `references/minimax-h3-video-workflow.md` 🌟 — MiniMax H3 视频工作流（2026-08 启用替代 Wan/LTX：模型清单、节点、参数、pruned 文件名坑、能力对照）
- `references/seedvr2-upscale.md` — 图片/视频超分（SeedVR2 3B + ESRGAN 系；API 参数名 ≠ UI widget 顺序的坑）
- `references/night-batch-pipeline.md` 🌟 — 夜间批量流水线模式：断点续跑脚本 + cron 看门狗推送总结 + 两个必踩坑（源图必须上传 Windows input/；失败不能标记 done）
- `references/parody-remake-workflow.md` — 翻拍/模仿模式：源视频分析→分镜映射，真人写实风格适配
- `references/wan22-gguf-lora-workflow.md` 🌟 — Wan 2.2 GGUF + LoRA 4步加速工作流详情
- `references/wan22-i2v-animation-tips.md` 🌟 — 动画质量：走路帧数、站姿、远景占比、服装一致性
- `references/wan22-standard-prompts.md` 🌟🌟 — Wan I2V 正负向 prompt 标准模板（走路/对话/走远 + 负向模板）
- `references/qwen3vl-source-image-qc.md` — Qwen3VL 本地源图质检（本地方案）
- `references/audio-sync-recalculation.md` — ffprobe 实测时长 + adelay 重算
- `references/shot-reordering-workflow.md` 🌟 — 分镜后期重组模板
- `references/character-card-pipeline.md` 🌟 — 参考图→角色卡/背景流程：Qwen3.5 反推、4x 放大、单/双参考锁脸、真人照片卡通化的四类硬约束、宠物卡与「人+宠物」PIL 拼板、逐轮微调节奏
- `references/qwen-3ref-api-payload.md` 🌟 — Qwen 三图参考 API 提交格式
- `references/qwen-multi-reference-prompt-template.md` — Qwen 提示词模板
- `references/flux-klein-api-workflow.md` — Flux.2-Klein API 格式
- `references/qwen-image-edit-txt2img.md` 🌟 — Qwen-Image-Edit **纯文生图**（无参考图，一次性图片/随手图；中文 prompt 可渲染中文文字如药盒"康复药"；urllib 轮询 405 坑）
- `references/prop-compositing.md` — 道具跨场景一致性
- `references/wan-template-recovery.md` — Wan 工作流模板从 ComfyUI history 恢复
- `references/master-background-img2img.md` — 统一背景图方案
- `references/voice-cloning-pipeline.md` — IndexTTS2 声音克隆管线
- `references/happy-children-ep01-log.md` — Happy Children 第一集实操记录
- `references/from-scratch-workflow.md` — 从零生成漫剧快速流程
- `scripts/flux_klein_batch.py` 🌟 — Flux.2-Klein GGUF 批量出图（角色卡/背景多张一次跑完 → 轮询 → base64 取回 → PIL 尺寸校验）；新项目开工只改顶部 `JOBS` 表
- `scripts/qwen_3ref_batch.py` 🌟 — Qwen-Image-Edit 2511 三参考批量合成（`REFS` 代号表 + `JOBS` 逐镜 prompt → 自动上传 input/ → 提交 → base64 取回）；新集只改顶部两张表 + `PREFIX`
- `scripts/qwen35_qc.py` 🌟 — Qwen3.5-27B 看图质检器（`QC_MODE=scene` 分镜六问 / `QC_CUSTOM="一问一物"` 定向追问；已内置 preset_prompt 枚举与 max_size=1024 两个必改项）
- `scripts/group_shot_autopick.py` 🌟 — 多人镜人数收敛：出种子 → Qwen3.5 点数 → 命中目标孩子数即覆盖 `source/<shot>.png`，最多重试 N 次（配合 `pick3.py`/`pick_split.py` 式的 2 变体批跑使用）
- `scripts/h3_ref2va_batch.py` 🌟 — MiniMax H3 ref2va 批量提交（`REFS` 代号表 + `JOBS` 六段英文 prompt → 自动上传 → 轮询 → 挑 `.mp4` 输出 → base64 取回）；已内置参考槽位自动裁剪、SaveVideo 输出解析、Windows 取回三个坑

**弃用归档**: `references/legacy-bernini-ltx.md`（BERNINI + LTX 2.3 + smoothMix 旧管线）
