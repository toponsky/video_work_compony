# 出片单 · 20261211-news-naturalisation（入籍政策 · B 路径）

> 申请（引擎申请制）：**SUBMITTED 2026-12-11 09:06 BST · 单号 NEWS-20261211-NAT-01**
> 送单人：新闻组（`session-507e1469`）→ 执行会话 `session-dc0f1373`
> 依据：`company/25-engine-access.md`；Owner 2026-12-11 09:04 令「卡空着，直接排」
> 时效：政策类 72h 例外（D-20261211-02），事件 **2026-12-09 10:52**，发布 2026-12-12 08:30（69.6h）

## 一、VoxCPM2 旁白（10 句，本地，¥0，优先）

| # | 台词 | ref | 输出 | 预期槽位 |
|---|---|---|---|---|
| m1a | 12 月 9 日，爱尔兰政府批准发布一项法案：入籍的门槛要改。 | 男 | `vo/m1a.wav` | 4.000 |
| m1b | 法案拟把一般申请人的可计算居住期，从 5 年提高到 8 年。 | 男 | `vo/m1b.wav` | 13.917 |
| f1a | 爱尔兰公民的配偶和民事伴侣，从 3 年提高到 5 年。 | 女 | `vo/f1a.wav` | 23.125 |
| f1b | 还拟增加语言能力和公民知识测试，以及自给自足、良好移民记录、无欠款要求；临时许可不计入居住期。 | 女 | `vo/f1b.wav` | 28.083 |
| p1 | 注意，这是法案，不是已经生效的新规。 | 女 | `vo/p1.wav` | 40.950 |
| p2 | 法案文本还没公布，还要经议会通过、总统签署。 | 女 | `vo/p2.wav` | 45.950 |
| p3 | 语言和公民知识的具体标准，由政府另行制定法规定。 | 男 | `vo/p3.wav` | 50.500 |
| p4 | 12 月 10 日，议会司法委员会发布报告，提出 21 项建议。 | 男 | `vo/p4.wav` | 55.500 |
| p5 | 其中包括给已在爱尔兰生活的人安排过渡。 | 男 | `vo/p5.wav` | 61.000 |
| m2 | 目前的规则没有变：5 年居住期仍然适用，直到新法生效。来源：司法部 12 月 9 日公告。 | 男 | `vo/m2.wav` | 65.833 |

ref：女 `assets/voices/news-anchor-f.wav`，男 `assets/voices/seed/news-anchor-m.wav`
命令：`python3 ~/.agents/skills/voxcpm/scripts/voxcpm_tts.py --text "<台词>" --ref <ref> --out <输出> --model VoxCPM2`
**出完发我 10 个实测时长**（我算锚点/帧数、出驱动音频）。

## 二、H3 数字人（5 段，卡：twoshot-v3.png / single-m.png / single-f.png）

| 序 | 段 | 卡 | 驱动音频 | 帧（17 倍数） | seed |
|---|---|---|---|---|---|
| 1 | m1a | `single-m.png` | 我出 `drv-m1a.wav` | 238 | 20261210 |
| 2 | m1b | `single-m.png` | `drv-m1b.wav` | 221 | 20261210 |
| 3 | f1a | `single-f.png` | `drv-f1a.wav` | 119 | 20261211 |
| 4 | f1b | `single-f.png` | `drv-f1b.wav` | 306 | 20261211 |
| 5 | m2 | `single-m.png` | `drv-m2.wav` | 323 | 20261210 |

命令：`python3 scripts/h3_audio_drive.py --image <卡> --audio <驱动> --exact --prompt content/output/20261210-news-car-export/v5/h3-prompt-v4.txt --out <段> --w 704 --h 1280 --seed <seed>`
输出到 `content/output/20261211-news-naturalisation/v1/dh-<seg>.mp4`
**第 1 段出来先报我**：704×1280 / 时长=目标+0.208s / 双手在桌面拿稿、稿纸不漂。

## 三、装配（我出段，执行会话组装）
- 11 段：open2shot 4.0 / m1a 9.917 / m1b 9.208 / f1a 4.958 / f1b 12.75 / c1 5.0 / c2 4.0 / material 12.0 / c3 4.0 / m2 13.458 / end2shot 6.0 = **85.291s**
- 必过：`bash scripts/news_silence_gate.sh <final>` PASS → 才进 ASR
- ASR：`strict_qc --spec content/2026-12-11/20261211-news-naturalisation.json`
