# 渲染单 · 跳舞组 · 《它跳得够妖娆》take2（2026-12-08 12:10）

| 项 | 值 |
|---|---|
| 组 | 跳舞组（`session-8886e5cf`） |
| slug | `20261208-dance-rabbit-15s-take2` |
| 片名 | 《它跳得够妖娆》take2 |
| spec | `content/2026-12-08/20261208-dance-rabbit-15s-take2.json`（1 镜 × 14.9 秒） |
| 优先级 | **P2**，期望 12-08 **20:00** 前（12-09 用） |
| 引擎 | **tela**（首尾帧驱动，25 步） |

## 一、这一版要什么

现有 15.5 秒版（3 镜 × 5 秒，12:30 档 ready）Owner 已认可形象。take2 是**一镜 14.9 秒**版本，用同一套资产，动作更连贯。

## 二、素材（都在）

| 素材 | 路径 |
|---|---|
| 兔子卡 | `assets/characters/dance-rabbit.png`（3D 毛绒、奶白、一只耳歪） |
| 夜广场 + 烟花 | `assets/scenes/dance-plaza.png` |
| 静帧 | 需合成：`qwen_compose.py --scene assets/scenes/dance-plaza.png --char assets/characters/dance-rabbit.png`，兔子约画面高 1/4 |
| 音轨 | **参考片原音轨** `research/refs/20261207-rednote-6a90e467.mp4`（先 `volume=-1.5dB`） |
| 文案字幕 | 「我跳得够妖娆吧」，宋体描边，压在画面上方 |

## 三、出片参数

```
python3 scripts/tela_shot.py --spec content/2026-12-08/20261208-dance-rabbit-15s-take2.json \
  --steps 25 --out-dir content/output/20261208-dance-rabbit-15s-take2
```

- 兔子**不说话**（`native_audio=false`，台词为空），音轨用参考片原声
- 装配：字幕只烧文案那一行 + 左下「AI 生成」

## 四、交付判据

| 项 | 线 |
|---|---|
| 时长 | 14.5–15.5s |
| 分辨率 | 1080×1920 |
| 人脸/形象 | 兔子三处（头/身/脚）不崩、耳朵不消失 |
| 背景 | 夜广场 + 烟花，不许变白天、不许出现人 |
| 动作 | 要有卡点动作，不许站桩 |

## 五、禁止

- 不许换兔子卡、不许换场景
- 不许让 H3 说话（会出声、串台词）
- 出片后**不要签核**，交回跳舞组签

## 六、回执

`content/output/20261208-dance-rabbit-15s-take2/`：`final.mp4`、`qc.json`、`render-report.md`。
