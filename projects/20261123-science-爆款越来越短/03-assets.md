# 03 · 素材清单（图片 + 视频）· 为什么爆款越来越短

- 阶段：④ 素材生成
- 负责人：图片制作师 + 视频制作师（三队 · 科普知识）
- 时间：2026-11-23 17:45
- 上游文件：`02-storyboard.md`（**v2**）、`04-edit.md`（**v2**）、`01-script.md`（v2）、`00-brief.md`（v2）、`05-review.md`（v2 §6 剩余必改 2）
- 版本：**v2**（生产规格；`assets/` 目前仍为空，尚未出图。v1 未被覆盖，改动逐条见下「版本变更记录」与 §11）
- 目标机器：ComfyUI `http://192.168.178.104:8188`（HTTP 无鉴权）
- 规格：16 镜 ｜ **32.75s**（含 0.50s 尾白）｜ 1080×1920 竖屏 ｜ 出图 **10 张**（8 张分镜图 + 正面母版 1 + 俯视母版 1）＋ 合成 1 张（`shot-06.png`）＋ 高清导出 1 张（`shot-12-hi.png`）｜ 另有 S6 文字层 4 项，**后期叠加、不出图**（§6.1）

---

## 版本变更记录（v1 → v2，只追加、不覆盖）

> 依据：`05-review.md` v2 §6「剩余必改 2」6 条 + 连带 5 条（§4-5 俯视母版、§5.4 的三处口径冲突）；对齐 `02-storyboard.md` v2 §3/§3.1 与 `04-edit.md` v2 §3.5/§3.6/§5.2。
> 说明：v1 的**旧时长数值与片尾过渡词不再复制进本文件**（避免下游 grep 到作废值），原句留档见 `02-storyboard.md` v2 §0.2-4、`04-edit.md` v2 §5.1。

| # | v1 原状 | v2 改成什么 | 依据 / 为什么 |
|---|---|---|---|
| 1 | 文件头「16 镜 ｜ 旧时长（30 秒）」；§1、§7 无时长口径 | 文件头 / §1.3 / §7.1 / §7.2 统一 **32.75s**（32.25s 语音 + 0.50s 尾白）；镜长**照抄** `02` v2 §3，不自行重排 | 02 v2 已按 32.75s 重排；03 若留旧时长，按 03 出的 mp4 必然与 04 v2 时间线错位（音画不同步＝一票否决） |
| 2 | §6 镜 01「短条末端弹出一枚小箭头 0.5s，起于 0.9s」 | §6 镜 01 改 **四拍 3.25s**：0–0.90 柱线生长 + 方格淡入／0.90–1.70 短条变橙涨满／1.70–2.50 箭头弹出／2.50–3.25 保持 + 轻跳 | 02 v2 §3 镜 1（镜长 1.8 → 3.25s）、§0.3；04 v2 §5.2 镜 01 |
| 3 | §6 镜 13「2.0s（整镜）」 | 改 **2.75s**（整镜持续、不中断），并写死「**只推柱体层，文字层不动**」 | 02 v2 §3/§3.1/§0.3；04 v2 §5.2 镜 13 + §3.6 推近分层 |
| 4 | §6 镜 16 出点为 v1 的片尾过渡（04 v2 已删 T16） | 改 **硬切**；**32.25–32.75 静帧**，一帧不动、无黑场、无收尾音符 | 02 v2 §0.2-4；04 v2 §5.1 T16 划删、§5.2 镜 16 |
| 5 | 全片无 S6 文字层交付口径 | 新增 §6.1：角标 `n=10/17/12 ｜ pulse 2026-11-23`、口径小字「赞粉比＝点赞数÷粉丝数，不等于播放量」、三档标签、柱顶数字——**后期叠加、不出图**；附镜 3 双标签、镜 8 章心「答完卷」 | 02 v2 §3.1；04 v2 §3.6（规格不重抄，逐字照抄） |
| 6 | §7.2 交付清单按旧时长 / 9 张列，无文字层 | §7.2 按 **32.75s** 与文字层重算（新增俯视母版 1 张 + 2 行「不出图」文字层交付项）；§11 追加 v2 行 | 本文件 §3/§6/§6.1 的变化必须落到交付清单，否则下游按旧清单收货 |
| 7（连带） | §2 镜 11 俯视母版 a/b **待确认**；§3 镜 11 参考图为正面母版 | 定为 **方案 b**：另出 `xiaobairen-topdown.png`；镜 11 底图改「空路口、无人物」，人物后期贴俯视母版（与镜 6「母版锁定 → 后期复制」同流程）；§3/§5.5/§7.2 同步 | 05-review v2 §4-5 归 03 v2 决定；正面站姿贴俯视图会破坏俯视空间一致性 |
| 8（连带） | §6 镜 10「0.8s，起于 0.3s」（0.30+0.80=1.10s 超出 v2 镜长 1.00s） | 起于 **0.15s**（0.95s 到位，留 0.05s 收尾） | 02 v2 镜 10 仅 1.00s；04 v2 §5.2 镜 10 已改 0.15s |
| 9（连带） | §3 镜 14 只写「light desaturated gray」 | 写明 **`#B8B3AA` 浅灰、禁模糊/禁虚化**（02 §0.2-3 的回改口径） | 05-review v1 §5.4：以 03 为准回改 02，两边措辞必须一致 |
| 10（连带） | §4 i2v 升级写「在静帧定稿图基础上做」，但镜 04 是「后期不出图」镜、没有静帧 | 补「静帧来源」：镜 04 若启用升级，先导出 `shot-04-static.png` 再提；不启用则不出、也不进交付清单；镜 13 用 `shot-12-hi.png` 的未推近版 | 关掉 05-review v1 §5.4 点名的「镜 04 无静帧却要 i2v」口径冲突 |
| 11（连带） | §7.1「每张 PNG 必须 1080×1920」与 `shot-12-hi.png` 1440×2560 冲突 | 写明例外「`shot-12-hi.png` 为 1440×2560，供镜 13 推近」 | 05-review v1 §5.4 点名；不写例外，出图验收会自相矛盾 |

---

## 0. 目标机器实测（2026-11-23 16:17，本次写入前探测）

| 项 | 实测值 | 对生产的影响 |
|---|---|---|
| ComfyUI 版本 | 0.33.0（前端 1.49.6） | 与本机工作流模板版本一致，可直接提 prompt |
| GPU | RTX 5090，显存 34.19 GB（31.85 GiB） | 单张 1080×1920 出图够用 |
| **当前空闲显存** | **free 4.79 GB（≈4.47 GiB）** | ⚠️ 有他人任务占用或模型未释放；**开跑前先看 `/queue` 与 `/system_stats`**，显存 <8GB 时排队等，不要硬提 |
| 队列 | `queue_running: []`、`queue_pending: []` | 探测时无排队，但不代表显存干净 |
| 已装可用模型（本片要用的） | `Qwen/z_image_turbo_bf16.safetensors`（图像主模型）、`Qwen/qwen_image_edit_2511_fp8mixed.safetensors`（改图备用）、`Qwen/qwen_image_vae.safetensors`、`Z-image-vae.safetensors`、`Qwen/qwen_3_4b.safetensors`（文本编码）、`Wan2.1/wan2.1_14B_SCAIL_2_fp8_scaled.safetensors` + `lightx2v_I2V_14B_480p_cfg_step_distill_rank64`（图生视频）、`LTX-2.3/ltx-2.3-22b-distilled`（备选视频模型） | 出图与备选图生视频都能在本机跑通，不需要外部 API |

> 探测命令（IT/下游可复现）：`curl -s http://192.168.178.104:8188/system_stats`、`curl -s http://192.168.178.104:8188/queue`、`curl -s http://192.168.178.104:8188/object_info/CheckpointLoaderSimple`。

---

## 1. 全局风格前缀（全片统一，16 镜共用，**逐字复制，不许改写**）

### 1.1 正向前缀 `P`（来自 `02-storyboard.md` §1，原样）

```text
flat 2D minimal infographic, cream background #F5F2EC, dark gray 2px outlines, single accent color orange-red #E4572E, no text, no letters, no numbers, no watermark, centered composition, vertical 9:16
```

### 1.2 全片统一负面词 `N`（每张图都要带，`02-storyboard.md` §5 的尾部词已包含在内）

```text
text, letters, numbers, typography, labels, captions, handwriting, watermark, logo, signature, hands, fingers, human face, skin tone, photo, photorealistic, 3D render, gradient, drop shadow, glow, glossy, noisy texture, grunge, clutter, blurry, low contrast, distorted shapes, extra objects, frame border, multiple panels cropped
```

### 1.3 模型与采样（同一套，全片不换模型）

| 项 | 规定 | 说明 |
|---|---|---|
| 出图主模型 | `Qwen/z_image_turbo_bf16.safetensors`（UNETLoader） | 扁平矢量 + 高对比色块表现最好，且不擅长画字（正好是本片要求） |
| 文本编码 | `Qwen/qwen_3_4b.safetensors`，CLIPLoader `type=qwen_image` | **待确认**：该模型对（UNET+CLIP+VAE 三件套）未登记在 `infra/ARCHITECTURE.md`，首次跑通后回填本节 |
| VAE | `Z-image-vae.safetensors` | 若出现灰雾/对比度不足，改试 `Qwen/qwen_image_vae.safetensors` |
| 采样 | `steps 8`、`cfg 1.0`、`sampler euler`、`scheduler simple`、`denoise 1.0` | turbo 模型低步数；第一张跑通后固定，不再逐镜试参 |
| 尺寸 | `1080×1920`（9:16） | 若某镜糊/糊边，改 `1088×1920` 或 `896×1600` 再抠图放大；1080 可被 8 整除，可直出 |
| **时长口径** | 16 镜合计 **32.75s**（32.25s 语音 + 0.50s 尾白） | 镜长**照抄** `02-storyboard.md` v2 §3（逐镜：3.25/1.75/2.00/2.00/2.00/1.50/1.50/1.50/2.25/1.00/2.50/1.25/2.75/2.50/1.25/3.75），本环节**不自行改镜长**；导出 mp4 与镜长偏差 ≤1 帧（30fps） |
| 批量 | `batch_size 3`（高风险镜 5） | 一镜一次提 3–5 张挑 1，**不要逐张重提** |
| 保留策略 | 落选图存 `assets/reject/`，不删 | 复盘用；删掉就没法解释"为什么这版不行" |

### 1.4 颜色与"留白"的验收口径（出图后必查，不靠感觉）

1. 用吸管核对底色：与 `#F5F2EC` 单通道偏差 ≤ 6 视为通过；超了整张重出，**不要用曲线硬拉**（会把强调色一起带偏）。
2. 强调色 `#E4572E` 全片只允许出现在：进度条/柱/门框/领巾/印章。任一图出现第二种暖色（黄、粉、紫）即打回。
3. 分镜标「留白」的区域：出图后放大 200% 检查，必须无残留笔迹、无渐变、无纹理、无水印；有则重出或换 §5 降级构图（**不在留白区修图，修图会留痕迹**）。
4. 每张图导出时**不压缩、不加滤镜、不调色**，原样存 PNG（调色一律在后期统一做）。

### 1.5 seed 策略（可追溯，不随机乱撞）

- 每镜固定基号 `seed = 20261123 + 镜号`（例：镜 3 → `20261126`），挑图时用 `基号 +1 / +2 / +3 / +4`。
- 一张图定稿后，把「镜号、最终 seed、文件、passed/落选原因」记进 `assets/seeds.csv`（字段：`shot,file,seed,status,note`）。
- 同一镜返工（v2）**沿用基号段，但另起 +100 段**（如镜 7 v2 → `20261230`），便于一眼区分版本。

---

## 2. 「小白人」母版（全片唯一角色，镜 6 / 镜 11 用）

> 分镜 §4.1 明确：**不指望一次生成 3 个人**。流程固定为「先出 1 个母版 → 锁死 → 后期复制排布」，不走多主体生成。

**母版正向提示词（整段复制，含 `P`）**

```text
P + single standing figure, front view, full body, rounded capsule-shaped white body, white perfect circle head with no facial features, dark gray suspenders shown as two vertical straps and one horizontal waist line, small orange-red triangular neckerchief at the center of the neck with the tip pointing down, white spherical hands without fingers, two small dark gray oval feet, head to body ratio about 1 to 1.8, flat 2D vector, 2px dark gray outline, no shadow, isolated on cream background, centered, full figure inside frame, lower third empty
```

**母版负面词**：`N + face, eyes, mouth, nose, hair, fingers, gesture, walking pose, side view, arms raised, clothing details, buttons, pockets, shoes with laces, text on body`

- 产出路径：`assets/character/xiaobairen-master.png`（分镜 §5 指定路径，不改名）
- 定稿标准：颜色恰好只有白 + `#2B2B2B` 描边 + `#E4572E` 领巾三色；无任何阴影；人物完整不出框。
- 锁定后记 seed；**镜 6 用这张正面母版后期复制，镜 11 用另出的俯视母版（见下）后期贴 1 个**——两镜都**不再重新生成角色**，也不改母版外观。
- ~~待确认（v1 遗留，分镜未覆盖）~~ **v2 已定：采用方案 b**。镜 11 是**俯视**分岔路，与正面站姿母版空间关系不一致。v1 的两个方案留档如下：
  - 方案 a（省事，**未采用**）：镜 11 用正面母版，贴在路口的"侧立"位置，视觉上当作俯视地图上的立牌比例尺；
  - 方案 b（更严谨，**采用**）：另出 1 张俯视母版 `assets/character/xiaobairen-topdown.png`（顶视仅见头与双肩，多一次生成、多 ~2 min）。
- **方案 b 的执行口径（v2 写死，`05-review.md` v2 §4-5 归 03 决定）**：
  1. **镜 11 底图不生成人物**：§3 提示词已删人物句，只出「空路口 + 左弯路 + 右直路 + 灰框/橙门」，避免 AI 在 1/6 画高处画小人（崩坏率最高的一类）。
  2. **俯视母版单独生成、锁定**：与正面母版同一套外观参数（纯白胶囊身、白色无五官圆头、深灰两条肩带 + 一条腰线、橙领巾在颈部正中；俯视只见头与双肩），存 `assets/character/xiaobairen-topdown.png`，seed 记进 `seeds.csv`。
  3. **后期粘贴 1 个**：脚底落在路口交叉点、身高 ≈ 画面高 1/6、**不加投影**（扁平风格无投影，也不给错的空间线索）；**不复制多个**。
  4. 与镜 6「先出母版 → 锁死 → 后期复制」同一流程（`02-storyboard.md` §5-4 已允许），本环节不新增角色规范。

**俯视母版正向提示词（方案 b 专用，整段复制，含 `P`）**

```text
P + top down view of a single standing figure seen from directly above, only a white perfect circle head and two small rounded white shoulder shapes visible, no facial features, a small orange-red triangular neckerchief tip visible at the front of the neck, no arms, no hands, no legs, no feet, flat 2D vector, 2px dark gray outline, no shadow, isolated on cream background, centered
```

**俯视母版负面词**：`N + face, eyes, mouth, nose, hair, hands, arms, legs, shoes, side view, three quarter view, gesture, text on body`

- 产出路径：`assets/character/xiaobairen-topdown.png`；定稿标准：只见头与双肩、无五官/无手/无脚，三色与正面母版一致（白 + `#2B2B2B` 描边 + `#E4572E` 领巾）；seed 与挑图记录进 `seeds.csv`（`shot=11`、`note=topdown master`）。

---

## 3. 逐镜素材表

> 表内 `P` = §1.1 正向前缀；`N` = §1.2 统一负面词；`+N:` 表示该镜在 `N` 之后追加的镜内负面词。
> 拼提示词时把 `P` 直接替换成 §1.1 那段英文即可粘贴使用，**不要改 `P` 的字序**。
> 类型：`图` = 出静帧；`后期` = 不出图，剪映/AE 直接画（分镜 §4.3 指定 6 镜）；`图(高清复用)` = 复用他镜高清原图裁切。

| 镜号 | 类型 | 正向提示词（英文） | 负面提示词 | 参考图 / seed | 预计耗时 |
|---|---|---|---|---|---|
| 01 | 后期 | —（不出图，见 §6 动效表；纯两条进度条） | — | seed 不适用 | 5 min（绘制） |
| 02 | 后期 | —（不出图，见 §6；三条格位榜单 + ≠ 图形） | — | seed 不适用 | 6 min（绘制） |
| 03 | 图 | `P` + two identical circular gauge dials side by side, thin ring outline with short radial tick marks and no numerals, left needle pointing to the seventy percent position, right needle pointing to the full mark, a small solid dot at each dial center, two thin horizontal ribbon strips feeding into the dials from below, perfectly symmetric, both dials in the upper two thirds of the frame, large empty cream area at the bottom | `N` +N: numerals on dial, clock with digits, broken ring, uneven dials, metallic reflection, photorealistic gauge | 无参考图；seed 20261126（+1~+4 备选） | 2 min（3 张挑 1） |
| 04 | 后期 | —（不出图，见 §6；两束光柱注入漏斗池） | — | seed 不适用 | 7 min（绘制） |
| 05 | 图 | `P` + one single horizontal strip of six identical rounded squares in a row across the middle of the frame, one large open pair of scissors floating vertically on the center line between the third and the fourth square, two complete symmetric blades, both blades fully visible and sharp, no hands, generous empty cream space above and below the strip | `N` +N: hands holding scissors, broken scissors, one blade missing, blood, cut skin, uneven squares, extra squares, speech bubbles | 无参考图；seed 20261128（+1~+4 备选） | 2 min（3 张挑 1） |
| 06 | 图 | 母版专用（§2 整段），本镜**不生成三人群像**；三人群像仅作备选见 §5.1。镜 6 的成品 `shot-06.png` 由母版复制 3 份后期合成，不单独生成 | 母版负面词（§2） | `assets/character/xiaobairen-master.png`；seed 20261129（母版锁定） | 4 min（母版 2 min + 后期复制排布 2 min） |
| 07 | 图 | `P` + top down view of a single blank sheet of paper on a plain desk surface, the sheet completely empty with no lines, no ruled marks, no writing and no smudges, straight edges with softly rounded corners, a red circular stamp outline descending vertically toward the exact center of the sheet, the stamp drawn as a clean empty circle with nothing inside, flat vector, no hands, even empty cream margin around the sheet | `N` +N: text, handwriting, scribbles, ruled lines, grid lines, pencil marks, printed exam questions, Chinese characters, stamp with characters inside, ink splatter, crumpled paper, folds, paper texture, shadow under paper, hands, pen | 无参考图；seed 20261130（**出 5 张挑 1**） | 4 min（5 张挑 1 + 复检留白） |
| 08 | 图 | `P` + close up of a red circular ring stamp mark pressed on an empty cream sheet, the inside of the ring completely empty, beside the ring two flat pencils lying horizontally one long and one short, both perfectly straight with clean sharp tips, no hands, flat vector, simple geometric shapes, empty cream space at the bottom of the frame | `N` +N: characters inside the ring, text on pencils, brand marks, bent pencils, broken tip debris, hands, fingers, photorealistic wood grain | 参考图：镜 07 定稿图（同场景延续）；seed 20261131（**出 5 张挑 1**） | 4 min（5 张挑 1） |
| 09 | 图 | `P` + split screen comparison divided by one thin vertical divider line, two tall rounded rectangles side by side, left panel a horizontal progress bar outline filled almost to the end in accent orange, right panel the same bar outline filled only halfway in light gray, both panels with a wide clean empty area at the bottom, perfectly symmetric, flat vector, no labels | `N` +N: asymmetric panels, different bar widths or heights, checkmarks, ticks with numbers, extra dividers, tilted divider | 无参考图；seed 20261132（+1~+4 备选） | 2 min（3 张挑 1） |
| 10 | 后期 | —（不出图，见 §6；剪短的时间轴 + 对勾出口） | — | seed 不适用 | 6 min（绘制） |
| 11 | 图 | `P` + top down view of an empty forking path, the left branch a winding road with several sharp turns ending at a plain gray square outline box, the right branch a short straight road ending at an open rectangular door frame glowing soft orange, the fork completely empty with no figures and no props, path drawn with 2px dark gray lines, flat 2D vector, empty cream space in the upper area | `N` +N: any figure, standing figure, walking figure, pointing hand, arrows with letters, complex city map, crossing roads, cars, trees with detail, compass rose | 无参考图（**人物不出图**，后期贴 `xiaobairen-topdown.png`，见 §2 v2 方案 b）；seed 20261134（+1~+4 备选） | 4 min（底图 3 张挑 1 共 2 min + 俯视母版 2 min） |
| 12 | 图 | `P` + three identical vertical rectangular bars of equal width standing side by side on one single horizontal ground line, all three bars exactly the same height, the first bar accent orange, the second and third bars light gray, bar tops completely empty with no caps and no numbers, no tick marks, no grid, minimal flat vector, wide empty cream space above the bars, low horizon line at the bottom quarter | `N` +N: numbers, axis labels, gradient inside bars, bars of different heights, perspective, 3D extrusion, shadow on ground, textures inside bars | 无参考图；seed 20261135（+1~+4 备选）；**导出 1440×2560 供镜 13 推近** | 3 min（3 张挑 1 + 高清导出） |
| 13 | 图(高清复用) | 默认**不新出图**：直接取镜 12 的 1440×2560 原图，按 §6 做 1.35× 推近裁切（**2.75s 整镜持续，只推柱体层、文字层不动**）。备选提示词见 §5.3 | 同镜 12 | `assets/shot-12-hi.png`；不占新 seed | 2 min（裁切 + 位置对齐） |
| 14 | 图 | `P` + one very short flat orange bar sitting almost on the ground line in the right third of the frame, one tall bar in the background drawn in flat light desaturated gray color #B8B3AA with no blur and no depth of field, leaving empty cream space above it, one vertical dashed gray line standing beside the short bar as a taller reference, clean empty area below the ground line, flat vector, no numbers and no axis labels | `N` +N: blur, bokeh, depth of field, gradient on the gray bar, shadow, numbers, axis, tick labels, dotted bar, two short bars | 无参考图；seed 20261137（+1~+4 备选） | 2 min（3 张挑 1） |
| 15 | 后期 | —（不出图，见 §6；大面积留白 + 进度条涨满 + 问号轮廓） | — | seed 不适用 | 6 min（绘制） |
| 16 | 后期 | —（不出图，见 §6；满格进度条 + 两行结论留白 + **32.25–32.75 静帧 0.50s，硬切收尾**） | — | seed 不适用 | 4 min（绘制） |

**本环节合计**：出图 **10 张**（分镜 8 张：3/5/7/8/9/11/12/14 + 正面母版 1 + 俯视母版 1；`shot-12-hi.png` 由镜 12 同图导出，不额外生成）＋ 后期合成 1 张（`shot-06.png`）＋ 后期绘制 6 镜 ≈ **64 min**（生成机时 ≈ 8 min，其余为挑图、复检、后期绘制）。

---

## 4. 图生视频（**备选，不默认**，理由先写明）

**结论：本片 16 镜默认全部走「静帧 + 关键帧动效」，0 镜走 AI 图生视频。**

理由（不是偷懒，是风险与成本）：

1. 分镜 §5 给视频制作师的规定是「每镜只做一个单轴简单动效（生长/下压/一次切割/推近）」。这类动效在剪映/AE 里就是 2 个关键帧，**确定性 100%**；交给 i2v，同一位置每帧都可能重新"猜"，进度条长度会抖 → 而镜 12–14 的长度/比例是**事实信息**，抖一下就是事实错误（一票否决）。
2. 本片是扁平矢量信息图。扩散视频模型没有这种"干净线条"的先验，最容易出的事故是：线条变粗变毛、圆角变尖、色块长出渐变、留白处冒出纹理——每一条都踩 `04-acceptance.md` §1「AI 瑕疵可见」。
3. 机时账：i2v 单镜（480p、3–5s、4 步加速 LoRA）约 60–120s，16 镜 ≈ 20–30 min GPU；关键帧动效 0 GPU 机时。

**若后期确实想要"有生命感"的画面，只允许下列 2 条升级（都不含数字，事实风险为 0）**：

| 镜号 | 升级提示词（在静帧定稿图基础上做 i2v） | 模型 / 参数 | 耗时 |
|---|---|---|---|
| 04 | `P` + two vertical light beams slowly pouring down into a funnel-shaped pool, one small glowing orange outlet at the bottom of the pool, beams stream smoothly and continuously, camera completely static, no zoom, no parallax, flat vector shapes keep their exact geometry | Wan2.1 SCAIL 14B fp8 + lightx2v I2V rank64 LoRA，`steps 6`、`cfg 1.0`、480×854、3s、`fps 16` | 3 min/条（含下载回本机） |
| 13 | `P` + extremely slow continuous push in toward the top of one orange vertical bar, the bar edge stays perfectly straight and never changes shape, no new elements appear, no lighting change | 同上，或 LTX-2.3 22b distilled；`steps 6`、480×854、3s | 3 min/条 |

> **静帧来源（v2 补口径，关闭 v1 §5.4 的「镜 04 无静帧却要 i2v」冲突）**：镜 13 用 `assets/shot-12-hi.png` 的未推近版；镜 04 属 §3「后期不出图」镜，**若启用升级**，先按 §6 把镜 4 的后期绘制帧导出为 `assets/shot-04-static.png`（1080×1920，后缀 `-static` 表示"仅供 i2v 的静帧"）再提；**不启用则不出这个文件**，也不进 §7.2 交付清单。

升级后的可用性判据（不合格即回退关键帧版）：① 版式与原静帧像素级对齐（叠图差 <3px）；② 线条粗细恒定；③ 底色未偏；④ 无新增元素。**四条任一不过，弃用，不用"看起来还行"顶。**

---

## 5. 高风险镜头备选方案（换构图 / 换景别）

> 分镜 §4.1 已给降级序，这里落到可执行的提示词与验收点。原则：**失败即降级，不硬等**（单镜超 8 min 未过即降级）。

### 5.1 镜 6（3 个小白人同框：一致性易崩，风险**高**）

- 默认方案（本文件 §3 采用）：**只出 1 个母版，后期复制 3 份并排、等距**。完美一致、0 崩坏风险。
- 备选 A（一次生成 3 人，仅在后期复制被判定"太死板"时试）：
  `P + three identical simple figures standing side by side at equal spacing, front view, full body, white rounded capsule bodies, white circular heads with no facial features, dark gray suspenders, small orange-red triangular neckerchiefs, no gestures, no movement, identical proportions, flat 2D vector, no shadow, lower third empty` ｜ seed `20261129`+100 段 ｜ 出 8 张挑 1，2.5 min
  验收：三人身高/间距差 ≤ 5%、领巾都在颈部正中、无第六个肢体。
- 备选 B（换构图，人物全删）：`P + five identical horizontal progress bar outlines stacked vertically with equal spacing, all bars filled to the end in accent orange, empty space at both ends of every bar, flat vector, no figures` → 与字幕「答完的人就多」仍成立（用条数代人数）。**此方案需在 04-edit.md 注明"因人物一致性降级"，供审查追溯。**

### 5.2 镜 7（试卷：AI 必画字，风险**高**）

- 默认：§3 提示词，出 5 张挑 1，逐张 200% 放大查四角与卷面。
- 备选 A（纸面纯矩形，去掉"纸的质感"）：`P + one plain cream rectangle representing a blank sheet lying on a slightly darker cream surface, perfectly empty inside with no lines and no marks, a red circular stamp outline descending toward its center, flat vector, geometric, no paper texture` ｜ 2 min
- 备选 B（换景别，改俯视大特写只拍"章压在纸上的那一角"）：`P + extreme close up of one corner of a blank cream rectangle with a red circular stamp outline touching it, only a straight paper edge visible, everything else empty cream, flat vector` ｜ 2 min
- **红线**：任何一张图里出现可辨认的汉字/字母/数字/横线，直接删除重出，**不许用橡皮擦擦（留痕=AI 崩坏据）**。
- 若 A+B 都失败 → 交回上游按分镜 §6.4 决定是否接受"纯几何纸张"，本环节不自作主张改比喻。

### 5.3 镜 8（圆环章 + 铅笔，风险**高**）

- 默认：§3 提示词，出 5 张挑 1。
- 备选 A（纯几何合成，最稳）：AI 只出"空白米白底 + 一支长铅笔 + 一支短铅笔"，红圆环**由后期画**（正圆，`#E4572E`，2px 描边，内径 = 外径 0.78）。提示词：`P + two flat pencils lying horizontally one long and one short, both straight with clean sharp tips, no hands, large empty cream space above, flat vector` ｜ 2 min
- 备选 B（删铅笔，只留章）：`P + one red circular ring mark centered on an empty cream sheet, clean perfect circle with an empty center, large empty cream space below, flat vector` ｜ 1.5 min
- 成图放大 3 倍检查圆度：椭圆度 > 4% 即弃（用后期正圆替换，替换后必须与背景色一致，无描边接缝）。

### 5.4 镜 12（三柱高度比是事实信息，风险**高**）

- 默认（分镜指定）：**不让 AI 定高**。AI 只出三根等宽等高空柱 + 地平线（§3），柱高由后期按像素拉伸。
- 后期换算口径（写死，防手抖）：高柱 = 100%；第二柱 = 6.2%（0.7/11.3）；第三柱 = 0.9%（0.1/11.3）。**三柱底边同一像素行，宽度一致，只改高度**。
- 备选 A（换景别，改横向条形图，避免"柱太短看不见"）：`P + three identical horizontal bar outlines stacked vertically with equal spacing and equal length, the top bar filled in accent orange, the lower two filled in light gray, all bars the same length with empty right ends, flat vector, no numbers, no labels` → 长度仍由后期改，但横版对 0.9% 的可读性更好。
- 备选 B（AI 完全退出）：三根柱子全部后期画矩形。**推荐给审查口径**：此镜为事实镜，宁可不用 AI。

### 5.5 中风险镜（分镜 §4.2，可接受但必须挑图）

| 镜号 | 必查项（不过即重出，最多 5 张） |
|---|---|
| 03 | 左针在 70% 位置（不是 60%/80%）、两表同尺寸、刻度线等距且无数字 |
| 05 | 剪刀两片都完整、刀刃方向朝下、中线正好落在第 3 与第 4 格之间 |
| 09 | 两屏等宽等高、分隔线垂直（偏差 ≤ 1°）、左条接近满、右条正好一半 |
| 11 | 底图 **0 人**（人物后期贴俯视母版，见 §2 v2 方案 b）、门框是"门"不是"窗"、弯路折数 ≥ 3；俯视母版仅见头与双肩、无五官、领巾在颈部正中、与正面母版同比例 |
| 13 | 推近后柱边不出框、柱顶留白 ≥ 画面高 8%、**文字层（档位标签/角标/口径小字）不随推近位移**（§6.1） |
| 14 | 短柱贴地但**不触地线以上悬浮**、虚线在短柱右侧、背景高柱为 `#B8B3AA` 浅灰且**未使用模糊/虚化**（禁 bokeh） |

---

## 6. 动效与转场表（视频制作师交付口径）

> 原则（分镜 §5）：单轴、一次、不做人物走位、不做物理模拟。所有时长以秒计，缓动统一 `ease-in-out`，仅镜 5 下切用 `ease-in`。
> **交付形态待确认**：本机未登记 AE/剪映工程规范，暂按"关键帧参数 + 导出 mp4 片段（1080×1920，30fps，PNG 序列或 H.264 高质量）"交付，见 §9-2。

| 镜号 | 动效（唯一一个） | 起 → 止 | 时长 | 缓动 | 转场（出） | 落文件 |
|---|---|---|---|---|---|---|
| 01 | **四拍（本镜唯一一组，不加第二动效）**：①两条柱线描生长 + 左上 3×4 空白方格淡入 ②短条由灰转橙 `#E4572E`、一次涨满（长条不动） ③短条末端向上弹出一枚小箭头 ④保持，箭头轻跳一次 | ①0.00–0.90 ②0.90–1.70 ③1.70–2.50 ④2.50–3.25（镜内绝对秒） | **3.25s（整镜）** | ①ease-out ②ease-out ③ease-out-back ④ease-out | 硬切 | `shot-01.mp4` |
| 02 | 斜线从左划过（擦除 ≠ 图形） | 遮罩 x: -100% → +100% | 0.6s，起于 1.0s | ease-in-out | 图形擦除 | `shot-02.mp4` |
| 03 | 两表指针各转一次 | 左针 0° → 252°（70%）；右针 0° → 360° | 0.9s，起于 0.4s，两针同步 | ease-out | 硬切 | `shot-03.mp4` |
| 04 | 光柱向下注入 + 出口呼吸 | 光柱遮罩高度 0 → 100%；出口光晕 0.6 → 1.0 → 0.6 | 1.2s + 0.6s | ease-in-out | 硬切 | `shot-04.mp4` |
| 05 | 剪刀一次下切，右半滑出 | 剪刀 y: -40 → 中线；右半段 x: 0 → +110% | 0.5s 切 + 0.6s 滑出 | 切 ease-in；滑出 ease-in-out | 硬切 | `shot-05.mp4` |
| 06 | 三条进度条同时涨满 | 宽度 50% → 100%（三人同帧、同参数） | 1.0s，起于 0.3s | ease-out | 叠加（暖白闪 1 帧） | `shot-06.mp4` |
| 07 | 印章一次下压 | 章 y: -35% → 卷面中心 | 0.45s，起于 0.6s | ease-in | 硬切 | `shot-07.mp4` |
| 08 | 印章抬起（留章） | 章 y: 卷面 → -35%，透明度 100% → 0 | 0.4s，起于 0.2s | ease-out | 硬切 | `shot-08.mp4` |
| 09 | 竖线从上落到底 | 分隔线高度 0 → 100% | 0.7s，起于 0.3s | ease-in-out | 图形擦除 | `shot-09.mp4` |
| 10 | 箭头沿线生长 | 箭头路径长度 0 → 100% | 0.80s，起于 **0.15s**（0.95s 到位，留 0.05s 收尾；v1 的 0.30s 起会出画） | ease-in-out | 硬切 | `shot-10.mp4` |
| 11 | 门框橙光呼吸（不做人物移动） | 光晕 0.7 → 1.0 → 0.7 | 1.4s，整镜循环 | sine | 硬切 | `shot-11.mp4` |
| 12 | 三柱从地平线生长（**等宽、同底线**） | 高度 0 → 目标（100% / 6.2% / 0.9%） | 0.8s，起于 0.4s | ease-out | 硬切 | `shot-12.mp4` |
| 13 | 缓慢推近 1.35×（**只推柱体层，文字层不动**） | 缩放 1.00 → 1.35，中心点锁在柱顶；整镜持续、不中断；**档位标签 / 角标 / 口径小字三层固定不位移**，柱顶数字随柱体同层放大（上限 120px） | **2.75s（整镜）** | linear | 镜头推近（承接镜 12） | `shot-13.mp4` |
| 14 | 虚线自上而下延伸 | 虚线高度 0 → 100% | 0.6s，起于 0.5s | ease-out | 硬切 | `shot-14.mp4` |
| 15 | 进度条 0 → 满格并保持橙光；问号轮廓浮现 | 条宽 0 → 100%；问号透明度 0 → 0.5 | 1.2s + 0.5s | ease-out | 硬切 | `shot-15.mp4` |
| 16 | 无新动效；**32.25–32.75 完全静止**（一帧不动，连橙光呼吸也停） | 29.00–32.25 保持橙光、不新增元素；32.25–32.75 静止 | **0.50s 静帧（32.25–32.75）** | — | **硬切**（无黑场、无收尾音符、无渐变收尾） | `shot-16.mp4` |

**16 镜合计 32.75s**（逐镜时长＝`02-storyboard.md` v2 §3：3.25/1.75/2.00/2.00/2.00/1.50/1.50/1.50/2.25/1.00/2.50/1.25/2.75/2.50/1.25/3.75，含镜 16 的 0.50s 尾白静帧）；本表**不自改镜长**，动效起止均在镜内。

**全片禁止**（分镜 §5 已禁，这里再钉一次）：甩镜、缩放转场、闪光转场、粒子、镜头呼吸、任何 3D 旋转。

> **镜 01 的四拍是唯一例外**：`02-storyboard.md` v2 §0.3 为避免 3.25s 单镜发闷，明确允许镜 1 拆多拍；四拍仍为单轴位移/透明度，**无人物走位、无物理模拟、不加第五拍**。其余 15 镜一律「一个动效」。
> **口径说明**：`02` §3 与 `04` §5.2 的文字写「3 拍」，但两处列出的拍点都是 4 个（① 生长 ② 涨满 ③ 箭头 ④ 轻跳）；本文件按 `05-review.md` v2 §6 的「四拍」记，**拍点内容与 02/04 逐字一致，只是计数口径不同**，不重编号、不增删拍点。

### 6.1 S6 文字层（镜 12–14，**后期叠加、不出图**）

> S6 的四层文字**全部由剪辑后期叠加**，本环节只负责「底图留白干净 + 不叠字」；规格不在此重抄，**逐字照抄** `02-storyboard.md` v2 §3.1 与 `04-edit.md` v2 §3.6。本表只锁「有哪几项、什么时候出现、谁出」。

| # | 元素 | 出现时段 | 内容（逐字） | 交付方式 | 规格出处 |
|---|---|---|---|---|---|
| 1 | 角标 | 21.25–27.75（镜 12–14 常驻、跨镜连续显示，不随镜切消失） | `n=10/17/12 ｜ pulse 2026-11-23` | 后期叠加；底图右上安全区留白（距上 6%、距右 8%） | 02 §3.1；04 §3.6（32px、`#B8B3AA`；真机不可读升 36px，**不得删**） |
| 2 | 口径小字 | 22.50–27.75（镜 13–14 常驻） | `赞粉比＝点赞数÷粉丝数，不等于播放量` | 后期叠加；字幕安全区上沿之上 40px 居中 | 02 §3.1；04 §3.6（30px、`#6B6761`；**必改 1 的验收项**） |
| 3 | 柱底三档标签 | 21.65 起淡入（镜 12 生长完成后 0.4s）→ 27.75 | `≤15 秒` ／ `15–30 秒` ／ `30–60 秒`（**不写「60 秒档」**） | 后期叠加；三柱正下方等距 | 02 §3.1；04 §3.6（40px；当前档橙、其余 `#2B2B2B`；**分层**，不随镜 13 推近） |
| 4 | 柱顶数字 | 21.65 起淡入 → 27.75 | `11.3` ／ `0.7` ／ `0.1` | 后期叠加；各柱顶上方 24px | 02 §3.1；04 §3.6（72px 基准，≥48px；11.3 橙；**与柱体同层**，随推近放大，上限 120px） |

- **推近分层（v2 写死）**：镜 13 **只推柱体层**（含柱顶数字），**档位标签 / 角标 / 口径小字三层不动**——否则文字会被推出画外或拉伸变形（§6 镜 13、02 §3.1、04 §3.6）。
- **柱高口径不变**：100 / 6.2 / 0.9，由剪辑按像素拉伸，AI 只出等宽等高空柱（§5.4）。
- **禁令**：整段 S6 不得出现「播放量 / 万播放 / 推荐量 / 翻倍」作为柱指标字样（02 §3.1）；本环节**不得把任何文字叠进底图**（`shot-12/13/14.png` 出图时柱顶、柱底、右上必须干净）。
- **附：本片其他「后期文字」**（同属 V2 轨，同样不出图，规格见 04 §3.6）：
  - 镜 3（5.40–7.00）：双标签「观看时长 ／ 完播」——两枚仪表原本无标签，删掉不影响事实（02 §0.2-5、05-review §5.5 建议项）。
  - 镜 8（14.60–15.50）：章心「答完卷」——章心必须在底图留白（§3 镜 08 提示词已写 empty，回填前再查一遍）。

---

## 7. 文件命名规范与交付清单

### 7.1 命名规范（硬规则）

```text
projects/20261123-science-爆款越来越短/
├── assets/
│   ├── shot-01.png ... shot-16.png      # 静帧，两位数字镜号，小写，连字符
│   ├── shot-01.mp4 ... shot-16.mp4      # 动效片段，与静帧同名同号
│   ├── shot-12-hi.png                   # 高清复用版（1440×2560），后缀 -hi
│   ├── character/
│   │   ├── xiaobairen-master.png        # 角色母版（分镜指定路径，不改名）
│   │   └── xiaobairen-topdown.png       # 俯视母版（v2 已定方案 b，必出；镜 11 后期贴）
│   ├── alt/                             # 备选/降级方案产出，如 shot-07-alt-paper-rect.png
│   ├── reject/                          # 落选图，不删；mirror 原 seed
│   ├── seeds.csv                        # shot,file,seed,status,note
│   └── v2/                              # 返工版本整个目录另放，不覆盖 v1
└── assets/ 之外不动（音频在 audio/，成片在 output/）
```

- 禁止：中文文件名、空格、大写字母、版本号塞进文件名（`shot-07-v2-final-final.png` ✗ → `v2/shot-07.png` ✓）。
- 禁止覆盖已定稿文件；返工一律新目录 `v2/`，并在本文件末尾追加变更记录。
- 每张 PNG 必须为 **1080×1920、sRGB、无 EXIF 残留**（例外：`shot-12-hi.png` 为 1440×2560，供镜 13 推近）；mp4 统一 **1080×1920 / 30fps / H.264 CRF 16 / 无音轨**（音轨在剪辑环节统一加）。
- **mp4 时长口径（v2 新增）**：16 段合计 **32.75s**（含镜 16 的 0.50s 尾白静帧），逐镜时长照 `02-storyboard.md` v2 §3，镜号不变；拼条后总时长偏差 >1 帧即回查 §6，**不许在剪辑侧拉长/压短补足**。

### 7.2 交付清单（本环节交出去的东西，按 **32.75s** 与 S6 文字层重算）

| 文件 | 数量 | 状态 |
|---|---|---|
| `assets/shot-03/05/07/08/09/11/12/14.png` | 8 | 待生成（镜 11 底图**不含人物**，见 §2 v2 方案 b；镜 12 柱顶/柱底留白必须干净） |
| `assets/shot-06.png` | 1 | 待合成（母版复制 3 份排布，非生成） |
| `assets/shot-12-hi.png` | 1 | 待生成（1440×2560，镜 13 推近专用更清晰原图） |
| `assets/character/xiaobairen-master.png` | 1 | 待生成（正面母版；镜 6 复用） |
| `assets/character/xiaobairen-topdown.png` | 1 | 待生成（**v2 新增**：俯视母版；镜 11 后期贴，见 §2 v2 方案 b） |
| `assets/shot-01..16.mp4` | 16 | 待制作（合计 **32.75s**；6 镜纯后期绘制＝1、2、4、10、15、16；镜 01 四拍、镜 13 推近 2.75s、镜 16 硬切静帧） |
| `assets/seeds.csv` | 1 | 待建立（含俯视母版 1 行） |
| S6 文字层：角标／口径小字／三档标签／柱顶数字 | 4 层 | **不出图**，交剪辑按 `02` §3.1 / `04` §3.6 叠加（§6.1）；本环节只负责底图留白干净 |
| 附：镜 3 双标签「观看时长／完播」、镜 8 章心「答完卷」 | 3 处 | **不出图**，同上（`02` §0.2-5、`04` §3.6） |
| 本文件 `03-assets.md` | 1 | ✅ **v2 规格已交** |

- 图/合成图文件合计 **12 个**：8 张分镜图 + `shot-06.png`（合成 1）+ `shot-12-hi.png`（同图高清导出 1）+ 正面母版 1 + 俯视母版 1。其中 AI 生成 **10 张**、后期合成 1 张、同图导出 1 张。
- mp4 **16 段合计 32.75s**（含镜 16 的 0.50s 尾白静帧）；与 `04-edit.md` v2 §1.1 逐镜起止对齐，偏差 >1 帧按返工处理。
- 文字层**不计入**上述文件数：它们是剪辑侧 V2 轨产物，本环节交的是「底图留白规格 + 坐标出处」（§6.1）。

---

## 8. 成本与机时（估算，记账口径待 CFO 确认）

| 项 | 估算 | 口径 |
|---|---|---|
| 图像生成机时 | ≈ 8 min GPU（**10 张**定稿 × 平均 3 张挑 1 ≈ 30 张 × 8s，含高频重试；v2 比 v1 多 1 张俯视母版） | 本机不计 API 费，按 `00-charter.md` §5 只计电费与机时 |
| 图生视频（若启用升级） | 0（默认不启用）；升级 2 条 ≈ 6 min GPU | 同上 |
| 电费 | ≈ 0.15 元（估 600W × 0.25h × 0.6 元/kWh） | **估算，非实测**；实际功率未测，周结时以 IT 电表/折算口径为准 |
| 本环节人工机时 | ≈ **64 min**（v2：+ 俯视母版 1 张、+ 镜 01 四拍与镜 13/16 重排） | 含挑图、复检留白、动效制作 |

> 与 brief 的 4 元总成本估算不冲突（本环节占比很小）。若启用 i2v 升级 + 高清重出，机时升至 ≈ 20 min，仍不触发 P3「超预算 150%」。

---

## 9. 待确认（不编，逐条给谁定）

1. **Z-Image 三件套配对**：`infra/ARCHITECTURE.md` §5 明写"ComfyUI 可用模型清单未确认"。本文件按 `z_image_turbo_bf16 + qwen_3_4b(type=qwen_image) + Z-image-vae` 组合，**首次试跑必须验证**；若报错，回退 `qwen_image_edit_2511 + qwen_3_4b + qwen_image_vae`（改图模型也能出图，只是更慢）。**待确认（图片制作师首跑回填）**。
2. **动效交付形态**：本机未登记 AE 或剪映工程规范，§6 暂按"关键帧参数 + mp4 片段"交。若剪辑师要的是"关键帧参数自己搭"，则视频制作师只交静帧，16 个 mp4 改由剪辑环节产出，本环节耗时从 64 min 降到 ~32 min。**待确认（剪辑师 / 开发经理）**。
3. **显存与人同时段**：探测时空闲显存仅 4.79 GB（≈4.47 GiB，占总显存 14%），说明 104 机上有别的任务在占用。是否需要 IT 给 ④ 素材环节划一个排他时段？多人同时提任务会互相换出模型、反而更慢。**待确认（IT）**。
4. **镜 11 俯视人物**：**v2 已定方案 b**（另出 `xiaobairen-topdown.png`，镜 11 底图不含人物、后期贴）——执行口径见 §2 与版本变更记录 #7，不再待确认；仍待分镜师在 02 §2/§5 复核「俯视母版」是否够用（若不够，回退方案 a 需在此处留档）。
5. **继承分镜 §6 的 5 条待确认**，其中直接影响素材的有 2 条：
   - 镜 3 的两块仪表标签：~~若 F1 来源核不到，S2 台词要改宽表述（"互动和观看时长"），仪表可能需要改成"两个信号源"而非"两个数"~~ → **v2 已关闭**：S2 已改「平台更看重的信号」，两枚仪表照出图，标签由后期叠「观看时长／完播」（§6.1 附项），**不重出图**。
   - 镜 7/8 "空白卷"可接受度：见 §5.2，若最终退为"纯几何纸张"，比喻可读性下降，需编剧确认。**待确认（编剧）**。
6. **16:9 版本**：SOP 要求 YouTube 另出 16:9，本文件只按 9:16 出图；16:9 需重排版式（柱状图与留白位置都要挪），**不是裁切**。**待确认（是否要 16:9）**。

---

## 10. 自检

| 项 | 结果 |
|---|---|
| 全局前缀原样取自分镜 §1 | ✅ 一字未改，`P` 与分镜 §1「统一提示词前缀」逐字一致 |
| 每镜一行、6 列齐全 | ✅ 16 行，含镜号/类型/正向/负面/参考图+seed/耗时 |
| 类型标注与分镜 §4.3 一致 | ✅ 6 镜后期（1、2、4、10、15、16），9 镜出图（3、5、6、7、8、9、11、12、14），镜 13 复用高清 |
| 无一处要 AI 画字 | ✅ 全部提示词含 `no text, no letters, no numbers`，负向词已钉 |
| 高风险镜有备选（换构图/换景别） | ✅ 镜 6、7、8、12 各给 2 条备选 + 验收判据 |
| 角色一致性方案 | ✅ 母版锁定 → 后期复制；多主体生成降为备选 |
| 事实类镜头是否交给 AI 定数值 | ✅ 镜 12 柱高由后期按像素拉伸，AI 只出等高空柱 |
| **时长口径（v2）** | ✅ 文件头 / §1.3 / §7.1 / §7.2 统一 **32.75s**；16 镜逐镜时长与 `02` v2 §3 一致，未自行重排 |
| **镜 01 四拍（v2）** | ✅ §6 镜 01＝四拍 3.25s（0–0.90／0.90–1.70／1.70–2.50／2.50–3.25），与 `02` §3 镜 1、`04` §5.2 镜 01 一致 |
| **镜 13 推近（v2）** | ✅ 2.75s（整镜持续）+「只推柱体层，文字层不动」，与 `02` §3.1、`04` §3.6 一致 |
| **镜 16 出点（v2）** | ✅ 硬切；32.25–32.75 静帧、一帧不动；本行 0 处 v1 片尾旧写法 |
| **S6 文字层（v2）** | ✅ §6.1 四项齐：角标 `n=10/17/12 ｜ pulse 2026-11-23`、口径小字「赞粉比＝点赞数÷粉丝数，不等于播放量」、三档标签、柱顶数字；**全部后期叠加、不出图** |
| **与 02 v2 / 04 v2 对齐** | ✅ 镜长、动效起止、文字层时段/字号/坐标全部引自 `02` §3/§3.1 与 `04` §3.5/§3.6，无自算新数 |
| **旧值残留（v2）** | ✅ 全文件无 v1 旧时长写法（旧值不复制，便于 grep 验收）；镜 16 行无 v1 片尾旧写法 |
| 文件命名规范 | ✅ `assets/shot-01.png` 系列 + `character/`、`alt/`、`reject/`、`v2/` 处置规则 |
| 目标机器可用性 | ✅ 已实测连通、版本、显存、模型清单（显存告急已标注） |
| 不编不确定的事 | ✅ 模型配对、动效交付形态、显存时段、16:9 全部列为待确认；镜 11 俯视母版已定方案 b 并写执行口径 |

---

## 11. 变更记录（只追加，不覆盖）

| 版本 | 时间 | 改了什么 | 为什么 |
|---|---|---|---|
| v1 | 2026-11-23 16:22 | 初版：全局前缀、16 镜素材表、4 个高风险镜的备选方案、动效表、命名规范、待确认 6 条 | 承接 `02-storyboard.md` v1，进入 ④ 素材生成 |
| **v2** | 2026-11-23 17:45 | 文件头/§1.3/§7.1/§7.2 统一 **32.75s**（含 0.50s 尾白）；§6 镜 01 改**四拍 3.25s**、镜 10 起 0.15s、镜 13 推近 **2.75s** 且「只推柱体层，文字层不动」、镜 16 出点改**硬切**（32.25–32.75 静帧）；新增 **§6.1 S6 文字层四项**（角标 `n=10/17/12 ｜ pulse 2026-11-23`、口径小字「赞粉比＝点赞数÷粉丝数，不等于播放量」、三档标签、柱顶数字，后期叠加不出图）+ 镜 3 双标签、镜 8 章心；§2 镜 11 俯视母版定**方案 b**（新增 `xiaobairen-topdown.png`、底图不含人物）；§7.2 交付清单按 32.75s 与文字层重算；§4 补 i2v 静帧来源；§3/§5.5/§8/§9/§10 同步；§7.1 补 `shot-12-hi.png` 尺寸例外 | 对齐 `02-storyboard.md` v2（§3/§3.1）与 `04-edit.md` v2（§3.5/§3.6/§5.2），执行 `05-review.md` v2 §6「剩余必改 2」6 条 + §4-5 连带项；03 v1 与 02/04 v2 两套时间线并存会直接导致音画不同步（一票否决） |

> 下游若改了本文件的任何规定（前缀、seed 段、命名），必须在此表加一行并写清原因，否则视为破坏风格一致性。

---

## 12. 状态（v2 交下一环）

```
done: 03-assets.md v1 → v2（32.75s 口径贯通文件头/§1.3/§7.1/§7.2；§6 镜 01 四拍 3.25s、镜 10 起 0.15s、镜 13 推近 2.75s 且只推柱体层、镜 16 出点硬切 + 32.25–32.75 静帧；新增 §6.1 S6 文字层四项 + 镜 3 双标签 + 镜 8 章心；镜 11 俯视母版定方案 b；§7.2 交付清单与 §11 变更记录重算）
open: assets/ 仍空（10 张生成图 + 1 张合成 + 1 张高清导出 + 16 段 mp4 + seeds.csv 全部待产出）；`04` §3.5 的 C07「只发」在 02 镜 7 仍漏（不属本文件）；C03「最」字待 01/02/04 同步改「更」；TTS 引擎与 BGM 授权未定；镜 11 俯视母版是否够用待分镜师复核
next: 图片制作师先出正面母版 + 俯视母版并锁 seed，再按 §3 出 8 张分镜图（镜 11 底图 0 人）→ 视频制作师按 §6 出 16 段 mp4（合计 32.75s）→ 剪辑按 §6.1 叠文字层后走 `04` §7.3 九条自检
```

