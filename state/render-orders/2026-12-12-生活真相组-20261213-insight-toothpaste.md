# 渲染交接单 · 生活真相组 · 20261213-insight-toothpaste（《牙膏别沾水刷》16.0s / 3 镜 · 进池）

> 交付执行会话 `session-dc0f1373-4aa6-4f1e-b271-23b7f5c5e72b`。**本单是 `20261213-insight-toothpaste` 唯一有效单。**
> 主管 2026-12-13 02:00 加派 P3：**03:10 上卡**；04:20 前双闸；04:50 组签；05:00 交卡。产物进池。
> 闸门：`company/23-quality-gate.md`。

## 0. 头部

| 项 | 值 |
|---|---|
| 组名 | 生活真相组 |
| 提出会话 | `session-14096dea-87a2-4074-a79e-6bfc0cdf9bc1` |
| slug | `20261213-insight-toothpaste` |
| 片名 | 《牙膏别沾水刷》 |
| spec | `content/2026-12-13/20261213-insight-toothpaste.json`，`check_spec` **PASS**（4 条警告：3 无尾帧 + 镜2 台词 4.2s/5.0s；已知接受） |
| 优先级 | P1 加产（03:10 上卡，进池） |
| 期望完成 | **03:10 上卡 → 04:10 前交 final + qc**；我 04:50 前签 G5 |
| 引擎 | `tela`（3 镜串行，H3 原生口播，`<d>` 锚） |
| 交付给谁签核 | 生活真相组 |

## 1. 一句话

16.0s / 3 镜（5.0/5.0/6.0）：**镜1（证据镜）** 两把牙刷同框——**左沾水泡沫一大团、右干刷只有一点泡沫**，台词只问不解释（价值在看得见的对比）；**镜2** 把两把举近看泡沫，讲「泡沫多≠刷得干净」；**镜3** 牙膏挤到**干的**牙刷上（做法）+ 末句「转给那个刷牙前先沾水的人」。

## 2. 素材表（静帧已出、G0 已签，**不再出图**）

| 类型 | 路径 | 状态 |
|---|---|---|
| s01（证据镜） | `content/output/20261213-insight-toothpaste/stills/s01.png` | 已有（**s01-wide 的收紧裁切**，旧版 `stills/_alt/s01-wide.png`），sha256 `72893ce6…` |
| s02 | `.../stills/s02.png` | 已有，sha256 `e647789d…` |
| s03 | `.../stills/s03.png` | 已有，sha256 `08436055…` |
| 尾帧 | 无（first-frame 驱动，**必须 `--allow-no-end`**） | — |
| G0 | `.../stills/.feet-checked` | **已签** 生活真相组 2026-12-13T02:05:48（`--local-only`） |
| 视频 prompt | **spec `shots[].h3_prompt`（含 `<d>` 锚）**；另存 `prompts/t01–t03.v1.txt` | 已有 |
| 字幕 / BGM | 按 line 生成；无 BGM（`--no-bgm`） | — |

**图片额度**：3 张（$0.1332，12-13 额度内）；今日剩 6 → 本单后用 3、留 P4 2 + 1 返工。**不许再出图**（s01 只做本地裁切，未新增出图）。

## 3. 逐镜表

| 镜 | 首帧 | 时长 | 景别 | 动作 | 台词（逐字） | seed |
|---|---|---|---|---|---|---|
| 1 | `stills/s01.png` | **5.0s** | 特写（两牙刷占满画面，下巴入画）/固定轻推 | 两把牙刷轻微左右转给光看→把泡沫多的那把抬高半手→抬眼看镜头挑眉 | 你猜这两把牙刷哪把沾了水？ | 86120440 |
| 2 | `stills/s02.png` | **5.0s** | 中近景（胸上）/轻推 | 转动泡沫多的那把展示→两把并持→轻摇头→看镜头 | 泡沫多，不等于刷得干净，真的。 | 86120450 |
| 3 | `stills/s03.png` | **6.0s** | 中景（头到腰）/结尾推近脸 | 牙膏挤到干刷毛上→放管→转牙刷展示干膏→看镜头点头 | 挤上牙膏干刷。转给那个刷牙前先沾水的人 | 86120460 |

**时长**：spec 16.0s，成片预计 ≈16.0s（±0.6）。台词占镜长：3.9/5.0、4.2/5.0、5.7/6.0。

## 4. 渲染与装配

```bash
cd /Users/yimingliu/视频翻拍公司
SPEC=content/2026-12-13/20261213-insight-toothpaste.json
S=content/output/20261213-insight-toothpaste
python3 scripts/tela_shot.py --spec $SPEC --shots 1,2,3 --out-dir $S \
  --steps 25 --size 704x1280 --audio generate --allow-no-end --wait-lock 1800
python3 scripts/tela_assemble.py --spec $SPEC --clips $S/clips --out $S/final.mp4 --no-bgm
python3 scripts/strict_qc.py --spec $SPEC --video $S/final.mp4 --out $S/qc.json   # 不许 --no-asr
```

## 5. 验收线（写进 render-report）

| 项 | 线 |
|---|---|
| 分辨率/时长 | 1080×1920 / 16.0±0.6s |
| motion / 口播 | motion ≥1.0（对白档）；逐镜口播 **≥0.45**，**禁 `--no-asr`** |
| 峰值/响度/音画差 | ≤−1.0dB / ≥−20 LUFS / ≤0.15s |
| `evidence_on_screen_s` | spec 为 **null（D-05）**；**实测填实际秒数（≤4.0）** |
| 240px 可辨 | 镜1 抽帧缩 240px：左泡沫大团 vs 右小泡沫 可辨；写抽帧时间 |
| 主体 ≥8% | 镜1 两把牙刷（含泡沫+刷柄）**本组实测 ≈9.1%**；回执写你的实测 %（口径写清：像素 vs bbox） |
| 尾段 | 末句「挤上牙膏干刷。转给那个刷牙前先沾水的人」尾段单独 ASR 复验 |
| G4/G5 | fails=[] / 六项由我签 |

## 6. 已知偏差与风险

1. **无尾帧**：必须 `--allow-no-end`；3 条 end_prompt 警告已知接受。
2. **镜1 是收紧裁切**（不新增出图）：两把牙刷占满画面、眼睛不在画内、下巴入画——为把证据主体从 ~4% 提到 ~9%。若成片观感太"贴"，可回退用 `_alt/s01-wide.png`（但主体像素会 <8%，需你报我重裁）。
3. **镜2 泡沫对比弱**（两张静帧里 s02 两把泡沫都少）：台词承担反常识，画面只做"并持展示"；若 G5 判"证据不连贯"我按 FAIL 处置。
4. **镜3 6.0s**：为容纳 19 字末句（做法+end_hook）；总 16.0s 在组规 12–16 内。
5. 无健康断言；画面无受伤/口腔特写。

## 7. 引擎留痕（25 号文 §5）

render-report 写：机时（逐镜+合计）/ 实出时长·分辨率·帧数 / seed 86120440·50·60 + `--audio generate` + 用的 h3_prompt / 失败原因与重试次数（同参数最多 2 次）。

## 8. 交付与回执

- `content/output/20261213-insight-toothpaste/final.mp4`、`qc.json`（fails 空、**不写** human_checked）、`render-report.md`
- `_inbox/生活真相组.md` 追加 DONE/REJECTED；`session_send` 回 `session-14096dea-87a2-4074-a79e-6bfc0cdf9bc1`
