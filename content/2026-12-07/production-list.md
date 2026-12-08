# 2026-12-07 生产清单（Owner 2026-12-06 22:53 定）

> 混量口径（Owner 2026-12-06 23:00 修订）：**搞笑（主，1–2 条）+ 生活小妙招 ×1 + 歌曲 ×1**；生活小妙招每天**只发 1 条**，另一条做**候补**；**GPU 一空，接着做搞笑**。
> 依据：`D-20261206-08`（视频号主打搞笑 30–90s）、`D-20261206-09`（MV 每天 1 条）、`state/policy.yaml` 2026-12-06T22:34。
> 执行：今晚 23:30 生产批。发布：09:00 / 12:30 / 18:00 / 21:00 定时任务。

## 一、四条正片

| 槽 | 类型 | 选题 | 素材现状 | 规格 | 验收 |
|---|---|---|---|---|---|
| **1 · 09:00** | 歌曲（MV） | 《周一不想上班》hook「闹钟别太响」104bpm 男声 | 歌已有 `projects/20261207-song2-zhouyi/song-v1.wav`；**先过 `mv_lyric_qc.py`**（≥70% / hook ≥0.80 / 无填充段） | 6 镜 × 约 12 秒，拼 ~75 秒；宋体描边字幕、AI 标识；画面人物/场景固定一套，不许混舞台与天台 | 歌词闸 PASS；六镜同一人同一场景；peak ≤ −1 dB |
| **2 · 12:30** | **搞笑（主方向）** | 《减肥第一天》 | 锚点已有 `projects/20261206-comedy-diet/anchors/s1–s4.png` | **30–45 秒**（8–10 镜 × 4 秒，不是 16 秒版） | 12:30 档**不许空**（`next-plan` #1 的 P0）；motion ≥4.0；抽帧同一人 |
| **3 · 18:00** | 生活小妙招（当天唯一一条） | 鸡蛋别放冰箱门上 | spec 就绪 `content/2026-12-07/n-i10-egg.json` | 15 秒，`host-a` + `insight-kitchen`，H3 原生出声 | **第 2 镜对照「缩略图可辨」**（主体占画面 ≥8%，见 next-plan #3）；5→8 秒掉幅 ≤6pp |
| **4 · 21:00** | **搞笑第二条**（主方向加量） | pulse 搞笑榜 / 现成爆款翻拍 | 与 slot2 同一套搞笑资产与口径 | 30–45 秒 | 12:30 那条之外的第二条；出不来则该槽留空并在 08:00 前告警 |

**候补（不占发布槽）**：生活小妙招 B「香蕉别塞冰箱」`content/2026-12-07/n-i11-banana.json`
- 照常生产、照常过闸，**只进 `backup`，当天不发**；哪条生活真相出闸不过，就把它顶上。

## 二、GPU 空闲就接着做

**搞笑第三条**（选题从 pulse 搞笑榜 + 现成爆款翻拍），做完进 `backup` 补位；**不许让卡空转**（12-06 的教训：搞笑 0 条、12:30 空档、全天 789 播放十天最低）。

## 三、今晚必须避开的坑

1. **不要重发 mv04**——《工资到账那天》12-06 21:55 已发，不许再进 12-07 队列（next-plan #2）。
2. **不要出连载/婆媳/房产证**（线已删）；出现「婆婆/儿媳/小叔子/娘家/彩礼」直接被 `check_spec.py` 拦。
3. **生活小妙招每天只发 1 条**（Owner 23:00 确认），第二条做候补——与 `policy.yaml` 的「辅助线」口径一致，不要再往队列里塞两条。
4. 队列 `content/queue/2026-12-07.json` 现在是**空的**（22:30 骨架，0 条），由今晚生产填；空槽到点不报错（`daily_publish` 只打 NO_ITEM），所以**每条出片必须落队列**。

---

# 12-07 夜间加做（Owner 定，交给 23:30 夜间生产班）

## 必做一条：《不答应我就跳》（谐音梗翻拍）

- **依据**：Owner 2026-12-07 17:xx 指定翻拍一条小红书爆款（原片存档 `research/refs/20261207-rednote-6b14.mp4`，13.2 秒）
- **梗**：男骑白马崖边求婚「不答应，我今天就冲下去」→ 女含泪说一个字「嫁」→ **马听成骑口令「驾」，直接冲下崖**
- **spec 已写好并过闸**：`content/2026-12-08/20261208-c07-cliff-jia.json`
  - 2 镜：镜1 女含泪特写 **10 秒**（男只出画外音）；镜2 男骑马、马跃出崖沿 **5 秒**
  - 首尾帧驱动；三套提示词分开；`check_spec` PASS（含谐音梗例外 `reveal_kind=homophone`）
- **Owner 的硬要求**：
  1. 马**前蹄腾空、跃出崖沿就切黑**，不拍坠落过程
  2. **不要任何字幕**（不烧台词、不烧钩子），只保留左下角「AI 生成」
  3. 男主：**黑西装 + 白马**；女主用 `comedy-lead`
  4. 成片 **15 秒**（10 + 5）
  5. 不要片头钩子字幕
- **还缺的资产**（夜间生产第一件事）：
  - `assets/scenes/comedy-cliff.png`（黄昏山崖草地）
  - `assets/characters/drama-horseman.png`（黑西装男，全身边）
- **出片**：`tela_shot.py --shots 1,2 --steps 25`；装配用
  `tela_assemble.py --no-subs --no-hook --bgm <bgm.wav>`（BGM 走 `make_bgm.py`，悬疑转滑稽）
- **音效**：马嘶/马蹄由 H3 的 `overall_soundscape` 出；风声、破空声用 `assets/sfx/sfx-kit/`
- **落位**：出完进 `content/queue/2026-12-08.json` 的 21:00（若 41 秒版占着，就进 backup）

## 口径提醒（今晚全部照这个，不许用旧写法）

- H3 单镜 **5–15 秒**，30 秒的片子最多 3 镜，**不许 5 秒碎片**（`check_spec` 会直接 FAIL）
- 视频一律 **tela**；ComfyUI 只做静帧和 MV 口型
- 喜剧线资产只用 `assets/scenes/comedy-*` + `comedy-lead`，**不许碰婆媳旧资产**
- 成片必须有 **BGM + 音效**（`tela_assemble` 不给 `--bgm` 会直接报错）
- 出片前 `still_gate.py --sign`；出片后 whisper 逐字对

---

# 22:55 追加（生产会话 session-150766c7 接手确认）

## 《不答应我就跳》（c07-cliff-jia）—— 已备齐，只差渲染

Owner 2026-12-07 22:50：不现在跑，放进今晚生产流程。

**已完成的部分（不用重做）**：
- spec：`content/2026-12-08/20261208-c07-cliff-jia.json`，2 镜（10s + 5s），`check_spec` PASS（谐音梗放行）
- 三套提示词都在 spec 里；**每镜已补 `h3_prompt`**（官方三字段：时间锚/(S1)(S2)/画外音/语速）
- 资产：`assets/scenes/comedy-cliff.png`（黄昏山崖空镜）、`assets/characters/drama-horseman.png`（**苦情喜感版：微胖、发际线后移、黑西装偏紧、额头有汗**，不是帅哥）
- 静帧 4 张已出、已过 G0 并 `--sign 开发部`：`content/output/20261208-c07-cliff-jia/stills/`
  - s02_end = **人还骑在鞍上、马前蹄踏空、连人带马跃出崖沿**（Owner 22:40 明确要求，不要「马把人甩下来」）

**今晚要做的**：
1. 渲染：`python3 scripts/tela_shot.py --spec content/2026-12-08/20261208-c07-cliff-jia.json --shots 1,2 --steps 25 --out-dir content/output/20261208-c07-cliff-jia`
2. BGM：`make_bgm.py --tags "tense strings turning comic, playful pizzicato, comedic timing, no drums" --seconds 16 --bpm 110`
3. 装配：`python3 scripts/tela_assemble.py --spec ... --clips ... --no-subs --no-hook --bgm <bgm> --out content/output/20261208-c07-cliff-jia/final.mp4`
   （Owner 硬要求：**不要任何字幕、不要钩子**，只留左下角「AI 生成」）
4. 出完进 `content/queue/2026-12-08.json` 的 21:00（现在四条已全部 rejected/清空，21:00 是空的）

**验收**：成片 15 秒（10+5）；whisper 逐字对（镜1 是画外男声 + 她一个「嫁」字）；马跃出崖沿即切黑，不拍坠落。

---

# 23:05 追加 · 《它跳得够妖娆》5 秒样片 A/B（Owner 2026-12-07 23:04 同意）

> 依据：`demands/2026-12-08-ai-animal-dance.md`（需求单）+ `demands/2026-12-08-ai-animal-dance-plan.md`（SCAIL 方案）
> Owner 追加口径：**背景改夜间繁华都市广场、没有人、加烟花**；兔子卡已选 B。

## 已备好的资产（不用重出）

| 项 | 路径 | 说明 |
|---|---|---|
| 兔子主卡 | `assets/characters/dance-rabbit.png` | 3D 毛绒 chibi、奶白 + 浅粉耳内、一只耳朵歪（B 卡 _1） |
| 夜广场（带烟花） | `assets/scenes/dance-plaza.png` | 夜景、空场、没有人、天上烟花、湿地反光 |
| 兔子在广场（合成样张） | `assets/candidates/2026-12-08/rabbit-on-plaza-v4.png` | 全身可见、高度约画面 2/5，可再缩 |
| 参考片 | `research/refs/20261207-rednote-6a90e467.mp4` | 16.81s / 720×960 / 25fps，原音轨复用（版权 Owner 承接），peak 0.0 先降 1.5dB |

## 今晚要做的两条 5 秒样片（A/B 对照）

### A · SCAIL 动作迁移（预期胜出）

1. 参考片预处理：裁掉顶部 12%（黄字幕）、25fps→16fps、取 **81 帧**（5.06s）
2. 跑 `Scail2+V1 视频 动作和人物 迁移.json`：驱动 = 参考片，主体 = `dance-rabbit.png`
3. **抠像换背景**：SAM3 出兔子 mask → 合成到 `dance-plaza.png` 的夜广场（比例按 `rabbit-on-plaza-v4.png`）
4. 音轨：参考片原音轨 mux 回来，先 `volume=-1.5dB`
5. 出片：`content/output/20261208-dance-rabbit-5s-scail/final.mp4`

### B · H3 首尾帧（对照，验证「编舞」缺陷）

1. 首帧 = `rabbit-on-plaza-v4.png`
2. 尾帧 = 同一广场、兔子换一个扭胯姿势（用 qwen_compose 出，只改姿态）
3. `tela_shot.py --steps 25`，5 秒（119 帧）
4. 提示词写「烟花持续爆开、广场空旷、兔子自己扭动」；音轨同样用参考片原音轨
5. 出片：`content/output/20261208-dance-rabbit-5s-h3/final.mp4`

## 验收（只判两件事，按需求单）

- **动作像不像**：A 应该和参考片节拍一致；B 大概率对不上（这就是要对照的原因）
- **形象崩不崩**：兔子比例、耳朵、脚是否稳定；背景是否乱跳

两条都出后并排给 Owner 看，选一条再谈 15 秒正片。

## 注意

- 这是**样片**，不进 12-08 发布队列
- 12-08 队列当前四条全部 rejected（Owner 22:05 判三条题材不行、瑜伽停做），09:00/12:30/18:00/21:00 全空——**今晚生产完记得重新排**

---

# 23:10 追加 · 今晚总排期（Owner 2026-12-07 23:09 定）

**今晚三条都要做完，明早 12-08 就发这三条。**

| 顺序 | 任务 | 预计机时 | 交付位置 |
|---|---|---|---|
| 1 | 《不答应我就跳》（cliff-jia）2 镜 | 约 25 分钟（10s+5s 渲染 + 装配） | `content/output/20261208-c07-cliff-jia/final.mp4` |
| 2 | 《它跳得够妖娆》5 秒样片 A/B（SCAIL + H3 对照） | 约 25 分钟 | `content/output/20261208-dance-rabbit-5s-scail/` 与 `...-h3/` |
| 3 | 《人间疾苦》MV，剩余 11 段（第 1 段已完成） | 约 110 分钟（7.8 秒/段 ≈ 10 分钟） | `content/output/20261208-mv-renjianjiku/final.mp4` |

## MV 现状（别从零开始）

- 歌：`song-v2-s101.wav`（歌词闸 **77.3% PASS**），已拷成 `song.wav`
- 驱动音频 12 段已切好：`vo/s01.wav … s12.wav`（前 11 段 7.792s，末段 4.29s）
- 人物卡：`stills/singer-front_1.png`（疲惫中年男、灰卫衣，出租屋夜灯）
- **已完成 1 段**：`clips/s01.mp4`；剩 s02–s12
- 渲染命令（逐段，别并发）：
  ```
  for i in 02 03 04 05 06 07 08 09 10 11 12; do
    python3 scripts/h3_audio_drive.py --image content/output/20261208-mv-renjianjiku/stills/singer-front_1.png \
      --audio content/output/20261208-mv-renjianjiku/vo/s$i.wav \
      --prompt content/output/20261208-mv-renjianjiku/clips/p$i.txt \
      --out content/output/20261208-mv-renjianjiku/clips/s$i.mp4 --w 704 --h 1280 --exact
  done
  ```
- 装配：12 段 concat → 1080×1920 → **歌词字幕（按 `song-renjianjiku.json` 的歌词与真实时间轴）** → 左下「AI 生成」→ **母带直通**（用 song.wav 当音轨，不用 H3 重新生成的音轨）→ 峰值 ≤ −1 dB

## 12-08 发布队列（按 Owner 定）

| 槽 | 时间 | 片子 |
|---|---|---|
| 1 | 09:00 | 《不答应我就跳》 |
| 2 | 12:30 | 《它跳得够妖娆》 |
| 4 | 21:00 | 《人间疾苦》MV |

- 文件名出来后再把 `content/queue/2026-12-08.json` 的条目补成 `ready`（现在是空槽）
- **12-08 18:00 留空**

---

# 23:20 最终排期（Owner 定，23:30 班照这个执行）

**现在起不再占卡。以下全部交给 23:30 夜间生产。**

## 顺序（机时合计约 2.5–3 小时）

| # | 任务 | 机时 | 产出 |
|---|---|---|---|
| 1 | 《不答应我就跳》2 镜（10s + 5s） | ~25 min | `content/output/20261208-c07-cliff-jia/final.mp4` → 12-08 **09:00** |
| 2 | 《它跳得够妖娆》15 秒（3 镜 × 5 秒） | ~30 min | `content/output/20261208-dance-rabbit-15s/final.mp4` → 12-08 **12:30** |
| 3 | 《人间疾苦》MV 剩 11 段 | ~110 min | `content/output/20261208-mv-renjianjiku/final.mp4` → 12-08 **21:00** |

## 任务 1 ·《不答应我就跳》

spec/静帧/人物卡已备好（见 22:55 节）。只做：
```
python3 scripts/tela_shot.py --spec content/2026-12-08/20261208-c07-cliff-jia.json --shots 1,2 --steps 25 --out-dir content/output/20261208-c07-cliff-jia
python3 scripts/make_bgm.py --tags "tense strings turning comic, playful pizzicato, comedic timing, no drums" --seconds 16 --bpm 110 --out content/output/20261208-c07-cliff-jia/bgm.wav
python3 scripts/tela_assemble.py --spec content/2026-12-08/20261208-c07-cliff-jia.json --clips content/output/20261208-c07-cliff-jia/clips --bgm content/output/20261208-c07-cliff-jia/bgm.wav --no-subs --no-hook --out content/output/20261208-c07-cliff-jia/final.mp4
```
（Owner 硬要求：无字幕、无钩子、只留 AI 角标；马跃出崖沿即切黑）

## 任务 2 ·《它跳得够妖娆》——按 Owner 的 A 方案

**基准图**：`assets/candidates/2026-12-08/dance-base-owner.jpg`（Owner 提供的：白毛绒兔 + 夜广场 + 烟花，没有人）

**A 方案（Owner 选定）**：
1. 从基准图裁出兔子 → **缩到约画面高度 1/4**（现在是 2/5，太大）→ 贴回同一张广场背景，光位/烟花对齐
2. 用这张「兔子变小」的图作为 3 个镜头的统一基准（jump 到 pose 变化）
3. 3 镜 × 5 秒，tela 首尾帧驱动；音轨**用参考片原音轨**（`research/refs/20261207-rednote-6a90e467.mp4`，先 `volume=-1.5dB`）
4. 文案字幕：**「我跳得够妖娆吧」**（宋体描边，压在画面上方，仿参考片位置）
5. spec 已过闸：`content/2026-12-08/20261208-dance-rabbit-15s.json`（dance 线专用闸，3 镜 × 5 秒）
6. 注意：`native_audio=false`、`line` 为空，**不要让 H3 说话**

## 任务 3 ·《人间疾苦》MV（剩 11 段）

见 23:10 节的命令（s02–s12 逐段跑），装配用**母带直通**，峰值 ≤ −1 dB。

## 收尾（必做）

1. 三条 `final.mp4` 出来后，把 `content/queue/2026-12-08.json` 的三个槽填成 `ready`（现在 slots 只有 reserved，items 为空）
2. `python3 scripts/daily_publish.py --precheck --queue content/queue/2026-12-08.json`
3. 每条跑 `whisper` 核对（cliff 有台词、dance 无台词、MV 是歌词）

---

# 23:30 · 严格审查规则（Owner 定：不合格、不合理就重新做）

**每条成片出来，先过 `scripts/strict_qc.py`，FAIL 就重做，不许带病进队列。**

```bash
python3 scripts/strict_qc.py --spec <spec.json> --video content/output/<slug>/final.mp4 \
    --out content/output/<slug>/qc.json
```

机检项（脚本写死）：

| 项 | 判据 | 不过怎么办 |
|---|---|---|
| 分辨率 | 1080×1920 | 重装配 |
| 时长 | = spec 镜长之和 ±0.6s，且 5–120s | 查切段/裁尾 |
| 峰值 | ≤ −1.0 dB | 重混音 |
| 音轨 | 不能近静音（mean > −45dB） | 查音轨映射 |
| 整体响度 | ≥ −20 LUFS | 重混音（目标 −15） |
| 动作 | motion ≥ 1.0（下限） | 换首尾帧/加动作重出 |
| 口播 | 有台词的，whisper 逐句相似度 ≥0.45 | 重写 h3_prompt 时间锚，重出 |

**人眼必看（脚本管不了，出片人负责）**：脚本会输出 `<video>-frames.png` 拼图，逐项看

1. **同一个人**（脸/体型不许在镜头间变）
2. **背景不变**（房间/广场/光位不许跳）
3. **道具数量守恒**（2 个外卖盒不许变 3 个）
4. **有没有笑点**：说不出「这里为什么好笑」，就是没有 → 重做
5. **字幕不压脸、不超框**
6. **AI 生成角标**在左下、不被裁掉

**重做上限**：同一条片最多重做 3 次；3 次仍不过 → 停手，写清卡在哪一项，报 Owner，**不许硬发**。

---

# 12-08 10:20 追加 · 《不答应我就跳》v3（Owner 判 v2 不合格后重做）

**Owner 判定（12-08 08:20）**：v2 三个问题——①女主是近景静态、无运镜 ②男主声音没有苦情搞笑 ③第 2 秒男主说话但画面停在女主静态帧（声画不对位）。

**v3 已做到哪一步**：

| 项 | 状态 |
|---|---|
| spec | `content/2026-12-08/20261208-c07-cliff-jia-v3.json`，**3 镜 × 5 秒**，`check_spec` PASS |
| 三种提示词 | 分开写；每镜都有 `h3_prompt`（官方三字段 + 时间锚 + (S1)(S2) + 声线写死） |
| 静帧 6 张 | `content/output/20261208-c07-cliff-jia-v3/stills/`，**已过 G0 并 `--sign 开发部`** |
| 渲染 | ❌ **没跑成**：12-08 10:00–10:20 卡被另一会话（`/tmp/run_tela_locked.py`）长期占用，tela 等待超时放弃 |

**今晚要做的（一条命令）**：

```bash
python3 scripts/tela_shot.py --spec content/2026-12-08/20261208-c07-cliff-jia-v3.json \
  --shots 1,2,3 --steps 25 --out-dir content/output/20261208-c07-cliff-jia-v3
python3 scripts/make_bgm.py --tags "tense strings turning comic, playful pizzicato, comedic timing, no drums" \
  --seconds 16 --bpm 110 --out content/output/20261208-c07-cliff-jia-v3/bgm.wav
python3 scripts/tela_assemble.py --spec content/2026-12-08/20261208-c07-cliff-jia-v3.json \
  --clips content/output/20261208-c07-cliff-jia-v3/clips \
  --bgm content/output/20261208-c07-cliff-jia-v3/bgm.wav --no-subs --no-hook \
  --out content/output/20261208-c07-cliff-jia-v3/final.mp4
python3 scripts/strict_qc.py --spec content/2026-12-08/20261208-c07-cliff-jia-v3.json \
  --video content/output/20261208-c07-cliff-jia-v3/final.mp4 \
  --out content/output/20261208-c07-cliff-jia-v3/qc.json \
  --sign 开发部 --human-ok same_person,background,props,joke,subs,badge
```

**验收要点**：三镜都有运镜（dolly in / truck right / push in）；每镜人都在动；男主声线是「疲惫、可怜巴巴、带哭腔」；**没有一镜是静止帧 + 嘴型**。

**排位**：出完进 `content/queue/2026-12-09.json` 的 09:00（12-08 09:00 已放弃，空档）。
