# c12《先别急着关门》A/B 对照：现版 vs drama-skill+linseek 全图版

> 2026-12-10 02:30–02:50｜R&D（session-ff065aa9）｜窗口由执行会话提供（02:30–03:10）
> 现版：`content/output/20261210-c12-door/final-v2.mp4`（18.62s，G4 PASS，G5 已签，12-10 12:30 slot3）
> 试跑版：`research/rd/trials/c12-door-drama/tela-out/final-upscaled.mp4`（17.67s）
> 产物目录：`research/rd/trials/c12-door-drama/`（生成图 `images/`、项目五文档 `剧集/EP001/`、渲染 `tela-out/`）

## 0. 对照变量（只动一处）

| 项 | 现版 | 试跑版 |
|---|---|---|
| 分镜/提示词来源 | pro 逐镜写 + 开发部人工复核 | **drama skill 五文档**（剧本/视觉设定/分镜/图片提示词/视频提示词，带 `LOCK-` 连戏锁） |
| 静帧来源 | linseek ×6，链式 ref，**起点复用 c11 v3 的 s03.png（同一对演员跨片继承）** | linseek ×10，**全部从零生**：人物板×2 + 空镜×1 + 双人基准×1 + 首尾帧×6 |
| 视频提示词 | c12 spec 的 h3_prompt | **同一条**（刻意不重写，隔离变量） |
| seed / 步数 / 尺寸 | 8712000x / 25 / 704×1280 | **相同** |
| 音频后期 | BGM3 + 13.9s 开洞 + 1.0s 定格 + 笑声 | 无（只对照画面链路） |
| 渲染 | tela_shot 3 镜（含 1 次重渲） | tela_shot 3 镜一次过（227/212/211s） |

## 1. 数字对照

| 项 | 现版 c12 | 试跑版 | 判 |
|---|---|---|---|
| 时长 | 18.62s（17.625 正片 + 1.0 定格） | 17.67s（无定格） | 结构一致（都 3×5.875s） |
| 分辨率 | 1080×1920 | 1080×1920（704 原生 → RealESRGAN） | 一致 |
| **motion** | **2.4** | **1.3** | **试跑版明显更静**（对话线 ≥1.0，两版都过，但观感差距大） |
| 口播 ASR 相似度 | 0.865 / 0.915 / 0.900 | 0.821 / 0.885 / **0.933** | 平均 0.893 vs 0.880，同档 |
| 峰值 / 响度 | −1.6dB / −15.09 LUFS（混音后） | −3.0dB / −14.17 LUFS（assemble 归一后） | 一致 |
| strict_qc | PASS fails=[] | PASS（`--no-asr` 机检；ASR 另测） | 一致 |
| 图片成本 | **$0.2664**（6 张） | **$0.4444**（10 张，含 2 张超时重试） | 试跑版 +67% |
| 图片耗时 | 约 5 分钟 | 约 14 分钟（含 2 次 74s 重试） | 试跑版更慢 |
| 视频渲染 | 3 镜 + 1 次重渲 | 3 镜一次过，单镜 211–227s | 试跑版更稳（未重渲） |

## 2. 画面观察（见 `ab-frames-1080.png`、`final-tela-frames.png`）

**共同点**：两版都成立「门半掩→拉开→顶门」的三段推进；瓦刀始终在右手低位；对白全对；最后一镜都有「抬手」动作（这是 h3_prompt 里的既有问题，不是静帧导致的）。

**差异**：
1. **构图**：现版是更紧的中近景，人物占画面大；试跑版更宽，全身+更多环境，人物约小三分之一——这是 motion 从 2.4 掉到 1.3 的直接原因。
2. **演员**：试跑版男演员显老、女演员更年轻，**与 c11/c12 系列不是同一对演员**；现版靠复用 c11 旧图保住了跨片连戏。
3. **背景**：试跑版偏旧的砖木门楼、屋顶更破；现版是白墙+铝合金门窗的「新翻瓦房」。图片提示词写了 white plaster/aluminium window，出图仍往旧村屋跑——**背景可控性低于预期**。
4. **细节瑕疵**：试跑版 s03_end 里男人的手会蹭到女人手臂附近（spec 要求扶门板）；现版有抬手指房顶的已知问题。两版都不是零瑕疵。

## 3. 结论

**这条「drama skill 五文档 + linseek 全图 + tela」链路能跑通、结构更规范，但对日更搞笑单条不优于现版。**

- 优于现版：结构校验（连戏锁/五文档/`creator_markdown_check` OK）、渲染一次过、无跨片旧图依赖。
- 劣于现版：① 构图更宽 → motion 1.3 vs 2.4，喜剧节奏更"静"；② 跨片脸断裂（现版正是靠复用旧图解决的）；③ 背景还原度低；④ 图片成本 +67%、耗时更长。
- **适用场景**：新系列立项、没有旧图可复用的新线、多集连续剧（连戏锁价值最大）。**日更单条搞笑片继续用现版链路更稳更便宜。**

## 4. 证据与复现

```bash
# 五文档结构校验
python3 ~/.dsh/profiles/web/node_modules/@oh-story/dsh/lib/drama/skills/short-drama/scripts/creator_markdown_check.py research/rd/trials/c12-door-drama/剧集/EP001   # → OK
# 渲染
python3 scripts/tela_shot.py --spec research/rd/trials/c12-door-drama/spec-tela.json --shots 1,2,3 --steps 25 --audio generate --size 704x1280 --concat --out-dir research/rd/trials/c12-door-drama/tela-out
# 超分装配（对齐现版画幅）
python3 scripts/tela_assemble.py --spec .../spec-tela.json --clips .../tela-out/clips --out .../tela-out/final-upscaled.mp4 --no-bgm --no-subs --no-badge --no-hook
# 机检
python3 scripts/strict_qc.py --spec .../spec-tela.json --video .../final-upscaled.mp4 --out .../qc-upscaled.json --min-motion 1.0 --no-asr
```

**花费**：图片 $0.4444（linseek 余额 3.7134→3.1354 实测）；GPU 约 11 分钟（3 镜）+ 3 分钟超分；$0 现金（tela 本地）。
**合规**：未改 `content/`、未动执行会话的 `content/output/20261210-c12-door/`；产物全在 `research/rd/trials/`。
