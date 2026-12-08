# 渲染单 · 搞笑组 · 《不答应我就跳》v3（2026-12-08 12:10）

| 项 | 值 |
|---|---|
| 组 | 搞笑组（`session-66cfea1c`） |
| slug | `20261208-c07-cliff-jia-v3` |
| 片名 | 《不答应我就跳》v3 |
| spec | `content/2026-12-08/20261208-c07-cliff-jia-v3.json`（3 镜 × 5 秒） |
| 优先级 | **P2**，期望 12-08 20:00 前（12-09 09:00 档用，不卡今晚） |
| 引擎 | **tela**（首尾帧驱动，25 步） |

## 一、这一版为什么重做

Owner 08:20 判 v2 不合格，三条：

1. **要全身 + 运镜**（v2 是近景特写、机位不动）
2. **男主声音没有苦情搞笑感**（要显摆又怂的音色）
3. **第 2 秒声画不对位**

→ v3 已按此改：3 镜 × 5 秒、全身景、slow dolly in、男主先出镜、S2 贱音色。

## 二、素材

| 素材 | 路径 | 状态 |
|---|---|---|
| 山崖场景 | `assets/scenes/comedy-cliff.png` | 已有（黄昏空镜） |
| 骑马男卡 | `assets/characters/drama-horseman.png` | 已有（**微胖、发际线后移、黑西装偏紧**，苦情喜感版） |
| 女主卡 | `assets/characters/comedy-lead.png` | 已有 |
| 静帧 | `content/output/20261208-c07-cliff-jia-v3/stills/` | **需执行会话合成**：`qwen_compose.py --scene comedy-cliff --char <对应卡>`，每镜首帧 + 尾帧 |
| BGM | 由执行会话生成：`make_bgm.py --tags "tense strings turning comic, playful pizzicato, comedic timing, no drums" --seconds 16 --bpm 110` | 待生成 |

## 三、每镜

| 镜 | 景别/动作 | 配音 | 时长 |
|---|---|---|---|
| 1 | 全身，男主骑马在崖沿，slow dolly in，喊话 | 男（S2，显摆又怂） | 5s |
| 2 | 全身，女含泪说一个字 | 女（S1，哽咽） | 5s |
| 3 | 全身，马前蹄踏空、连人带马跃出崖沿 | 男（S2，破音） | 5s |

## 四、出片参数

```
python3 scripts/tela_shot.py --spec content/2026-12-08/20261208-c07-cliff-jia-v3.json \
  --steps 25 --out-dir content/output/20261208-c07-cliff-jia-v3
```

- 首尾帧驱动；静帧先 `still_gate.py --dir ... --sign <组>`（**这一步由搞笑组签**，不是执行会话）
- 装配：`tela_assemble.py --no-subs --no-hook --bgm <bgm.wav>`（**无字幕、无钩子**，只留左下「AI 生成」）

## 五、交付判据

| 项 | 线 |
|---|---|
| 时长 | 15–16s |
| 分辨率 | 1080×1920 |
| 峰值 / 响度 | ≤ −1.0 dB / ≥ −20 LUFS |
| 声画对位 | 台词落在人物开口的 ±0.2s 内 |
| 背景 | 三镜同一片崖、同一光位 |
| 人脸 | 男/女各自跨镜不变 |

## 六、禁止

- 不许加字幕、不许加钩子
- 不许把马跃崖拍成「马把人甩下来」（Owner 明确：人骑着马一起跳）
- 不许用 v2 的静帧（那版是特写）
- 出片后**不要签核**，只写 `qc.json` + `render-report.md`

## 七、回执

`content/output/20261208-c07-cliff-jia-v3/`：`final.mp4`、`qc.json`、`render-report.md`；队列 12-09 的 09:00 槽待填（**本单不写 12-08 队列**）。
