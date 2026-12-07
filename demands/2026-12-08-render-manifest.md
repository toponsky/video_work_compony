# 渲染清单 · 搞笑系列《今天又没做到》第一批（5 集）

> 产品部 2026-12-07 需求单的**渲染执行清单**。设计侧（spec）已定稿；静帧/成片交生产会话渲染。
> 引擎：**tela**，25 步，首尾帧驱动；GPU 互斥走 `scripts/gpu_gate.py`（**不许绕过、不许清别人队列**）。
> 片头 1.2s「今天又没做到」+ 左下角「AI 生成」；1080×1920。

## 通用步骤（每集一样）

```bash
# 1) 静帧（首帧 + 尾帧，864×1536；可用 ComfyUI qwen_compose，会自动抢 comfy 锁）
python3 scripts/qwen_compose.py --scene assets/scenes/comedy-living.png \
  --char assets/characters/comedy-lead.png --prompt "<compose.prompt>" \
  --out content/output/<slug>/stills/s01.png --seed <seed> --w 864 --h 1536
python3 scripts/qwen_compose.py --scene assets/scenes/comedy-living.png \
  --char assets/characters/comedy-lead.png --prompt "<end_prompt>" \
  --out content/output/<slug>/stills/s01_end.png --seed <seed+500> --w 864 --h 1536
# s02 同理：s02.png / s02_end.png

# 2) G0 静帧预审（看过再签，静帧改了必须重签）
python3 scripts/still_gate.py --dir content/output/<slug>/stills --sign 开发部

# 3) 出片（首尾帧驱动 + 自动拼）
python3 scripts/tela_shot.py --spec content/2026-12-08/<slug>.json --steps 25 --concat --wait-lock 3600

# 4) 收尾：片头 + AI 标识 + 裁到验收时长
ffmpeg -v error -y -i content/output/<slug>/final-tela.mp4 -t <时长> \
  -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,\
drawtext=fontfile=/System/Library/Fonts/Supplemental/Songti.ttc:text='今天又没做到':fontcolor=white:fontsize=88:\
borderw=6:bordercolor=black@0.8:x=(w-text_w)/2:y=250:enable='lt(t,1.2)',\
drawtext=fontfile=/System/Library/Fonts/Supplemental/Songti.ttc:text='AI 生成':fontcolor=white@0.6:\
fontsize=30:x=48:y=h-90" -c:v libx264 -crf 20 -pix_fmt yuv420p \
  -c:a aac -b:a 192k -movflags +faststart content/output/<slug>/final.mp4
```

**静帧自检四条**：单人在场 / 无第二人 / 无品牌与文字 / 屏幕与秤面无数字。

---

## 1 · `20261208-c01b-diet-short`《减肥第一天·15秒版》（A/B）

- **spec**：`content/2026-12-08/20261208-c01b-diet-short.json`（2 镜 × 7.8s）
- **台词**：「第一天，先称称？」/「就一口…拖鞋也算重量，那再来一口。」
- **静帧**：
  - s01（首）：站秤上、竖食指、秤屏过曝 —— **已有** `stills/s01.png`（11:16）
  - s01_end（尾）：站姿转身回看、手叉腰 —— **已有**（11:47，站姿、无弯腰、秤屏无数字）
  - s02（首）：**膝盖以上、秤彻底出画**、夹生菜到嘴边 —— **待出**
  - s02_end（尾）：膝盖以上、腮鼓、掌心对外“不算” —— **待出**
- **出片**：`tela_shot --shots 1,2`（s01 已出可 `--keep` 复用）
- **验收**：15±1 秒（目标 15.9）、2 镜各 ≥6 秒、whisper 与台词一致、单人无文字、motion 对白档 ≥1.0
- **目标槽位**：12-08 **09:00**（与已发的 41 秒版做 A/B 对照）
- **备注**：小坑 —— s02 曾因画面里有秤（数字 20.1）判不合格，已改膝盖以上景别；**出静帧后务必确认秤不在画内**。

## 2 · `20261208-c02b-weekend`《周末计划》

- **spec**：`content/2026-12-08/20261208-c02b-weekend.json`（2 镜 × 7.8s = 15.6s）
- **台词**：「爬山，逛街，看电影？」/「算了，明天再去吧。」
- **静帧**：s01 / s01_end / s02 / s02_end（4 张，全部待出）
- **验收**：15–22 秒、whisper 一致、单人无文字、motion ≥1.0
- **目标槽位**：12-08 **12:30**

## 3 · `20261208-c03b-midnight`《半夜偷吃》

- **spec**：`content/2026-12-08/20261208-c03b-midnight.json`（7.8 + 8.4 = 16.2s）
- **台词**：「半夜了，就喝口水？」/「我在喝水，真的。」
- **静帧**：4 张待出；**冰箱内的食物不要出现包装文字/品牌**
- **目标槽位**：12-08 **18:00**

## 4 · `20261208-c04-run`《早起跑步》

- **spec**：`content/2026-12-08/20261208-c04-run.json`（7.8 + 8.4 = 16.2s）
- **台词**：「六点，跑五公里？」/「睡眠也是运动。」
- **静帧**：4 张待出；**闹钟屏不许出现可读数字**（数字只走台词）
- **目标槽位**：12-08 **21:00**

## 5 · `20261208-c05-milktea`《戒奶茶》

- **spec**：`content/2026-12-08/20261208-c05-milktea.json`（7.8 + 8.4 = 16.2s）
- **台词**：「从今天起，一杯都不喝？」/「第二杯才半价。」
- **静帧**：4 张待出；**记账 App 屏幕不许出现数字/文字**（用空白或虚化屏）
- **目标槽位**：12-08 备用（前四条占满则进 backup）

---

## 验收线（五集统一）

| 项 | 线 |
|---|---|
| 时长 | 15–22 秒；A/B 那条 **15±1** |
| 镜头 | 2 镜，单镜 ≥6 秒 |
| 口播 | whisper 与台词逐句一致（允许 1 字差） |
| 画面 | 单人在场、无第二人、无品牌/文字/可读数字 |
| motion | 对白档 ≥1.0（破功镜尽量 ≥4.0） |
| 交付四件 | spec / 静帧 / 成片 / 06-qc.md |


> ⚠️ 本文件对应**已作废的 v0 需求单**，最新清单见 `demands/2026-12-08-comedy-render-manifest.md`。
