# 01:00 日更批次 · 生产报告（2026-12-04）

> 角色：开发部经理（只生产，不发布）｜开工 01:00｜工作目录 /Users/yimingliu/视频翻拍公司
> 铁律：不发布；婆媳线已恢复（D-20261203-05）；旁白不 TTS；spec 过 check_spec；变体只 Qwen 编辑；CTA 必须具体。

## 0. 一句话结论

今天 4 条已产出并进队列：**09:00 MV《远方的小雀》/ 12:30 婆媳《年货·夹层五万》/ 18:00 生活真相《面包别放冷藏》/ 21:00 职场《主管抢署名》**。婆媳复刻 b23 骨架，底牌约 5.2 秒，末镜换新 CTA（指向本集未解决的五万），成片 12.88 秒（12 秒单变量测试）。本地 3 版 + 火山 1 版均跑完，婆媳/职场均选本地 v3；火山两条（共 15 元）因字幕/文档乱码未采用。队列 `content/queue/2026-12-04.json` 预检 `PRECHECK 4 条可发 / 0 条坏`。

## 1. 今日队列（4 条）

| slot | 时间 | slug | 标题 | 时长 | 成片 |
|---|---|---|---|---|---|
| 1 | 09:00 | mv02-yuanfang-xiaogue | 远方的小雀 | 10.2s | content/output/mv02-yuanfang-xiaogue/final.mp4 |
| 2 | 12:30 | 20261204-b24-popo | 婆婆把年货送小叔子，夹层五万也没了 | 12.88s | content/output/20261204-b24-popo/final.mp4 |
| 3 | 18:00 | 20261204-i04-bread | 面包别放冷藏 | 15.50s | content/output/20261204-i04-bread/final.mp4 |
| 4 | 21:00 | 20261204-w25-office | 主管把我的方案署名换成他自己 | 13.83s | content/output/20261204-w25-office/final.mp4 |

- queue.backup：`20261204-i03-honey`（蜂蜜结晶不是坏了，夜间批次成品，motion 6.0，镜3 3.8 → 2/3 达标）。
- 夜间批次两条里，面包条 3/3 动作达标、证据镜清楚，直接作为今天的生活真相条；蜂蜜条留备用。

## 2. 资产选择（asset_pick，全部 exit 0）

| 线 | 资产 | Owner 选项 | 落盘 |
|---|---|---|---|
| popo | characters/mother | v5 | assets/characters/mother.png（备份 archive-20261204） |
| popo | characters/woman | v1 | assets/characters/woman.png |
| popo | scenes/living-room-v2 | v1 | assets/scenes/living-room-v2.png |
| popo | props/gift-box | v1 | assets/props/gift-box.png |
| popo | voices/woman-tight | v3 | assets/voices/woman-tight.wav |
| popo | voices/mother-tight | v3 | assets/voices/mother-tight.wav |
| office | characters/work-woman | v1 | assets/characters/work-woman.png |
| office | characters/boss | v1 | assets/characters/boss.png |
| office | scenes/office-v2 | v1 | assets/scenes/office-v2.png |
| office | props/folder | v1 | assets/props/folder.png |
| office | voices/boss-tight | v3 | assets/voices/boss-tight.wav |
| office | voices/woman-tight | v3（popo 线共用） | assets/voices/woman-tight.wav |
| mv | characters/singer | v1 | assets/lines/mv/singer.png |
| mv | scenes/stage | v4 | assets/lines/mv/stage.png |
| mv | props/mic | v2 | assets/lines/mv/mic.png |
| mv | voices/vocal | v3 | assets/lines/mv/vocal.wav |
| insight | characters/host-a | v1 | assets/characters/host-a.png |
| insight | scenes/insight-kitchen | v1 | assets/scenes/insight-kitchen.png |

## 3. 各版分数

### 婆媳《年货·夹层五万》（make_candidates，本地 3 版）
| 版 | 动作(整片) | 时长 | 综合分 | 逐镜 motion |
|---|---|---|---|---|
| v1 | 6.2 | 11.9s | 60.9 | — |
| v2 | 5.9 | 12.5s | 61.5 | 4.5 / <4.0 / 7.9 |
| v3 | 6.9 | 12.9s | **67.3** | **4.5 / 9.6 / 5.6（3/3 ≥4.0）** |
| 火山 | 4.7 | 15.04s | —（QC 未过） | — |

选中 **v3**：3/3 镜动作过 4.0、底牌镜 9.6 最强、12.88s 正好是公司想要的 12 秒单变量条；字幕 Songti SC 描边无底。

### 职场《主管抢署名》
| 版 | 动作(整片) | 时长 | 综合分 | 逐镜 motion |
|---|---|---|---|---|
| v1 | 5.4 | 14.2s | 65.3 | 6.4 / 5.3 / 3.9 |
| v2 | 6.4 | 13.8s | 68.3 | 6.7 / 5.8 / 5.8 |
| v3 | 6.6 | 13.8s | **69.2** | **5.6 / 6.5 / 6.7（3/3）** |
| 火山 | 7.1 | 15.04s | —（QC 未过） | — |

选 **v3**：3/3 动作达标，结尾抬眼看镜头；火山版文档特写是乱码，触 QC 红线。

### fill_selection（写中台）
- popo 70.3 / bread 70.5 / office 73.6 / mv 37.0。
- mv 37.0 是被 10s 对 15s 目标的时长项扣分，不代表成片质量；MV 判据按 §12 的 8 秒留存/转发，不按这条分数。

## 4. 婆媳新 CTA（原句）

> **今天必须补上。下集：这五万婆婆会补吗？关注看结果**

- 格式符合 D-20261203-09：`下集：<具体悬念问句>？关注看结果`。
- 悬念指向本集没解决的事：这五万会不会补上；不是「关注看下集」。

## 5. 火山花费

- 2 条 × 7.5 元（480p 15s + 本地超分） = **15 元**；已记 `state/ledger.csv` A-015。
- 两条均**未采用**：
  - 婆媳火山版：烧入字幕（字体/位置与 Songti 描边规格不一致），且人物与本地选定资产不同；
  - 职场火山版：第 3 段文档特写是**不可读乱码**，触 09-qc 红线（画面文字乱码）。

## 6. 末镜抽帧（最后 3 秒）

| 片 | 抽帧点 | 换人 | 多出陌生人 | 食材/道具损坏 | 结论 |
|---|---|---|---|---|---|
| 婆媳 | 10.5 / 11.9 / 12.7 | 无 | 无 | 无（红礼盒末镜近景不露盒） | 过 |
| 职场 | 11.0 / 12.5 / 13.7 | 无 | 无 | 无（文件夹小标签不可读） | 过 |
| 面包 | 12.5 / 14.0 / 15.2 | 无 | 无 | 左片裂纹是证据（冷藏变硬），非误伤 | 过 |
| MV | 9.8 / 10.2 | 无 | 无 | — | 过（半身景，脸干净） |

## 7. QC 签核

- 婆媳：G1 PASS（ASR 98%）/ G2 4.5-9.6-5.6（3/3）/ G3 全帧 / G4 无切头、鞋与发型一致、正面 / G5 hook y=0.078。`content/output/20261204-b24-popo-v3/06-qc.md`
- 职场：G1 PASS（ASR 96%）/ G2 5.6-6.5-6.7（3/3）/ G3 全帧 / G4 无切头、结尾抬眼 / G5 hook y=0.078。`content/output/20261204-w25-office-v3/06-qc.md`
- 面包：夜间批次 06-qc 已签（G2 3/3，15.5s）；字幕末尾有一个单独句号，属可修小瑕疵，未重渲。
- MV：按 §12 M1–M10 验收；motion 3.6 只作趋势（见第 8 节）；无歌词字幕。

## 8. 音乐 MV

- 成片：`content/output/mv02-yuanfang-xiaogue/final.mp4`（10.2s / 1080×1920 / 24fps / 5.2MB，音频已 loudnorm+限幅到 mean≈-15dB）
- 规格：10 秒单镜清唱表演（近景→半身拉远）；vocal v3 直接驱动 H3 口型；不叠 TTS、不叠第二层人声；无歌词字幕（只可靠转写出「远方的小雀」，不做整段歌词字幕）。
- 资产：singer v1 / stage v4 / mic v2 / vocal v3（全部为 Owner 已选）。
- 动作：motion_check 3.6。MV 线按 `09-qc.md` §12 M1–M10 验收，该节**没有** 4.0 动作门槛；B 线真人片的 4.0 不套用到本条。画面内可见运镜：近景→半身拉远、随拍摇肩、发丝被风吹动。
- 末镜 3 秒：0 换人 / 0 多出陌生人；9.8s 为半身景、脸干净（上一版近景末帧眉毛有 H3 划痕，已换本版）。
- 与 `19-music-mv.md` SOP 的偏差：
  1. **时长 10s vs 35s**：vocal 只有 10 秒清唱；35s 需先用 ACE-Step 生成整首；
  2. **1 镜 vs 5 镜**：10s 无法切 5 段 6–8s；M5 段长下限不适用；
  3. M1 驱动音频 48k 立体声 vs SOP 24k 单声道；H3 实跑通过、未报 size 错；
  4. M3 帧数 243 不是 17 的倍数（H3 输出 10.125s）。
- 结论：按 MV 线交付 10 秒清唱测试条；如果 Owner 要严格 35s/5 镜，本条不占 35s 形态的结论。

## 9. 耗时

- 01:00 开工 → 04:05 成片（含 G0 静帧重出、本地失效进程清理、本地 18 镜、火山 2 条、超分/字幕/QC、MV 2 版）。
- 主要耗时：静帧 6 张（约 9 分钟）+ 本地 18 个 H3 镜头（约 80 分钟）+ 火山 2 条（约 7 分钟）+ 超分/字幕/QC。

## 10. 遗留 / 需要 Owner 知道的

1. 婆媳 12.88s，比 b23 的 15.04s 短 2.2 秒；底牌在约 5.2 秒，符合 ≤6.5 秒。若 Owner 要严格复刻 15 秒，需要加停顿或加长台词重出。
2. 婆媳为单人三镜（婆婆不在画面），与 b23 的双人末镜不同；台词里保留了「送都送了？」的反问，但婆婆没有出声。
3. MV 10 秒 vs SOP 35 秒，是 vocal 时长限制；如果 Owner 要 35 秒，需要先用 ACE-Step 生成 35 秒歌，再重做 5 镜。
4. 职场是本周唯一一条对照（≤1 条/周）。
5. 火山 15 元已记账，待 CFO 核账单。
