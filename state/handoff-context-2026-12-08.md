# 生产上下文交接（2026-12-08 14:10 · 从 `session-150766c7` 交出）

> **这份文件是干什么的**：任何一个新会话/新成员接手视频生产，先读它。
> 读完你应该知道：**谁负责什么、规则是什么、现在在做什么片子、卡在哪、去哪查坑**。
> 它不替代 `company/23-quality-gate.md`（唯一质量标准）和 `state/production-ownership.md`（归属），那两份是权威，这份是**当前状态快照 + 干活要点**。

---

## 一、组织与归属

| 角色 | 会话 | 负责 |
|---|---|---|
| **开发部管理者** | `session-150766c7`（交出来源） | 排产、边界仲裁、复审、资源纪律 |
| 跳舞组 | `session-8886e5cf` | dance 线（《它跳得够妖娆》） |
| 搞笑组 | `session-66cfea1c` | comedy 线（《今天又没做到》/ cliff 翻拍） |
| MV 组 | 原 `session-150766c7` 兼 | 音乐 MV（原创歌 + 数字人 + 多机位） |
| **执行会话（渲染）** | `session-dc0f1373` | 独占 GPU：静帧/渲染/装配/机检 |
| **Team 根（新）** | `session-70418211` | 已开 Team 模式，成员 `comedy-group`/`dance-group`/`mv-group`/`renderer` |

**新机制（Owner 2026-12-08 定）**：讨论、定稿、写 prompt 留在三个组；
**所有制作交给执行会话**，组只交交接单，避免多会话抢一张 GPU。

---

## 二、五道闸（必须走完，细节见 `company/23-quality-gate.md`）

| 闸 | 谁做 | 命令 | 不过怎么办 |
|---|---|---|---|
| G1 立项 | 产品部 | 需求单只写题材/系列/发布策略 | 退回 |
| G2 spec | 组 | `python3 scripts/check_spec.py <spec.json>` | 改 spec |
| G3 静帧 | 组签 | `python3 scripts/still_gate.py --dir <stills> --sign <组>` | 重出重签 |
| G4 机检 | 执行会话 | `python3 scripts/strict_qc.py --spec ... --video ... --out .../qc.json` | 重做（≤3 次） |
| G5 人眼签核 | **组** | 看 `<video>-frames.png` 六项 → `--sign 组名 --human-ok same_person,background,props,joke,subs,badge` | 重做 |

**发布闸门**：`daily_publish.py` 会检查 `qc.json`——没有 / fails 非空 / 没签核 / 比成片旧 → 直接拒绝（`QC_MISSING` / `QC_FAIL` / `QC_UNSIGNED` / `QC_STALE`，退出码 8）。

**反自审**：执行会话只跑机检、不签核；签核权在组；管理者复审抽查 `same_person` / `joke` / `props`。
**重做上限 3 次**，3 次不过写 `qc-fail.md` 报 Owner，不许硬发。

---

## 三、生产口径（都是踩过坑换来的，别再改）

1. **H3 单镜 5–15 秒**；30 秒片最多 3 镜；**禁止 5 秒碎片**（`check_spec` 直接 FAIL）
2. **视频一律 tela**；ComfyUI 只做静帧（`qwen_compose` / `h3_image`）和 MV 口型（`h3_audio_drive`）
3. **首帧 / 尾帧 / 视频动作三种提示词严格分开**；首帧禁 `then/walks/turns toward`，否则画面出两个人
4. **H3 口播必须写官方三字段 `h3_prompt`**：时间锚 + `(S1)` + `<d>[Chinese] 台词</d>` + 语速；台词要填满 12–14 秒，空档越大越容易胡说
5. **机位锁死、人不许走出画框**；一镜之内背景不许变
6. **成片必须有 BGM + 音效**（`tela_assemble.py` 不给 `--bgm` 直接报错）；BGM 比成片短要循环补齐
7. **响度**：`loudnorm I=-15 TP=-1.5`；峰值 ≤ −1.0 dB
8. **资产只用本线自己的**：`comedy-*` / `dance-*` / `insight-*`；**不许碰婆媳旧资产**（`living-room-v2`、`comedy-diet`）
9. **字幕**：宋体描边无底衬，按 `h3_prompt` 时间锚逐句；没有锚点就按句切分、按字数分配
10. **画面数字一律画不出来**：秤屏/手机屏写 `blown out, unreadable`，负向词加 `readable digits`

---

## 四、12-08 当前状态（截至 14:10）

| 档 | 片子 | 状态 |
|---|---|---|
| 09:00 | 《不答应我就跳》v2 | **已撤**（Owner 08:20 判不合格：要全身+运镜、男主声音缺苦情搞笑感、第 2 秒声画不对位）；v3 spec 在 `content/2026-12-08/20261208-c07-cliff-jia-v3.json`（3 镜 × 5 秒），**等搞笑组重做** |
| 12:30 | 《它跳得够妖娆》take2 | **已发布** |
| 21:00 | 《人间疾苦》MV | 队列 `ready`，但**待重做**：现有 09:02 版三种景别用了两张脸（瘦/微胖），`same_person` 实际不合格 |

### MV 未完成的活（谁接谁做）

- 12 段重渲**已完成**：`content/output/20261208-mv-renjianjiku/clips-v3/s01–s12.mp4`（统一一张脸，全身/胸上/3-4 轮换）
- 还差：concat → 1080×1920 → 复用 `subs.ass` → 母带直通 `song.wav` → 角标 → `strict_qc` → 组签核 → 队列 note 更新
- 素材别重造：歌 `song.wav`（歌词闸 77.3% PASS）、驱动音频 `vo/s01–s12.wav`、人物参考 `stills/singer-cu-lead.png` + `refs/ref-full.png` + `refs/ref-3q.png`

### 渲染交接单（新流程）

- 模板：`state/render-orders/TEMPLATE.md`（复制改名 `<日期>-<组>-<slug>.md`）
- 规则：`state/render-orders/README.md`
- 组邮箱：`state/render-orders/_inbox/<组名>.md`（只追加，组开工先读最后 20 行）
- 执行会话**只认交接单**，不接受人类在对话里直接下的制作任务
- 出片回执：`final.mp4` + `qc.json`（不写 `human_checked`）+ `render-report.md`，队列改 `ready` + 邮箱追加一行

---

## 五、坑库索引（52 条，别重犯）

全在 `company/23-quality-gate.md` **§8 附录**，按 A–H 分组：人物 / 构图 / 道具 / 台词声音 / 镜头时长 / 资产 / 引擎 / 流程纪律。

最常踩的 10 条：

1. 首帧写了动作 → 画面出现两个人（F3）
2. 5 秒碎片 → 人物逐镜漂移（E1）
3. 首尾帧不是同一个人 → 开头 1–2 秒变脸（A2）
4. 动作让人走出画框 → 背景自动换房间（B3）
5. 提示词无时间锚 → 33 秒后台词胡说（D1）
6. 台词撑不满镜长 → 空转、乱码（D2/D3）
7. BGM 尾部静音（生成 42 秒只有 37 秒有声）（D7）
8. 秤屏/屏幕被画出数字（C2）
9. 「秤」被念成「撑」、「拖鞋」念成「脱鞋」（C3/C4）
10. 自己出片自己判合格 → 变脸/黑尾/12 段同机位全放过（H1/H2）

---

## 六、纪律

- **不许 kill 别的会话的渲染进程**；抢不到卡就等 `scripts/gpu_gate.py`
- **同一 slug 只许一张有效单**；两组撞车先到先得
- **不许把 FAIL 解释成 PASS**（12-07 最大教训）
- **不许改判据**；要改先报管理者 → Owner
- 被拒片子必须写 `note` 原因 + 追加 `state/publish-rejects.log`

---

## 七、接手后的第一步

1. 读这份 + `company/23-quality-gate.md` + `state/production-ownership.md`
2. 读 `state/render-orders/_inbox/<你的组>.md` 最后 20 行（有没有退单/完成回执）
3. 看 `content/queue/<今天>.json` 今天还剩几档、状态如何
4. 干活；每步结束留三行：`done: / open: / next:`
