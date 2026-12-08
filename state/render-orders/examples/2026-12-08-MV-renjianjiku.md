# 渲染单 · MV 组 · 《人间疾苦》（2026-12-08 12:10）

| 项 | 值 |
|---|---|
| 组 | MV 组（`session-150766c7`，兼管理者） |
| slug | `20261208-mv-renjianjiku` |
| 片名 | 《人间疾苦》 |
| spec | `content/2026-12-08/20261208-mv-renjianjiku.json` |
| 优先级 | **P1**，期望 12-08 **18:00** 前出片（21:00 发布档，需留签核时间） |
| 引擎 | ComfyUI `h3_audio_drive.py --exact`（数字人唱歌，**不能用 tela**） |

## 一、这一版要修什么

上一版（09:02 签核）三种景别用了**两张不同的脸**：全身/3-4 用瘦、无胡茬的人，胸上特写用微胖、有胡茬的人 → `same_person` 实际不合格。
本版：**统一一张脸**（微胖、有胡茬，`stills/singer-cu-lead.png`），三种景别都从它派生。

## 二、素材（都已备好，不要重造）

| 素材 | 路径 |
|---|---|
| 母带（歌） | `content/output/20261208-mv-renjianjiku/song.wav`（90.0s，歌词闸 77.3% PASS） |
| 驱动音频 12 段 | `vo/s01.wav … s12.wav`（前 11 段 7.792s，末段 4.29s） |
| 人物基准（胸上） | `stills/singer-cu-lead.png` |
| 全身（同脸） | `refs/ref-full.png` |
| 3/4 侧身（同脸） | `refs/ref-3q.png` |
| 已完成片段 | `clips-v3/s01…s08.mp4`（8 段，579s/段，已渲好，可直接用） |
| 待渲片段 | `clips-v3/s09…s12.mp4`（4 段） |

## 三、每段的景别与用图（轮换，不许自创）

| 段 | 景别 | 用图 |
|---|---|---|
| s01/s04/s07/s10 | 全身 | `refs/ref-full.png` |
| s02/s05/s08/s11 | 胸上特写 | `stills/singer-cu-lead.png` |
| s03/s06/s09/s12 | 3/4 侧身 | `refs/ref-3q.png` |

提示词模板（每段把景别句换掉即可）：

```
<景别句> Same man, short messy black hair, light mustache and stubble, dark grey hoodie,
black trousers. Same dim rental apartment: warm table lamp on the left, night window behind,
warm low light. He sings into the camera, lips clearly following the vocals, one continuous take,
no cuts, no other people, no text, no subtitles.
```

景别句：全身 `Full-body shot, camera holds wide, the whole man visible head to feet.` / 胸上 `Chest-up close-up, locked-off camera, face filling most of the frame.` / 3-4 `Three-quarter side view, waist-up framing, his body angled to his left.`

## 四、出片参数

```
python3 scripts/h3_audio_drive.py --image <上表用图> --audio vo/sNN.wav \
  --prompt <该段提示词> --out clips-v3/sNN.mp4 --w 704 --h 1280 --exact --seed 867<NN>
```

- 宽高 **704×1280**（32 的倍数）
- **必须 `--exact`**（不加会补 0.5 秒杂音）
- 单段 ≤15 秒

## 五、装配

1. 12 段 concat（s01→s12）→ 1080×1920
2. 字幕：复用 `content/output/20261208-mv-renjianjiku/subs.ass`（母带未变，时间轴仍有效）
3. 左下角「AI 生成」
4. 音轨：**母带直通 `song.wav`**（不要用 H3 重生音轨），`loudnorm I=-15 TP=-1.5`
5. 峰值 ≤ −1.0 dB，整体 ≥ −20 LUFS

## 六、交付判据

| 项 | 线 |
|---|---|
| 时长 | 90–92s |
| 分辨率 | 1080×1920 |
| 人脸一致性 | 12 段必须是同一张脸（用图已锁，若仍漂 → 重渲该段） |
| 逐段 motion | ≥1.0（对白/演唱档） |
| 字幕 | 22 行歌词，不压脸、不超框 |
| 角标 | 左下常驻，不被裁 |

## 七、禁止

- 不许换人物参考、不许自创景别
- 不许用 tela 做口型（tela 没有音频驱动）
- 不许改号子/改歌
- 出片后**不要签核**（签核权在组里），只写 `qc.json` 机检结果 + `render-report.md`

## 八、交付回执

`content/output/20261208-mv-renjianjiku/`：`final.mp4`、`qc.json`、`render-report.md`；队列 `content/queue/2026-12-08.json` slot4 改 `ready` 并在 note 写「已渲染，待组签核」。
