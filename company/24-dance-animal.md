# 24 · 拟人动物舞（《它跳得够妖娆》）制作规章

> 立线：2026-12-07（鸣总 指定翻拍小红书爆款「小猪跳舞」格式）｜定稿：2026-12-08（鸣总 验收通过）
> 需求单：`demands/2026-12-08-ai-animal-dance.md`｜执行方案：`demands/2026-12-08-ai-animal-dance-plan.md`
> 质量流程按 `company/23-quality-gate.md` 的五道闸走；本文只写**这条线特有的规矩和坑**。
>
> **鸣总 2026-12-08 15:30 定（覆盖本文旧写法）**：
> ① **SCAIL 动作迁移不做**，以 H3 单镜 + 运镜为准
> ② **一天一条**
> ③ 文案句式固定 **「我 X 得够 Y 吧」**
> ④ 音轨用**流行的 DJ 曲**（版权风险 鸣总 承担，不必再绑定那一条参考片）
> ⑤ 时长允许 **10–20 秒浮动**（技术约束见 §3.1）
> ⑥ **表演要妩媚**（不是傻跳，见 §3.2）

---

## 1. 这一条线是什么

**萌系拟人动物 + 妖娆舞步 + 一本正经的自夸文案**，靠「外形可爱 × 动作嚣张 × 文案自夸」的反差出笑点。

- 不需要真人脸、不需要口型、不需要台词表演
- 音轨**复用参考片原声**（鸣总 承接版权，只限本格式）
- 成片 15 秒，竖屏 1080×1920

---

## 2. 资产（只许本线自己的）

| 项 | 路径 | 说明 |
|---|---|---|
| 角色卡 | `assets/characters/dance-rabbit.png` | 3D 毛绒 chibi 兔：奶白、浅粉耳内、一只耳歪、黑豆眼、粉鼻、**不穿衣服** |
| 场景 | `assets/scenes/dance-plaza.png` | **夜间**城市广场：高楼亮灯、湿地反光、天上烟花、**没有人** |
| 参考片（仅型式参考） | `research/refs/20261207-rednote-6a90e467.mp4` | 只作「动作/节奏」参考；**音轨不再从它取** |
| 音轨 | **流行 DJ 曲**（鸣总 指定，版权风险 鸣总 承担） | 取 10–20 秒段落，`loudnorm I=-15 TP=-1.5`；若源已削顶，先 `volume=-1.5dB` |

**禁止**：借 `comedy-*` / `insight-*` / `living-room-v2` 等别的线资产（`check_spec` 的 dance 分支会拦）。

---

## 3. 分镜规矩（最重要的一条）

### 3.1 优先「单镜 15 秒一镜到底」

**3 镜 × 5 秒是错误做法，会被 鸣总 判「卡顿、没办法看」。**

原因：H3 在一个 5 秒镜头里只够做一个姿态过渡（实测单镜 motion < 4.0，判「几乎不动」），三个切点把「缓慢过渡」切成三段 → 看起来是「停一下、动一下、停一下」。

**正确做法**：

| 项 | 规矩 |
|---|---|
| 镜数 | **10–15 秒 → 1 镜**（14.9s = 357 帧，H3 上限 14.875s）；**16–20 秒 → 2 镜**，且第二个切点必须落在音乐的**重拍**上（切点前后各 0.2 秒内不许有姿态突变，否则又变回「停一下」） |
| 首帧 | 一个静止姿态（如双手叉腰、挺胸），禁 then / walks / turns |
| 尾帧 | 同一机位同一构图，只改姿态（如单腿点地、手斜向下指） |
| 动作 | **写成一串连续动词**（bounce → throw arms → shimmy → twist hips → hop → kick → spin → body wave → stomp → pose），不是「A 姿态到 B 姿态」 |
| 运镜 | **必须写**（push-in / orbit / crane），并且写「camera never stops moving」 |

### 3.2 motion 硬线 4.0，不够就加运镜

- 动作/舞蹈线 **motion ≥ 4.0**（`company/23-quality-gate.md` G4）
- 跳不到 4.0 → **加运镜**，这是合法手段
- **禁止靠切镜的帧跳变凑分**（上一版 3.3 就是这么撑起来的，实际不能看）
- 实测：加「push-in + orbit」后同一条片子 **motion 3.3 → 7.8**

### 3.1.5 H3 不听运镜指令（2026-12-08 四版实测，最重要的一条）

**现象**：同一个「妩媚慢舞」动作，四版换了四种 camera 写法，**H3 每版都把主体拉近**，跟 prompt 无关。

| 版本 | camera 写法 | 实测 |
|---|---|---|
| v1 | `slow push-in then gentle orbit` | 6.5–9.5s 推成脸部大特写 |
| v2 | `very slight push-in`（复用静帧） | 反而 2.5–13s 推得更狠，耳朵切出画面 |
| v3 | 兔子缩到 45%（耳 y≈1000）+ `slow push-in` | 3s 起一路推近，6–10s 耳朵进文案带 |
| v4 | **`static … camera locked, no zoom, no push-in, no orbit`** | 兔子仍从 ~45% 长到 ~85%，文案压 4 秒 |

**结论**：H3 **不认运镜的「量」也不认「有无」**，只要动作里有「舞蹈/靠近」的语义，它就会把主体放大。

**所以规矩是**：

1. **不要靠 camera 指令控构图**——推近倍数不可控（实测约 2–4 倍）。
2. **按「主体会长大」设计静帧**：默认它会长 2–4 倍，静帧里主体的耳朵要在画面高度 **55% 以下**（1920 坐标 y ≥ 1050），且动作里写死 `never walks toward the camera, never grows in frame`。
3. **文案带 180–246 是硬区**：构图设计按「会长到 4 倍」算，压不到才算安全。
4. 想要可控推近，只能**后期 zoompan**，不要指望 H3。

### 3.2 表演要妩媚（鸣总 2026-12-08）

萌系外形 × **妩媚动作** × 一本正经的自夸，才是反差。**傻蹦乱跳不算妩媚，判不合格。**

动作写法里必须出现这类词（英文）：

| 要点 | 写法 |
|---|---|
| 胯 | `slow hip circles`, `hip sway side to side`, `push the hip out and hold` |
| 肩/上身 | `roll the shoulders`, `body wave`, `lean back with chin up` |
| 手 | `slow arm wave`, `hands glide along the body`, `one hand on the hip` |
| 眼神/头 | `glance over the shoulder`, `half-lidded eyes`, `tilt the head and smirk` |
| 节奏 | `slow and smooth rather than fast bouncing`（快=傻，慢=媚） |

**反面**：连续蹦跳、乱甩手、机械卡点 → 只是「动」，不「媚」。

### 3.3 三种提示词分开写

首帧 / 尾帧 / 动作三段分开，互不混写（见 `company/10-h3-prompt.md`）。

---

## 4. 出片流程（对应质量门的闸）

```bash
# G2 spec 闸
python3 scripts/check_spec.py content/<日期>/<slug>.json        # type=dance

# G3 静帧（首帧 + 尾帧）
python3 scripts/stills_from_spec.py --spec content/<日期>/<slug>.json --out-dir content/output/<slug>
python3 scripts/still_gate.py --dir content/output/<slug>/stills --sign 开发部

# 出片：1 镜，不带音频（音轨后面用参考片）
python3 scripts/tela_shot.py --spec ... --shots 1 --steps 25 --audio none --out-dir content/output/<slug>

# 装配：不要 BGM
python3 scripts/tela_assemble.py --spec ... --clips content/output/<slug>/clips --no-bgm --out content/output/<slug>/final-vo.mp4

# 换音轨（流行 DJ 曲；先降 1.5dB 再 loudnorm）
ffmpeg -v error -y -i <DJ曲.mp3> -t 14.875 -vn \
  -af "volume=-1.5dB,loudnorm=I=-15:TP=-1.5" -ar 48000 /tmp/dance_audio.m4a
ffmpeg -v error -y -i content/output/<slug>/final-vo.mp4 -i /tmp/dance_audio.m4a \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart \
  content/output/<slug>/final.mp4

# 烧文案（整片常驻，画面上方，不压兔子）
ffmpeg -v error -y -i content/output/<slug>/final.mp4 \
  -vf "drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='我跳得够妖娆吧':fontcolor=white:fontsize=54:bordercolor=black@0.85:borderw=4:x=(w-text_w)/2:y=180" \
  -c:v libx264 -crf 19 -preset medium -c:a copy content/output/<slug>/final-subs.mp4

# G4 + G5
python3 scripts/strict_qc.py --spec ... --video content/output/<slug>/final.mp4 --out content/output/<slug>/qc.json
# 看 final-frames.png 六项，然后 --sign 开发部 --human-ok same_person,background,props,joke,subs,badge
```

---

## 5. 本线 QC 记录（2026-12-08 验收通过那版）

**`20261208-dance-rabbit-15s-take2`**（单镜 15 秒版）

| 项 | 值 | 判定 |
|---|---|---|
| 分辨率 | 1080×1920 | PASS |
| 时长 | 14.88s（spec 14.9） | PASS |
| motion | **7.8** | PASS（≥4.0；对比 3 镜版 3.3） |
| 峰值 | −5.2 dB | PASS（≤−1） |
| 平均电平 | −15.1 dB | PASS |
| 响度 | −14.16 LUFS | PASS（≥−20，目标 −15） |
| fails | 空 | PASS |
| 人眼六项 | 同一兔子 / 背景不变 / 无道具数量问题 / 有笑点 / 文案不压兔子 / AI 角标在左下 | 开发部 2026-12-08T11:44:21 签核 |

**对比被否的 v1（`20261208-dance-rabbit-15s`）**：3 镜 × 5.17s，整片 motion 3.3（靠切镜跳变撑），单镜 t01/t02 < 4.0 判「几乎不动」→ 鸣总 判「卡顿、没办法看」。

---

## 6. 踩过的坑（本线专属，都真实发生过）

| # | 现象 | 根因 | 修法 |
|---|---|---|---|
| D1 | 舞看起来「停一下动一下」，基本没办法看 | 3 镜 × 5 秒，每镜只做一个姿态过渡 | **改单镜 15 秒**；动作写连续动词序列 |
| D2 | motion 3.3 却「过了」 | 整片分靠三个切点的帧跳变撑起来 | 看**单镜** motion；整片分不作数 |
| D3 | 动作不够妖娆 | 提示词只写了两个姿态 | 写连续动作 + 加运镜（push-in/orbit）；实测 3.3→7.8 |
| D4 | 兔子在图里太大，没有「渺小感」 | 合成时比例没定 | 兔子高度约画面 **1/4**；用 鸣总 认可的那张基准图 |
| D5 | 广场有人、白天 | 场景提示词没写死 | 写死「**夜晚**、**没有人**、湿地反光、烟花」 |
| D6 | 烟花抢戏 | 烟花太亮太满 | 烟花只在天上、不压主体；必要时降低亮度 |
| D7 | 参考片顶部黄字幕串进成片 | 参考片自带烧死字幕 | 若走 SCAIL 必须裁掉顶部 12%；纯参考音轨则无此问题 |
| D8 | 音轨一混就削顶 | 参考片 peak 0.0 已削顶 | 先 `volume=-1.5dB` 再 loudnorm |
| D9 | SCAIL 窗口对不上 | 25fps×5s=125 帧，窗口 81 帧（16fps） | 重采样到 16fps 取 81 帧 |
| D10 | 兔子偶尔背身 | 运镜 orbit 转到背后 | 短时间内可接受；**长时间背身要打回**（背身超过 2 秒 = 不合格） |

---

## 7. 已定的边界（鸣总 2026-12-08）

| 问题 | 结论 |
|---|---|
| SCAIL 动作迁移 | **不做**。以 H3 单镜 + 运镜为准 |
| 产出节奏 | **一天一条** |
| 文案句式 | 固定 **「我 X 得够 Y 吧」**（换动物换动作不换句式） |
| 音轨 | **流行的 DJ 曲**；版权风险 鸣总 承担，不再绑定参考片音轨 |
| 时长 | **10–20 秒浮动**；≤15 秒单镜，16–20 秒两镜且切点落重拍 |
| 表演基调 | **妩媚**（慢而顺，不是傻蹦） |

---

## 8. 变更记录

| 日期 | 谁 | 改了什么 |
|---|---|---|
| 2026-12-08 | 鸣总 验收 / 开发部执笔 | 建立本规章：单镜 15 秒优先、motion ≥4.0 不够加运镜、D1–D10 坑库、take2 的 QC 记录 |
| 2026-12-08 15:30 | 鸣总定 | 六条口径：SCAIL 不做、一天一条、句式「我 X 得够 Y 吧」、音轨用流行 DJ、时长 10–20 秒、表演要妩媚 |
| 2026-12-08 20:20 | 开发部（跳舞组） | 补 §3.1.5：H3 不听运镜指令（四版实测），按「主体会长 2–4 倍」设计静帧；可控推近只能后期做 |

---

## 三项改进硬门槛（2026-12-12 起，D-20261212-04 ①）

> 背景：舞蹈线 3 秒留存四连降（最新 v8 **39.3%** / 完播 **16.8%**，市场部 12-12 给数）。判停已撤销（鸣总「别把跳舞的砍了」），改为**恢复生产 + 强制改进**。

**每一集必须同时满足下列至少 2 项，缺 3 项即不许进队列：**

| # | 项 | 硬指标 | 怎么验 |
|---|---|---|---|
| ① | **画幅** | 主体占画面 **50–55%** | 抽首帧量主体边界框占比，±5% 内可接受；不许大特写糊满、不许小人站远 |
| ② | **大动作** | `motion_check` **≥4.0**（动作段口径，非对白档），或有肉眼可见位移/大幅肢体动作 | 机检 + 抽 3 帧比对姿态差异 |
| ③ | **前 3 秒钩子** | 第一拍（动物进入 + 第一个动作）**必须落在 3 秒内**；3 秒留存目标 **≥45%** | 抽 0–3 秒帧序列确认无慢起；留存以中台数据为准 |

**连判规则**：自 **v9（12-13 起）** 连续 3 集按上表判定；若连续 3 集 3 秒留存仍 **<45%** → 报鸣总定去留，**不许自己判停、也不许自己放宽**。

**留痕**：每集 `06-qc.md` 必须写明本次满足哪 2 项、第 3 项为何可以不做；只写「已改进」不算。
