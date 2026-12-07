# 执行方案 · 《它跳得够妖娆》5 秒样片（兔子 × 原片动作 × 原音轨）

> 对应需求单：`demands/2026-12-08-ai-animal-dance.md` v1（Owner 已拍板复用参考音轨，D-20261207-15）
> 提出：开发部（设计侧）｜渲染：生产会话（A 方案）
> 本次只交 **角色卡方案 + SCAIL 工作流评估 + 5 秒样片输入/验收 + 三步动作**，**不渲染、不占卡**。

## 〇、结论先说

1. **技术上可行**：工作流 `Scail2+V1 视频 动作和人物 迁移.json` 的 6 个依赖权重**全部在位**（已 ssh 逐项核对），节点链路完整（`WanSCAILToVideo` + `WanVideoAddSCAILPoseEmbeds/ReferenceEmbeds` + `SAM3_VideoTrack` + 两段 `SamplerCustom` + `GIMMVFI` 插帧）。
2. **但有三处坑必须先处理**，否则 5 秒样片会白跑：
   - **参考片自带黄字幕**「我跳的够妖娆吧」烧在画面上，SCAIL 只替换主体，**背景文字会留下来**；
   - **帧率窗口对不上**：`WanSCAILToVideo` 的窗口是 **81 帧**，参考片 25fps 的 5 秒是 125 帧 → 必须把输入重采样；
   - **工作流不出声**：`VHS_VideoCombine` 只产出视频，原音轨要单独 mux。
3. **5 秒样片只判两件事**：动作像不像、形象崩不崩。判过再谈 15 秒。

## 一、兔子主角（角色卡方案）

### 1.1 设定（写给生产会话，也写给后续 P1/P2 复用）

| 项 | 定 |
|---|---|
| 代号 | `dance-rabbit` |
| 形态 | **3D 毛绒质感、直立拟人**（跟参考片的小猪同一套质感语言，否则动作迁移会"卡通感不一致"） |
| 体型 | chibi 比例：头大身圆、短手短脚、耳朵竖起（耳朵是辨识度锚点，动作里会甩） |
| 颜色 | 奶白身体 + 浅粉耳内，黑豆眼、粉色小鼻 |
| 服装 | **不穿**（参考片小猪也没有服装；加衣服会在迁移时抖、也难保一致） |
| 背景 | 纯浅灰摄影棚渐变（与参考片同款），**不要场景道具** |
| 命名 | `assets/characters/dance-rabbit.png`（新线 `它跳得够妖娆` 专用，**不借 comedy-\* / insight-\* 任何资产**） |

### 1.2 出图方案（3 张候选，交给 Owner 选，同 D-20261202-06 的规矩）

用 `scripts/h3_image.py`（H3 生图走 ComfyUI，属生产会话渲染）：

```bash
python3 scripts/h3_image.py \
  --prompt "Full-body 3D plush cartoon rabbit, chibi proportions with a big round head and small body, cream white fur, soft pink inner ears, black bead eyes, small pink nose, standing upright on two legs facing the camera, arms relaxed at its sides, soft studio grey gradient background, soft top light, product-render quality, no clothes, no text" \
  --out assets/candidates/2026-12-08/dance-rabbit-a.png --w 720 --h 960
```

再出两张变体（只改姿态与耳朵角度，不改长相）：
- `dance-rabbit-b`：**3/4 侧身、一只耳朵歪着**（检查侧面是否还像同一只）
- `dance-rabbit-c`：**半蹲蓄力姿态**（对应"登场"起势）

> 选定后另存 `assets/characters/dance-rabbit.png`，并写进 `assets/README.md` 的新线区块。

## 二、SCAIL 工作流评估（实测核对，不是照文档抄）

### 2.1 依赖清点（`D:\Comfy_UI\ComfyUI\models\` 实查）

| 依赖 | 路径 | 状态 |
|---|---|---|
| SCAIL2 主权重 | `diffusion_models\SCAIL\wan2.1_14B_SCAIL_2_fp8_scaled.safetensors`（16.5 GB） | ✅ |
| 加速 LoRA | `loras\lightx2v_I2V_14B_480p_cfg_step_distill_rank64_bf16.safetensors` | ✅ |
| VAE | `vae\wan_2.1_vae.safetensors` | ✅ |
| 文本编码 | `clip\umt5_xxl_fp8_e4m3fn_scaled.safetensors` | ✅ |
| CLIP Vision | `clip_vision\sigclip_vision_patch14_384.safetensors` | ✅ |
| SAM3 分割 | `checkpoints\sam3.1_multiplex_fp16.safetensors` | ✅ |
| GIMM 插帧 | `interpolation\gimm-vfi\gimmvfi_r_arb_lpips_fp32.safetensors` | ✅ |

**没有缺件。** 工作流里 152 个节点，关键链路：`VHS_LoadVideo` → `SAM3_VideoTrack`（track 主体 + 生成 mask）→ `WanSCAILToVideo(81 帧, 512×896)` → `SamplerCustom` ×2 → `VAEDecode` → `GIMMVFI` 插帧 → `VHS_VideoCombine`。

### 2.2 三个坑与解法

| # | 坑 | 证据 | 解法（写进 5 秒样片输入） |
|---|---|---|---|
| **K1** | 参考片有**烧死的黄字幕**，SCAIL 只换主体不换背景，字会留在成片里，与我们自己的文案打架 | 抽帧可见每帧顶部固定「我跳的够妖娆吧」 | **输入前先把参考片顶部 12% 裁掉**（720×960 → 720×845，再缩放回 720×960），或用 `SAM3_TrackToMask` 把字幕区并进 mask；两条都做更稳 |
| **K2** | `WanSCAILToVideo` 窗口 **81 帧**；参考片 25fps 5 秒 = 125 帧，直接塞会截断或错位 | 节点 `widgets_values` 首项 352×640 / 81 帧；`VHS_LoadVideo.force_rate=24` | **把输入重采样到 16fps**：`ffmpeg -i ref.mp4 -vf fps=16,scale=720:960 -t 5.06`，得 **81 帧整**，与窗口一一对应；`VHS_LoadVideo` 的 `force_rate` 改 16 |
| **K3** | 工作流出的是**无声视频**（`VHS_VideoCombine` 只有画面） | 节点无音频输入 | 合成时单独 mux：`ffmpeg -i out.mp4 -i ref_audio.m4a -c:v copy -c:a aac -af "volume=-1.5dB" -shortest` |

另记一条：`GIMMVFI_interpolate` 会把 81 帧插到 ~162 帧，`VHS_VideoCombine` 的 `frame_rate` 在几个输出节点里是 16 / 11.55 / 8 三种不一致值——**只认其中一个输出口，并在合成时统一重设 fps 与时长**（目标 5.0±0.3 秒），不要拿工作流默认值直接交付。

### 2.3 备选路线（若 SCAIL 三次不过）

退回「关键姿态帧复刻」：从参考片抽 5–6 个关键姿态（登场/摆臂/踢腿/自夸定格），用 tela 首尾帧逐段驱动。慢、但可控；只在 SCAIL 判负后才用。

## 三、5 秒样片的输入清单（生产会话照此执行）

### 3.1 素材预处理（Mac 侧，无需 GPU）

```bash
# 1) 裁掉顶部字幕带（参考片 720×960，字幕约占顶部 12%）
ffmpeg -v error -y -i research/refs/20261207-rednote-6a90e467.mp4 \
  -vf "crop=720:845:0:115,scale=720:960,fps=16" -t 5.0625 \
  -an /tmp/dance-ref-5s.mp4        # 应得 81 帧

# 2) 抽原音轨（同时降 1.5 dB，防二次削顶）
ffmpeg -v error -y -i research/refs/20261207-rednote-6a90e467.mp4 \
  -t 5.0625 -vn -c:a aac -b:a 192k -af "volume=-1.5dB" /tmp/dance-ref-5s.m4a
```

> 参考音轨本身 mean −7.8 dB / peak 0.0 dB（已削顶），**任何一步都不要再加音量**。

### 3.2 工作流参数（在 `Scail2+V1 视频 动作和人物 迁移.json` 里改 4 处）

| 项 | 改成 | 说明 |
|---|---|---|
| `VHS_LoadVideo` | 载入 `/tmp/dance-ref-5s.mp4`，`force_rate` = **16** | 与 81 帧窗口对齐（K2） |
| `WanSCAILToVideo`（用 217 那个输出口） | 尺寸 **512×896**，`frames` = **81** | 竖屏比例 0.571，接近 9:16 |
| `LoadImage`（参考图） | `assets/characters/dance-rabbit.png`，先 resize 到 1024×1024 crop | 主体替换用 |
| 提示词 `CLIPTextEncode` | `a cute 3D plush cartoon rabbit with cream fur and long ears, dancing on two legs, full body, same studio background` | 负向保持空 |

> 其余节点（SAM3 检测人数 1、采样步数、LoRA 强度 1.0）**保持默认**，先不改——第一版只验证可行，不做调优。

### 3.3 输出与合成

```bash
# 工作流输出（任选一个 VHS_VideoCombine 口，文件名以实际为准）
# 统一到 1080×1920 / 5 秒 / 加原音轨（降 1.5dB）
ffmpeg -v error -y -i <workflow_out>.mp4 -i /tmp/dance-ref-5s.m4a \
  -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" \
  -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -b:a 192k \
  -t 5.0 -movflags +faststart content/output/20261208-dance-rabbit-5s/final.mp4
```

**文案**（后期字幕，不烘进 SCAIL 输出）：`我跳得够妖娆吧` — 宋体描边，位置**画面下方 1/4 处**（参考片把字放在顶部，我们放下方，避开 K1 裁切区）。
**AI 标识**：左下角「AI 生成」（`company/04-acceptance.md` §1，不可省）。

## 四、验收（5 秒样片只判这两件）

### 4.1 动作像不像（对 `09-qc §13` 动作段口径）

抽 6 帧（0 / 1.0 / 2.0 / 3.0 / 4.0 / 5.0 秒）与参考片同时间点并排比：

| 判据 | 线 |
|---|---|
| 关键动作命中 | 参考片的 **抬腿、摆臂、身体左右摆**至少命中 **2 个**，且出现在对应时间点（±0.4 秒） |
| 节拍跟随 | 动作起落与音轨鼓点误差 ≤0.3 秒（抽 3 个鼓点核） |
| motion 分 | `python3 scripts/motion_check.py <样片>` **≥4.0**（这是动作段，不是对白段） |

### 4.2 形象崩不崩

| 判据 | 线 |
|---|---|
| 同一只 | 6 帧里耳朵长度/形状、脸型、眼色**一致**；任一帧变成"另一只兔"记 ✗ |
| 无畸形 | 无多余肢体、无 3 条腿、无手臂穿过身体、脸不糊 |
| 单主体 | 画面里只有一只兔子，没有残留小猪、没有参考片的字幕残影 |
| 背景 | 与原片同款浅灰渐变，无闪烁、无黑边 |

### 4.3 规格

| 项 | 线 |
|---|---|
| 时长 | 5.0 ± 0.3 秒 |
| 分辨率/帧率 | 1080×1920 / 25fps |
| 音频 | 原音轨，mean 约 −9.3 dB、**peak ≤ −1 dB**（原片 0.0 dB，必须压下来） |
| 标识 | 左下角「AI 生成」、文案在下方 1/4 |

**判负就退回 2.3 的备选路线**，不要在 SCAIL 上连调 10 次——3 次不过就是路线问题，不是参数问题。

## 五、三步动作（样片与后续 15 秒共用这套骨架）

| 段 | 时间（5 秒样片） | 动作 | 对应参考片 |
|---|---|---|---|
| **登场** | 0–1.5s | 兔子从半蹲起身、抬头进画面中心、耳朵抖一下，摆一个"我很行"的起势 | 前 1.5 秒小猪起势 |
| **表演** | 1.5–4.0s | 跟拍中景，左右摆 + 抬腿 + 摆臂，动作踩鼓点 | 中段连跳 |
| **自夸定格** | 4.0–5.0s | 定格在挺胸抬头/单手叉腰，画面下方出文案「我跳得够妖娆吧」 | 末帧姿态 |

**文案公式**：`我 X 得够 Y 吧`（本条 X=跳、Y=妖娆）。P1/P2 轮换词：吃饭/健身/打扮/上班 × 香/猛/讲究/专业。

## 六、排期与责任

| 步 | 谁 | 产出 | 截止 |
|---|---|---|---|
| 兔子三张候选 | 生产会话（h3_image） | `assets/candidates/2026-12-08/dance-rabbit-{a,b,c}.png` | 12-08 04:00 |
| Owner 选卡 | Owner | 选定 `dance-rabbit.png` | 12-08 06:00 |
| 5 秒样片渲染 | 生产会话 | `content/output/20261208-dance-rabbit-5s/final.mp4` | **12-08 08:30** |
| 样片判定 | 开发部（我） | 验收表 + 结论（过/不过/换路线） | 12-08 09:30 |

**做不到就明说**：卡在"Owner 没选卡"或"SAM3 分割不稳"任一处，我会在需求单记一行卡点，不硬等。
