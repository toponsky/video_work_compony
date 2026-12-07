# 10 · H3 提示词规范（开发部 · 视频组技能）

> 依据官方 `MiniMax-AI/MiniMax-H3` 的 `skills/h3-prompt-writing`。
> 官方全文副本：`docs/h3/base-en.txt`。写 H3 提示词前必须按本文检查。

## 1. 三种用法，先选模式

| 模式 | 何时用 | 我们的脚本 |
|---|---|---|
| **I2VA**（首帧驱动） | 有一张静帧，要做动作/表情 | `scripts/h3_talk.py` |
| **静默画面**（I2VA + 闭口） | 我们要自己配 TTS 声，只需要画面 | `scripts/h3_drama3.py` |
| **音频驱动** | 口型必须跟着我们的配音 | 待搭（VRGDG_MiniMaxH3AudioDrive） |

## 2. 提示词结构（固定三段）

```
For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.

integrated_multimodal_description: [Shot 1] ...

overall_soundscape: ...

non_diegetic_music: ...
```

- 第一行是 **I2VA 固定句式**，必须一字不差，后面空一行
- 三个字段顺序不能换
- 全英文写描述；**只有台词、歌词、画面上的文字保留原文**

## 3. 对白规则（最容易错）

1. **说话人必须给稳定 ID**：`(S1)`、`(S2)`，同一人跨镜不变
2. **声线描述写在 `<d>` 外面**：年龄、性别、音高、音色、语速、口音
3. **`<d>` 里面只放语言标签和台词原文**：`<d>[Chinese] 妈，猫呢？</d>`
4. **必须给时间锚**：`At 00:00.600, she looks at the camera and says ...`
5. **必须写语速**：`slowly` / `measured speaking rate` / `hurried`
6. 同一句跨切用 `<scenetrans>`；被截断用 `<cutoff>`
7. 画外音用固定短语 `says in an off-screen voiceover`，并紧接着写 `while her lips remain completely closed`

### 正确示例

```
At 00:00.600, she looks at the camera and says slowly in an older, low,
slightly hoarse female voice with a measured speaking rate (S1):
<d>[Chinese] 我今年六十三了，一个人住，孩子们都不在身边。</d>
```

## 4. 时长匹配（我们翻过车的坑）

**官方要求：描述里覆盖的总时长 = 请求的视频长度。**

反面案例：把一句 5 个字的话塞进 6.5 秒的片子。
模型在空档里只能瞎补，实测 ASR 出来是「滚 / 妈 / 妈妈」——**不是模型不会说中文，是时长不匹配造成的幻觉**。

正确做法：

- 先算台词语速（中文约 **0.3 秒/字**，慢速 0.35）
- H3 时长 = 语速 × 字数 + 0.8 秒缓冲，且 ≥ 5 秒、≤ 15 秒
- 我们的产线已经这么做了：`sec = max(5, min(15, round(tts_duration + 0.8)))`
- **单镜区间是 5–15 秒，不是 5 秒**（2026-11-30 Owner 确认 + 实测）：15 秒可以**一镜到底**，不必切成 3 镜。5 镜 25 秒不是物理限制，是「一句台词一片」的旧写法。
- **一镜 15 秒怎么做**：把多句台词用 0.2–0.4 秒停顿串成一条 12–14 秒的驱动音轨，一次性喂给 H3，口型全程跟这一条音轨，没有跨镜漂移。
- **代价**：单镜有 5 秒下限，2.7 秒的短台词也要占满 5 秒，尾巴空转 2 秒——所以要么一镜演完，要么按 VO 长度裁掉尾巴，别留 30% 的静音。

## 5. 我们的两种产线写法

### A. 只要画面（配音用 IndexTTS）

```
... preserving face, hair, clothing, room and lighting. She stands still and
breathes quietly, mouth stays closed, no speech, subtle micro-expression,
no other people, camera static.
overall_soundscape: quiet room tone only.
non_diegetic_music: none.
```

要点：明确 `no speech` + `mouth stays closed`；音轨后期丢弃，只用画面。

### B. 要 H3 自己说（用来生成音色样本）

按 §3、§4 写；台词写满时长，不要留大段空白。

## 6. 常见错误对照

| 现象 | 原因 | 修法 |
|---|---|---|
| 语音乱码/碎词 | 时长与台词不匹配 | 按 §4 重算时长 |
| 语音节奏怪 | 没写语速 | 加 `slowly` / `measured speaking rate` |
| 音色跳变 | 说话人没有稳定 ID 或描述缺失 | 加 `(S1)` + 年龄性别音高音色 |
| 说了不该说的话 | `<d>` 里混入描述 | `<d>` 内只留语言标签 + 台词 |
| 画面人物漂移 | 没写保持首帧特征 | 加 `preserving face, hair, clothing...` |
| 嘴在动但我们要配音 | 没写闭口 | 加 `mouth stays closed, no speech` |

## 7. 自检清单

- [ ] 第一行是 I2VA 固定句式
- [ ] 三个字段齐全且顺序正确
- [ ] 每个说话人有 `(S1)` 且声线描述在 `<d>` 外
- [ ] 每句台词有时间锚和语速
- [ ] 请求时长 ≈ 台词时长 + 0.8 秒
- [ ] 静默模式明确写了 `no speech` / `mouth stays closed`

## 8. 实测记录（2026-11-26）

| 用例 | 台词 | 请求时长 | 结果 |
|---|---|---|---|
| 反面 | 妈，猫呢？（5 字） | 6.5 秒 | ASR 出「滚 / 妈 / 妈妈」——乱码 |
| 正面 | 我今年六十三了，一个人住，孩子们都不在身边。（22 字） | 12 秒 | ASR 出「我今年63了,一个人住,孩子们都不在身边。」——**一字不差** |

结论：**H3 的中文语音本身没问题，问题是时长与台词不匹配。** 台词要把时长填满，空档越大越容易胡说。

附带收益：这条 12 秒的 H3 输出被抽成音频，成了「婆婆」的 IndexTTS 音色样本（`assets/voices/mother.wav`），克隆后说「妈，猫呢？」ASR 可识别。

## 9. 静帧合成规则（Qwen-Image-Edit）

**图片顺序决定人物去留。** Qwen 以「主图」为画布，主图里没有的主体，它倾向于不画出来。

| 镜头类型 | 主图（image1） | 参考（image2） | 例子 |
|---|---|---|---|
| 人物特写 / 中近景 | **人物卡** | 场景空镜 | 少妇正面近景 |
| 全景 / 环境交代 | 场景空镜 | 人物卡（仅参考风格） | 客厅全景 |

实测翻车：

- 主图=客厅、参考=人物卡 → 输出是**空房间，人没了**
- 主图=人物卡、参考=客厅 → 人物在、房间在、脸正确

其他要点：

- 重绘强度 `denoise` 0.85–0.9：太高会重画房间（曾出现深蓝夜景），太低人物贴不进去
- 提示词必须写明「Keep the room exactly as image1」和「Do not copy the grey studio background」
- 负向词固定加：`empty room, no person, tiny figure, back to camera, dark, blue cast, different room, bookshelf`
- 场景锁定时再补：`do not add furniture, no new objects, no refrigerator, no lamp`（实测模型会自行加家具）

### 9.1 三参考图：双人同框（2026-11-27 实测）

**场景当主图**时，Qwen 才能把房间完整画出来；人物卡当主图会保住灰底，房间进不来。

| 镜头 | image1（画布） | image2 | image3 | 参数 |
|---|---|---|---|---|
| 单人中近景（要房间） | **场景** | 人物卡 | — | `qwen_compose --scene 场景 --char 人物` |
| 双人同框 | **场景** | 人物 A | 人物 B | `qwen_compose --scene 场景 --char A --prop B` |
| 只要脸、不要房间 | 人物卡 | 场景（模糊背景） | — | 旧做法，慎用 |

- 双人 prompt 必须**分别锁两个人**的脸、发型、衣服（写「olive-green polo」），否则模型会把婆婆换成白 T。
- 单人中近景也走「场景主图」：人物会站得远一点，后期裁到腰上（crop 后 scale 回 864×1536），房间和人都保住。
- H3 音频驱动的双人镜：spec 写 `"two_shot": true` + `"drive_note"`，明确「只有左边/右边的人说话，另一人闭口」；否则两张嘴一起动，口型不过 QC。
- 参考：`content/output/day14-b5-drama/stills/s02.png`（双人）、`day14-b6-drama/stills/s02.png`（厨房生活感）。

### 9.2 身体动作与运镜（2026-11-27 实测）

只写「看着镜头说话」，H3 就只给你一张会动的证件照。**动作要写成可见的物理指令**：

| 写法 | 实测效果 |
|---|---|
| `She walks two steps toward the camera, stops, and speaks.` | 人真的走近，景别自然收紧 |
| `She raises her arm and points toward the door as she speaks.` | 手臂抬起、指向清楚 |
| `She sets the towel down, turns her body toward the camera, and speaks.` | 转身可见 |
| `She looks at the camera and speaks.` | 基本不动（等于没写） |

- 运镜也直接写：`Camera slowly pushes in and follows her.` / `Camera arcs right.` / `Camera trucks left.`，H3 会跟着动作推拉。
- **双人镜别写「走两步/走出去」**：实测两个人同框时走位几乎不动；改成局部动作（抬手、指人、转身、放下东西）最稳。
- 一集 3 镜里至少 2 镜要有「位移或大动作」，否则看起来就是三张会说话的静帧。

### 9.3 构图：腰际线不能留在画面下沿（2026-11-28 实测）

**踩过的坑**：b9 第 1 镜写的是 `Close-up, chest-up portrait`，出图后按腰裁切；腰际线正好落在 1080×1920 的下沿，鞋架顶在腰下面，成片看起来像「浮空上半身、没有下半身」。发布后才发现。

规则：

- 首镜要「有下半身」就写 **`medium-full shot from head to knees`** / **`cowboy shot`**，并明确 `both legs and feet clearly visible`；负向词加 `missing legs, cropped legs, cut at waist, floating torso, disembodied body`。
- 只想要胸像就裁到**胸上**，不要让腰际线出现在画面下沿；前景不要放鞋架、茶几、柜门这类会「接在腰下」的物件。
- 出图后先看腰线：人物躯干是否在下沿被切断、下面是否直接接背景物件；有问题只重出该镜。

### 9.4 静帧姿态：静止说话的人必须双脚落地（2026-12-01 实测）

> 教训：b16 镜1 的静帧里婆婆一条腿抬在茶几上方（prompt 写了 `strides toward the doorway`），
> 这张静帧就是 H3 的首帧，H3 把这根悬空的腿带了一整镜，首帧和末帧都是单脚悬浮。
> **静帧的错，视频一定继承**（详见 `company/09-qc.md` §11.5 G0）。

- 静止说话/对话镜：`both feet flat on the floor, both shoes resting on the floorboard, neither foot is off the floor, she is not walking`
- 走位镜：允许迈步，但前脚要**落地**；prompt 里禁 `strides` / `kicks the door` / `steps over` / `mid-stride`（会被画成一只悬空的脚）
- 负向词常备：`one leg raised, leg lifted, foot in the air, floating foot, mid-stride, knee lifted high, standing on one leg, extra leg, missing foot`
- 出片前跑 `python3 scripts/still_gate.py --dir <slug>/stills`，BLOCK 就不许开 H3

### 9.5 节奏与情绪（2026-11-29 Owner 反馈：动作太慢、情绪太丧）**动作要"快、脆、有结果"**，不要写过程性动作：

| ❌ 慢 | ✅ 快 |
|---|---|
| 她慢慢地站起来 | 她猛地站起来，椅子向后刮出声音 |
| 他缓缓抬起手 | 他抬手一把夺过来 |
| 她转过身去 | 她甩手转身，包带甩到桌上 |
| 两个人对视 | 她直接把东西拍在桌上，对方后仰 |

**禁止词**：慢慢、缓缓、轻轻、静静、沉默地、久久地。

**每个镜头必须有一个"完成态"动作**：拿起→已攥在手里；推开→门已经关上；扇→脸上红印。
H3 对"正在做"的动作渲染很慢，对"做完的结果"渲染干脆。

**情绪基调：不准丧**
- 每集必须有**一个反击/回击**动作，不是全程受气
- 表情不写"委屈/无奈/低头"，写"抬眼、抿嘴、冷笑、把杯子重放"
- 结尾不是叹气，是"她转身走了"或"她把东西收进包里"

**抽查标准**：静音看一遍，如果 3 秒内没有任何肢体位移或物体位置变化 → 重做该镜。

## 10. 声音与画面时长必须对得上（2026-11-30 Owner 强调）

**规则：每个镜头的画面时长 ≈ 这条驱动音轨的时长，差值 ≤ 0.2 秒。**

2026-11-30 的对照生产翻车就在这一条：`h3_audio_drive.py` 的镜长公式是 `max(5, 台词+0.5)`，两句 2.7 秒的台词被撑到 5.17 秒，婆媳 v1 全片 27.25 秒里有 9.59 秒（35%）是「话说完、嘴还在动、没有声音」。观众的第一反应就是「口型对不上」。

### 10.1 三条做法（按优先级）

| 做法 | 适用 | 具体 |
|---|---|---|
| **一镜到底** | 15 秒以内的整段戏 | 多句台词按 0.2–0.4 秒停顿串成一条 12–14 秒的驱动音轨，一次性喂给 H3；镜长自然等于音轨长 |
| **镜长 = 台词 + 0.3 秒** | 必须分镜，且台词 ≥ 4.7 秒 | 不再补到 5 秒下限；出片后按 VO 长度裁掉尾巴（`ffmpeg -t`），裁剪点在台词结束后 0.3 秒 |
| **换镜头** | 台词 < 4.7 秒 | 不让人物在这一镜说话：改成环境/道具/背影镜（闭口），台词并到相邻镜 |

### 10.2 禁止

- 禁止「一句台词 = 一片」，然后靠补静音凑 5 秒
- 禁止把 < 4.7 秒的台词放进单独一镜还让人物全程正脸开口
- 禁止交付前不核对：每条片子必须给出「镜长 / 台词长 / 空转占比」，空转 > 15% 不合格

### 10.3 自检命令

```bash
python3 scripts/check_av_len.py content/output/<slug>   # 打印每镜 镜长/台词/空转，>15% 返回非 0
```

### 10.4 一镜到底的实装（2026-11-30 落地，`scripts/h3_take.py`）

spec 用 `take` 结构（不是 `shots`），`h3_take.py` 负责：三参考图首帧 → 逐句 TTS → 按 `pause` 串成一条音轨 → H3 一次生成 → 按音轨裁尾 0.3 秒 → 字幕按真实句长排。生产细节见 `company/03-sop-video.md` §3.2。

### 10.5 实测数字（写 spec 时直接拿来估）

| 项 | 实测值 | 用途 |
|---|---|---|
| IndexTTS 语速 | **约 0.45 秒/字**（含标点停顿），不是 0.3 | 5 句 × 9 字 ≈ 15 秒；照 0.3 估会超 20% |
| H3 帧数公式 | `max(5, round(A+0.5))` 秒 × 24 fps，再补齐到 `%17` 的栅格 | 请求 14 秒实际出 14.2–14.4 秒，所以要留 0.5 秒余量 |
| 一镜 15 秒的安全线 | 驱动音轨 ≤ **13.8 秒** | 超过就自动 `atempo` 加速（上限 1.3×），字幕时间同步缩放 |
| 空转 | 多镜旧版 35% / 30% → 一镜版 **2% / 3%** | 这是一镜最直接的价值 |

**代价**：一镜没有切镜，`motion_check` 会低 1.5–2 分（切点天然有帧跳变）。要靠走位和跟拍补，不要靠加速和切镜补。

## 11. 人物声音样本是资产（新系列开拍前必须有）

**规则：一个新系列立项，人物卡和声音样本一起进素材库；没有合格样本的角色，不许写进 spec。**

### 11.1 素材库要求

`assets/manifest.json` 的 `voices` 每条必须有：`id`、`file`、`source`、`sex`、`age`、`note`；`characters` 每条必须挂 `voice`（默认音色）。

| 字段 | 说明 |
|---|---|
| `file` | `assets/voices/<id>.wav`，**8–15 秒**，单人、无背景音乐、无混响 |
| `source` | 来源写清楚：人工录制 / IndexTTS 示例 / **H3 生成 + ffmpeg 抽取** |
| `sex` / `age` | 产线据此校验「这个角色能不能用这个音色」 |

### 11.2 没有合适样本时的标准流程（H3 生成 → 截取 → 入库）

1. 用 `scripts/h3_talk.py` 让 H3 用一段**该角色会说的话**生成 5–15 秒（提示词见 §3、§4，写明年龄性别音色）
2. 用 `ffmpeg` 抽出音轨、去头去尾（保留最干净的一段 8–12 秒），存 `assets/voices/<id>.wav`
3. 跑 ASR 确认台词完整、无乱码（`whisper <wav> --language Chinese --model small`）
4. 登记进 `assets/manifest.json` 的 `voices`，并把 `characters` 的 `voice` 指过去
5. 之后所有 spec 的 `voice` 只能引用 manifest 里登记的 id

### 11.3 禁止

- 禁止把一个角色的音色挂到另一个角色上（2026-11-30 职场第 2 镜：45 岁男主管用了老太太的 `mother.wav`，画面是男人、声音是老太太）
- 禁止 spec 直接写裸路径（如 `assets/voices/mother.wav`）绕过 manifest

## 12. 双人镜必须走三参考图（`--prop`），不写就不许出片

§9.1 已经写明：双人同框要 `qwen_compose --scene 场景 --char A --prop B`，spec 里对应字段是 `"prop"`。但 2026-11-30 的婆媳 spec 没写 `prop`，第 2 镜的婆婆被重绘成长发年轻女性——**规则写了，没人执行**。

从现在起：

- 一条 spec 里只要有两个角色同框，`compose.prop` 必填
- 出片前跑 `python3 scripts/check_spec.py <spec>`：缺 `prop`、`voice` 未登记、角色与音色性别不符，直接非 0 退出，不许开始出片
- 三参考图仍保不住的脸，就用**一镜到底**（只合成一张首帧），别指望多镜拼接能锁住同一个人

### 9.6 单镜 15 秒（2026-11-30 定）

**本地 H3 一次能出 15 秒，不要在 5 秒处切。**

节点参数写明帧数范围 **124–362 帧（5.2–15.1 秒，24fps）**，超过 362 帧未训练。

| 做法 | 结果 |
|---|---|
| 3 镜 × 5 秒拼接 | 每镜独立生成 → 脸/衣/光都漂移，接缝明显 |
| **单镜 15 秒**（推荐） | 一次生成，无接缝；一句话里写清三段时间轴 |

单镜提示词必须写三段时间：

```
0-5s:  <动作 + 台词>
5-10s: <对方反应 + 台词>
10-15s: <反击 + 收尾>
```

工具：`python3 scripts/h3_single.py --scene ... --char ... --beat "0-5s… 5-10s… 10-15s…"`

**硬约束**：写全 `full body visible` + 鞋袜；禁弯腰/下跪（见 `09-qc.md` 第七节）。

## 13. 版本命名：候选 vN / 修改 vN.M（2026-12-01 Owner 定）

**一个素材（= 一个 spec / 一个 slug）为一个「版系」，根版 `v1`。**

| 关系 | 命名 | 目录 | 说明 |
|---|---|---|---|
| 候选 | `v1` `v2` `v3` | `<slug>` / `<slug>-v2` / `<slug>-v3` | **同一 spec 独立出 3 条**，只用于择优；互相并列，不是修改 |
| 修改 | `v1.1` `v1.2` | `<slug>-v1.1` / `<slug>-v1.2` | 对 `v1` 的返修（修一镜、改台词、修缺陷）；血缘挂原版 |
| 修改的修改 | `v1.2.1` | `<slug>-v1.2.1` | 继续往下挂，主号不变 |

**禁止**
- 把「修改」编成下一个候选号（`v1 → 修改 → 存成 v2`）。v2 只能代表「同 spec 的第二个独立候选」。
- 在已存在的目录里覆盖重出。重出前必须把旧 `final.mp4` 挪成 `final-<旧版本>.mp4` 留档，或直接出到新版本号目录。

**命令对应**
- 三个候选：`python3 scripts/make_candidates.py <spec> --variants 3` → `v1/v2/v3`
- 修改某版：`python3 scripts/h3_drama4.py <spec> --variant v1.1`（支持小数，落 `<slug>-v1.1`）

**登记**：中台 `variant` 写版本号本身；`selection_json.reason` 写「改了什么、为什么改、为什么发这版」，不要只写分数。

---

## 首帧 / 尾帧 / 视频动作：三种提示词必须分开写（2026-12-07 Owner 指正）

> Owner 原话：「首帧提示词，帧提示词，视频提示词，是不一样的东西。我感觉你在首帧提示词里放进了视频提示词的东西。而且视频要用手尾帧做。」

**错法（已踩两次）**：把「她站在秤上 → 然后转身走向冰箱拿生菜」整句写进**首帧**提示词。
图模型表达不了时间顺序，只能把两个时刻各画一个人 → **画面里出现两个人**（2026-12-07 c01 s01 就是）。

| 提示词 | 写什么 | 绝对不能写 |
|---|---|---|
| **首帧**（`compose.prompt`） | **一个静止瞬间**：此刻画面里有什么、人在哪、手脚什么姿势、表情、光线、景别、机位 | `then` / `turns and walks` / 前后两个状态 / 第二个人 / 视频运镜 |
| **尾帧**（`end_prompt`） | **同一个机位、同一个场景**的**结束瞬间**：手在哪、表情、道具在哪 | 新的场景/机位/人；与首帧差异过大的构图（差异只在“动作结果”） |
| **视频动作**（`action`） | **首帧到尾帧之间发生了什么**：动词序列（放下手、转身、拉开门、取出盒子） | 重复描述长相、服装、房间（那些由图锁） |

**写法要点**

1. 首帧/尾帧都用「静态现在时」：`she stands…`, `she holds…`，不用 `then`、`after`、`starts to`。
2. 首尾帧**构图尽量一致**：机位、景别、光位不动，只改手/身/道具。H3 靠这两张推中间，构图差太大会漂。
3. 视频动作只写中间过程，一句话说完：`She lowers her finger, turns toward the fridge, pulls the door open, takes out a lettuce box, turns back holding it.`
4. **数字/文字不要交给图模型**：秤屏、日期、屏幕内容一律 `blown out, unreadable`，要表达就用字幕或旁白。
5. 单人镜在负向词里固定加：`two people, second person, clone, duplicate body`。

**执行**：spec 里三件套 —— `compose.prompt`（首帧）+ `end_prompt`（尾帧）+ `action`（动作）。
`h3_drama4.py` 会自动出 `s{i}_end.png` 并把它作为 `--last` 传给 H3（首尾帧驱动）。
