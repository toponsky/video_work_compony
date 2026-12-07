# 03 · 视频生产 SOP（2026-12-03 修订）

> **当前主产线是《生活里的小真相》**（`company/18-series-insight.md`）：3–4 镜、14–16 秒、第 3 镜必须给「看得见的证据」（日期/刻度/对比）。
> **婆媳线《婚姻里的那些事》已于 2026-12-02 22:50 停线（`state/decisions.md` D-20261202-09）：`company/11-series.md` 只作归档，任何镜都不许照它生产，spec 里出现「婆婆/儿媳/婆媳/娘家/彩礼」会被 `check_spec.py` 直接拦下。**
> 本文件是「视频制作流程」的唯一入口；提示词规范见 `10-h3-prompt.md`，验收见 `09-qc.md`。

## 1. 总流程与关卡

```
① 选题        G1 立项（CFO 批）
② 脚本        G2 脚本过审（审查 + 开发经理）
③ 分镜        G2 同批
④ 素材生成     （ComfyUI：场景 v2 + 三参考静帧）
④′ 静帧预审    G0 双脚落地 / 无悬空腿 · 无多腿缺脚（阻塞：不过不许进 ⑥，见 09-qc §11.5）
⑤ 配音/声音    （IndexTTS + BGM + 室内底噪）
⑥ 剪辑合成     （H3 音频驱动 → 超分 → 字幕 → 钩子）
⑦ 终审        G3 成片过审（09-qc 第 8 节 + 第 11 节闸门）
⑧ 发布        G4 IT 执行
⑨ 数据回收    7 天 / 14 天
⑩ 复盘        G5 市场部
```

## 2. 阶段表（B 线口径）

| 阶段 | 负责 | 关键动作 | 产出 | 时间盒 |
|---|---|---|---|---|
| ① 选题 | 市场部 | pulse 拆「开场冲突 + 反转」结构 | brief | 30 分钟 |
| ② 脚本 | 编剧 | 3 句台词、每句 ≤14 字 | `01-script.md` | 30 分钟 |
| ③ 分镜 | 分镜师 | 3 镜：冲突 / 回应 / 反转；标动作与运镜 | `02-storyboard.md` | 20 分钟 |
| ④ 素材 | 图片制作 | 场景当 image1；单人 `--char`，双人 `--prop`；每张前 `/free` | `stills/` | 6–10 分钟 |
| ④′ 静帧预审 | 审查 | **先看腿和脚**：双脚是否落地、有无悬空腿/多腿/缺脚/穿模；跑 `still_gate.py --dir` 出 `stills/still_feet_sheet.png` 逐张看；静帧错 = 视频必错，错一张就不许开 H3 | 脚部拼图 + `06-qc.md` 的 G0 行 | 2 分钟 |
| ⑤ 声音 | 配音师 | 先确认角色音色已在 `assets/manifest.json` 登记；逐句 TTS；BGM 0.50 + 压缩 + 底噪 0.08 | `mixed_bgm.wav` | 3 分钟 |
| ⑥ 剪辑 | 视频制作 | **镜长 ≈ 驱动音频长（差 ≤0.2 秒）**；15 秒片默认走一镜到底（`h3_take.py`，见 §3.2），多镜时最多 2 镜；超分 → 半透明底框字幕 → 结尾钩子 | `final.mp4` | 15–20 分钟 |
| ⑦ 终审 | 审查 | `qc_check.py` + `motion_check.py` + `check_av_len.py` + 09-qc 第 8 节与第 11 节闸门 | `05-review.md` + `06-qc.md` 签核单 | 15 分钟 |
| ⑧ 发布 | IT | 队列 → 中台登记 → 链接校验 | 发布记录 | 15 分钟 |

## 3. B 线七步（照着做）

1. **场景（生活化 v2）**：`assets/scenes/living-room-v2.png`、`kitchen-v2.png`、`doorway-v2.png`。要有生活物件（橘子、全家福、晾衣架、拖鞋、切菜板、水蒸气），不是空房间。**要复现某张外部画面的影调**，先走技能 `style-card` 出风格卡（只抽光影/色温/影调/质感，不抄人和房间），再写静帧 prompt。
2. **静帧 · 单人**：`--scene 场景 --char 人物卡`，场景当 image1（人物卡当主图会保住灰底）。出图后裁到腰上：
   `ffmpeg -i s01.png -vf "crop=520:930:200:290,scale=864:1536" s01.png`
   **裁完必须看脚**（2026-12-01 b16 教训：静帧一条腿抬在茶几上方，H3 把它带满整镜）：
   - 静止说话 → 两只鞋底都接触地面；走位 → 前脚落地，禁 `strides` / `kicks the door` / `mid-stride`
   - 跑 `python3 scripts/still_gate.py --dir content/output/<slug>/stills`，看 `still_feet_sheet.png`
   - 四条硬判 + 提示词写法见 `09-qc.md` §11.5、`10-h3-prompt.md` §9.4
3. **静帧 · 双人**：`--scene 场景 --char A --prop B`（三参考图）。prompt 分别锁两个人的脸、发型、衣服（「olive-green polo」），不写就会给婆婆换白 T。
4. **H3 动作**：每镜写物理指令——`walks two steps toward the camera` / `raises her arm and points` / `sets the towel down and turns her body`；双人镜不写走位，用抬手、指人、转身。**只写「看着镜头说话」= 不会动。**
5. **H3 运镜**：`Camera slowly pushes in and follows her.` / `Camera arcs right.` / `Camera trucks left.`
6. **双人镜口型**：spec 写 `"two_shot": true` + `"drive_note"`（只有某一边的人说话，另一边闭口），否则两张嘴一起动。
7. **声音 + 交付**：BGM 0.50（压缩 3:1）+ 室内底噪 0.08 + 淡入 1.2s / 淡出 1s，整片 -13～-14 LUFS；字幕半透明底框；结尾钩子 1.3 秒；跑 `qc_check.py`，再按 `09-qc.md` 第八节打勾。

### 3.2 一镜到底（2026-11-30 起，15 秒片默认走这条）

**为什么默认**：一镜到底只有一张首帧，跨镜换脸结构性消失；镜长跟着驱动音轨走，不会出现「话说完嘴还在动」。2026-11-30 实测：旧的多镜版空转 35% / 30%，一镜版降到 2% / 3%。

**什么时候适合**：两人同框对峙、15 秒以内、对白 3–5 句、一个场景一场戏。需要换机位或两个地点时，才回到 §3 的多镜流程（2 镜为上限）。

**spec 结构**（`content/day<NN>-<slug>-take.json`）：

```json
{
  "slug": "day20-w03-take",
  "hook": "这个方案是我写的 你签名倒挺快",
  "end_hook": "下次带你看别的",
  "bgm_tags": "light plucked acoustic guitar, curious, gentle, sparse, no drums",
  "take": {
    "scene": "assets/scenes/office-v2.png",
    "chars": ["assets/characters/work-woman.png", "assets/characters/boss.png"],
    "seed": 73000101,
    "denoise": 0.85,
    "prompt": "<英文静帧描述：两个人分别在哪、衣服脸部怎么锁>",
    "neg": "extra people, different person, duplicated face, ...",
    "action": "<整段连续动作，一段话写完>",
    "camera": "Camera holds a steady medium two-shot, slight push-in.",
    "two_shot": true,
    "drive_note": "Only the woman in the white shirt speaks first; the other keeps his lips completely closed.",
    "people": "Chinese colleagues",          // 可选，默认 Chinese women；职场传 Chinese colleagues
    "lines": [
      {"line": "这方案，署名怎么是你？", "speaker": "work-woman", "voice": "assets/voices/woman.wav", "pause": 0.15}
    ]
  }
}
```

`chars[0]` = image2（主角色），`chars[1]` = image3（第二角色/道具），配合 `scene` 就是三参考图。

**命令**：

```bash
python3 scripts/check_spec.py content/day17-b1-take.json     # 音色/性别/prop/时长闸门
python3 scripts/h3_take.py content/day17-b1-take.json        # 出 final（含超分）
python3 scripts/h3_take.py content/day17-b1-take.json --preview   # 只看样子，不超分
```

**脚本内部顺序**：三参考图合成首帧 → 逐句 TTS → 按 `pause` 串成一条驱动音轨 → 超过 13.8 秒自动 `atempo` 加速（上限 1.3×，字幕时间同步缩放）→ H3 一次生成 → 按音轨裁掉尾巴（留 0.3 秒）→ BGM + 底噪 + 字幕 + 头钩 + 尾钩。

**出片后必须跑**：

```bash
python3 scripts/check_av_len.py content/output/day17-b1-take   # 空转 ≤15%
python3 scripts/motion_check.py content/output/day17-b1-take/final.mp4
python3 scripts/qc_check.py --video content/output/day17-b1-take/final.mp4 --spec content/day17-b1-take.json
```

**2026-11-30 实测基准（可作为回归对照）**：

| 片 | 时长 | 空转 | 动作强度 | 台词 | 换脸 |
|---|---|---|---|---|---|
| 婆媳 day17-b1-take | 13.89s | 2% | 2.4 | 5/5 | 无 |
| 职场 day18-w1-take | 10.95s | 3% | 3.4 | 3/3 | 无 |

**已知限制**：

1. **动作强度偏低**：单镜没有切镜带来的帧跳变，`motion_check` 天然比多镜低 1.5–2 分；分镜时要用「走位 + 跟拍」补（见 §8 坑 15）。
2. **台词长会把音轨顶到 15 秒上限**：IndexTTS 实测约 **0.45 秒/字**（含标点和停顿），不是 0.3；5 句 × 9 字 ≈ 15 秒，写台词时按 0.45 估。
3. **加速有听感代价**：为了压进 13.8 秒，脚本会加速到最多 1.3×；能被 ASR 识别，但语速偏快，尽量靠短台词而不是加速解决。

### 3.1 出图速度守门

Qwen 连续出图会把 20G 模型换出显存，单张从 ~95s 掉到 110s/it（一张 40 分钟）。**每张静帧前 POST `/free`**——`h3_drama4.py` 已内置，手工出图也要先调。

### 3.9 ComfyUI 队列：排队即提交，不等空闲（2026-12-01 Owner 规则）

ComfyUI 自带 task list（`/queue` 的 `queue_running` + `queue_pending`）。**它是队列，不是锁**：

- 第 ④ 步出静帧、第 ⑥ 步 H3，一律**直接提交**：有任务在跑就让它排在后面，不要 sleep 等空闲。
  多镜片子一次把 3 张静帧 / 3 条 H3 连着提交，让它们自己排队。
- 卡忙的时候**不要** `POST /free`（会把正在跑的那条 job 的模型挤掉）。`scripts/comfy_queue.py`
  已经内建判断，`h3_drama4.py` / `manju_image.py` / `tide_render.py` 只在队列空时才清显存。
- 查状态：`python3 scripts/comfy_queue.py`；连不上按「忙」处理。
- **排队不降标**：G0–G5 一道都不许省（`09-qc.md` §11.1），排队只影响等多久，不影响过不过。

### 3.10 生图两条线：Qwen 出分镜，H3 出封面（2026-12-01 接入）

公司现在有两套出图模型，**分工是硬的，不要混用**：

| 用途 | 模型 | 脚本 | 理由 |
|---|---|---|---|
| 分镜静帧（要接 H3 视频的首帧） | Qwen-Image-Edit 2511 | `scripts/qwen_compose.py --scene --char --prompt --out` | 场景和人物卡**保真**，跨镜一致性靠它 |
| 封面 / 头图 / 脸卡 / 角色定妆 / 情绪板 | MiniMax H3 Image（`minimax_h3_image_pruned_int8` + qwen3vl_32b + 尘星 LoRA） | `scripts/h3_image.py` | 质感/皮肤/发丝明显更强，6 步 lcm，一次出多张 |

```bash
# 封面（文生图，一次 3 张挑一张）
python3 scripts/h3_image.py --prompt "超写实电影感剧照…顶部留空压标题…" \
    --out content/output/<slug>/cover-h3.png --w 1080 --h 1920 --seeds 3

# 带参考图（prompt 里 <Picture 1>=场景、<Picture 2>=人物卡）
python3 scripts/h3_image.py --scene assets/scenes/living-room-v2.png \
    --char assets/characters/mother.png --prompt "…" --out x.png --w 864 --h 1536
```

**已知边界（2026-12-01 实测，别重复踩）**：

- 带参考图时 **场景会重排、衣服会换、脸会换**（同一间客厅被画成另一间、polo 衫变碎花上衣）。
  所以它**不能**出分镜静帧；要「就是我们那间客厅 + 就是这张脸」只能走 Qwen。
- 分辨率按 2048×2048 面积调优：**别用模板里的 16MP**，`--w 1080 --h 1920` 或 `--mp 1.33` 足够，
  16MP 只是放大、耗时翻 5 倍。
- 任何由它生成、**后来进了视频**的静帧，一样要过 G0 静帧预审（`09-qc.md` §11.5）。

## 4. 规格基线（2026-11-27）

| 项目 | 标准 |
|---|---|
| 画幅 | 竖屏 1080×1920（视频号/抖音/小红书） |
| 时长 | **B 线 10–15 秒**；A 线/其他 30–90 秒 |
| 镜数 | **H3 单镜 5–15 秒，15 秒可以一镜到底**（2026-11-30 Owner 确认）。15 秒优先 1 镜，最多 3 镜；镜数越多跨镜越容易换脸，能一镜演完就别切。写「5 镜 15 秒」仍然做不到——那是单镜最短 5 秒的下限问题 |
| 字幕 | 硬字幕 56px，半透明底框（亮背景也读得清），不遮脸 |
| 音轨 | 人声为主；BGM 0.50 + 底噪 0.08；整片 -13～-14 LUFS |
| 动作 | 每镜必须有可见身体动作 + 运镜；双人镜用局部动作（抬手/指人/转身） |
| 钩子 | 前 1.6 秒大字 + 结尾系列钩子停留 ≥1 秒 |
| 场景 | 只用 `assets/scenes/*-v2.png` |

## 5. 目录与命名

```
content/day<NN>/<slug>.json       spec（剧本 + 动作 + 运镜）
content/output/<slug>/            stills / vo / clips / final.mp4
content/queue/YYYY-MM-DD.json     发布队列
projects/YYYYMMDD-<type>-<slug>/  其他类型项目的文档式目录
```

## 6. 交接规则

- 每个阶段完成即写文件；下游只读上游文件，不依赖口头上下文
- 文件头部写 `阶段`、`负责人`、`时间`、`上游文件`
- 返工必须写明「哪一版、为什么、改了什么」，追加不覆盖

## 7. 一次过审率

目标 ≥ 70%。连续 5 条首审不过，CFO 介入查是脚本问题还是审查标准问题。

## 8. 这次踩过的 8 个坑（2026-11-27，已固化进代码/文档）

| # | 翻车 | 根因 | 对策 |
|---|---|---|---|
| 1 | 人物站在灰底影棚 | 人物卡当主图 | 场景当 image1；单人也一样，出图后裁腰上 |
| 2 | 两个人放不进同一间屋 | 只用两张参考图 | `--prop` 传第三张：场景 + 人物 A + 人物 B |
| 3 | 人只会动嘴，没有身体动作 | 只写「看着镜头说话」 | 物理动作指令（走两步/抬手/指/转身/放下） |
| 4 | 没有运镜 | 没写相机 | `Camera pushes in / arcs / trucks` |
| 5 | 双人镜两张嘴一起动 | 没锁说话人 | `two_shot` + `drive_note` |
| 6 | BGM 听不见、像干声 | 0.10 音量 + H3 原声被丢 | BGM 0.50 + 压缩 + 底噪 0.08 |
| 7 | 成片静音（-91dB） | 超分后的静音轨抢了默认音轨 | 显式 `-map 0:v:0 -map 1:a:0`；`h3_drama4` 加 SILENT_FINAL 守门 |
| 8 | 中台视频链接变 HTML | 换版丢了 `/videos`、`/covers` 路由 + assets 被清 | 路由补回（见 `infra/ARCHITECTURE.md`）；`upload_assets.py` 上传后校验 `LINK_FAIL` |
| 9 | 成片像「没有下半身」 | 静帧按胸像裁到腰，腰际线正好落在画面下沿，鞋架/茶几顶在腰下 | 首镜用「头到膝」的中全景，腿脚入画；或干脆裁到胸上，别把腰际线留在画面下沿。出图后先看腰线（2026-11-28 b9 第1镜） |
| 10 | 自动 QC PASS 就交付（2026-11-30 b14/b15） | 把 `qc_check.py` 技术项当成审查通过；`motion_check` 数字已低于 4.0、切头/赤脚/重复道具已在抽样帧里看到，却写进 note 没重出 | 按 `09-qc.md` §11 闸门：motion ≥4.0、逐镜全帧、三项人工、每片一张 `06-qc.md` 签核单；GPU 压力不算理由 |
| 11 | 话说完了嘴还在动（2026-11-30 婆媳 v1：全片 35% 空转） | 镜长公式 `max(5, 台词+0.5)`，短台词被撑到 5.17 秒，H3 在空档里继续动嘴 | 镜长 ≈ 驱动音频长（差 ≤0.2 秒）：一镜到底，或按 VO 裁尾巴，或把台词并到相邻镜；出片前 `check_av_len.py` 空转 >15% 不合格 |
| 12 | 第 2 镜婆婆换了个人（2026-11-30） | spec 没写 `compose.prop`，每镜各自重绘首帧 | 双人镜必填 `prop`；`check_spec.py` 拦住；仍有漂移就改一镜到底（只合成一张首帧） |
| 13 | 45 岁男主管用老太太的音色（2026-11-30 职场 s2） | spec `voice` 写了 `mother.wav`，产线不校验 | 声音样本进 manifest 并带 `sex/age`；`check_spec.py` 校验角色与音色匹配 |
| 14 | 火山版婆婆台词由媳妇一人念完（2026-11-30） | 纯文本生成、没传参考图、没标「谁在说」 | 按 `company/16-volc-prompt.md`：标角色 + 传参考图 + 锁场景 + 时间轴对时长 |
| 15 | 一镜到底动作强度上不去（2026-11-30：2.4 / 3.4，门槛 4.0） | 单镜没有切镜帧跳变；且演员大部分时间站着说话 | 分镜阶段就写**位移**：进门/逼近/后退/转身出画 + `Camera arcs right and follows her out`；一段戏至少 2 次明显位移 |
| 16 | 按 0.3 秒/字估台词，结果 15 秒片实际要 18 秒（2026-11-30） | IndexTTS 实测含停顿约 **0.45 秒/字** | 写台词按 0.45 估；超过 13.8 秒脚本会自动加速（≤1.3×），但优先改短台词 |

## 9. 交付前

**出片前（spec 阶段，2026-11-30 新增）**：

```bash
python3 scripts/check_spec.py content/day<NN>/<spec>.json
# 阻塞：voice 未登记；角色与音色性别不符；双人镜缺 compose.prop
# 警告：台词 <4.7 秒还单独成镜（会空转），建议并镜或改一镜到底
```

**出片前（静帧预审，2026-12-01 新增）**：

```bash
python3 scripts/still_gate.py --dir content/output/<slug>/stills   # 出 still_feet_sheet.png，逐张看脚
# 脚本只摆图不做判定：VLM 会把「一条腿抬在茶几上方」答成「也着地」，结论必须人看
```

**出片后（终审阶段）**：

```bash
python3 scripts/check_av_len.py content/output/<slug>   # 每镜空转 ≤15%，超了返回非 0
python3 scripts/still_gate.py --video content/output/<slug>/final.mp4 --shots 3   # 每镜首/末帧的脚
```

再按 `09-qc.md` 第八节「交付前 8 项」+ 第十一节「审查闸门 G1–G5」逐条打勾，并写出 `content/output/<slug>/06-qc.md` 签核单（没有这张单不算交付），最后跑：

```bash
python3 scripts/upload_assets.py --day <YYYY-MM-DD>   # 每个链接必须 206 + video/mp4
```

## §8 Asset 库与多参考图（2026-11-30）

**开新片先查 `assets/README.md`，能复用就不重生。** 跨集一致全靠这份库。

| 类型 | 位置 | 现状 |
|---|---|---|
| 场景 | `assets/scenes/` | 8 个（客厅/厨房/门口/走廊/办公室） |
| 人物 | `assets/characters/` | 4 个（婆婆/儿媳=**婆媳线停线，仅归档**；小林/张总=职场在役） |
| 声音 | `assets/voices/` | 3 个（mother/woman/boss） |
| 道具 | `assets/props/` | 1 个（猫窝）——**严重不足** |

### 三参考合成

```
qwen_compose --scene <背景> --char <人物> --prop <道具>
```

| 构图 | 主图画布 |
|---|---|
| 全景/环境 | scene |
| 人物特写 | char |
| 道具特写 | prop |

**每个 spec 的 compose 三件齐全**（scene + char + prop）。少一件，模型就自己编房间/编道具。

### 待补道具（按优先级）

钱包、房产证、金镯子、年终奖信封、工资卡、手机、快递盒、护肤品

## §9 角色声音

音色的生产与替换见 `company/17-voice.md`：Seed Audio 文字造音色（约 0.1 元/个）→ 存 `assets/voices/` → IndexTTS 日常克隆（免费）。

## §8 资产隔离铁律（2026-12-03 Owner 定）

> **每一条故事线，必须有自己完整的一套 assets（人物、脸卡、场景、道具、音色）。
> 不许复用别的故事线的资产，除非 Owner 本人明确说了可以。**

### 8.1 什么算「一套」

| 类别 | 每条线必须自备 |
|---|---|
| 人物卡 | 该线全部出场角色，含定妆（服装/发型/鞋） |
| 脸卡 | 需要换脸/特写时的正脸、侧脸参考 |
| 场景卡 | 该线出现的每个房间/地点，一个都不许借 |
| 道具 | 剧情里出现的关键物件（房本、礼盒、镯子…） |
| 音色 | 每个角色的声音，且必须是这条线自己审定的 |

### 8.2 目录规范

```
assets/lines/<线名>/characters/
assets/lines/<线名>/faces/
assets/lines/<线名>/scenes/
assets/lines/<线名>/props/
assets/lines/<线名>/voices/
```

线名用系列 slug：`popo`（婚姻里的那些事）、`insight`（生活里的小真相）、`office`（办公室那点事）、`manju`（漫剧）、`mv`（音乐 MV）。

### 8.3 为什么

- **串味**：婆媳线的客厅出现在生活真相里，观众第一眼就认出来是同一套棚
- **穿帮**：道具靠临时生成，同一条线里前后两集会不一样（12-03 鸡蛋条的蛋被画成打散的）
- **责任不清**：出了质量问题，不知道是资产的问题还是提示词的问题

### 8.4 怎么执行

1. spec 里引用的资产路径**必须**在该线的 `assets/lines/<线名>/` 下
2. `check_spec.py` 会拦跨线引用（已有 `insight` 判据，其余线陆续补齐）
3. 新增线时，先建目录、先出全套资产、**Owner 审定后**才允许生产

## §8.5 候选生成规则（2026-12-03 两次翻车后定）

> 一句话：**变体用 Qwen 编辑，新资产用 H3。**

### 8.5.1 两种任务，两种工具

| 任务 | 工具 | 为什么 |
|---|---|---|
| **同一主体的多个选项**（同一张脸换光线、同一只镯子换角度、同一间厨房换时段） | **`qwen_compose.py`（图像编辑）** | 它是在原图上改，主体不会跑 |
| **新资产**（再来一个新婆婆、一套新厨房、新道具） | `h3_image.py` 或 Qwen | 需要创作全新内容 |

### 8.5.2 H3 做变体为什么一定失败

2026-12-03 实测两次：

| 资产 | v1（正确） | H3 生成的 v2–v5 |
|---|---|---|
| 婆婆 | 绿 polo 衫老太太 | **四宫格陌生美女拼图** |
| 金镯子 | 绞丝金镯 | **时尚模特全身照** |

原因：`h3_image` 把「同一主体，换光线」当成**新创作任务**，直接重画；`--seeds` 一次出多张还拼成四宫格。
**它不认参考图锁主体。**

### 8.5.3 Qwen 编辑的正确参数

```bash
python3 scripts/qwen_compose.py \
  --scene <原图> --char <原图> \
  --prompt "保持这个人的脸、发型、服装完全不变，换到窗边自然光，真实摄影" \
  --denoise 0.35~0.42 \
  --out <输出> --w 864 --h 1152
```

| 参数 | 要求 |
|---|---|
| `denoise` | **≤0.45**。高于 0.5 就开始改内容 |
| 提示词开头 | 必须写「保持…完全不变」，然后才是要改的部分 |
| 场景变体 | 写「保持家具布局与材质不变」，只改光线/机位 |
| 道具变体 | 写「保持形状、颜色、材质不变」，只改角度/打光 |

### 8.5.4 一个 asset 的 5 个选项怎么配

| 选项 | 来源 |
|---|---|
| `v1` | 原图（已审定过的） |
| `v2–v5` | Qwen 编辑：窗边自然光 / 侧 45 度 / 夜景暖光 / 正午硬光 |

**全部必须保主体。** 出现「不是同一个人/同一件东西」的候选，一律作废，不许进选择页。

### 8.5.5 入库前必须验

```bash
python3 scripts/assets_verify.py   # HEAD 检查每个候选 URL，404 的删掉
```

**只检查 200 不够**——内容错了照样是 200。命名规则会区分来源：
- `v2`…`v5` = Qwen 编辑（合格）
- `v2_1`…`v5_1` = H3 拼图批（**已知不合格，见到就删**）

## §14 规则冻结（2026-12-06 Owner 定）

**一天只定一次规则，白天不改。**

背景：2026-12-05 一晚之内改了 5 条规则（结束时间、GPU 让路、MiniMax 使用、重试次数、动作门槛），
执行者（同一批 agent）读到的是启动那一刻的版本，结果**写了新规则但按旧规则跑**，白改。

| 时段 | 允许做什么 |
|---|---|
| **每天 22:00 前** | 可以定/改当天规则 |
| **22:00 – 次日 22:00** | **规则冻结**，只执行不修改 |
| 紧急例外 | 只有「会造成发不出去/花错钱」的事可以先改，并在 `state/decisions.md` 记明原因 |

**改规则必须写进 `state/decisions.md`**，并注明生效时间（当晚 or 次晚）。

## §15 决策与闸门必须同步（2026-12-06 事故后定）

**事故**：Owner 两次说「MV 改成每天一条」，决策写进了 `decisions.md`，
但 `state/mv-stop.flag` 还立着，发布脚本仍按停线拒发（MV_BLOCKED）。
**根因：决策在文档，执行在代码/flag，两边没有联动。**

### 15.1 什么叫「闸」

系统里会**直接拦住生产或发布**的东西：

| 类型 | 例子 |
|---|---|
| flag 文件 | `state/mv-stop.flag`（MV 停线） |
| 脚本词表 | `check_spec.py` 里的婆媳词汇（出现即 FAIL） |
| 任务提示词里的禁止项 | “禁止火山”“不许出连载” |
| 数据红线 | `09-qc §12.4` 完播 <5% 连两条停线 |

### 15.2 铁律

**任何改变产线口径的决策，必须同时回答三个问题：**

1. 有没有 flag 需要删/加？
2. 有没有脚本词表需要改？
3. 有没有任务提示词需要改？

**回答写进决策条目**，三项都写“无”也要写。

### 15.3 每天自动对一遍

```bash
python3 scripts/gate_audit.py
```

列出当前所有硬闸 + 最近 12 条决策，人眼确认有没有冲突。

**挂到 09:05 的检查任务里**；发现冲突先报，不要自行拆闸。
