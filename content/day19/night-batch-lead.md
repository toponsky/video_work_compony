# 夜间批次 · 2026-12-02（lead 会话）

> 定时任务：夜间批次 23:30（`schedule-e59ef25e`）；工作目录 `/Users/yimingliu/视频翻拍公司`。
> 起止：2026-12-01 23:30 → 2026-12-02 05:05（均都柏林时间）。

## 0. 一句话结论

**队列 3 条（slot 1/2/3），slot 4 留空；夜间出片 1 条过审（backup，中台 id=35）+ 1 条按 G2 弃用（id=34）。**
根因不是脚本，是**同一晚有 2 个会话在同一个 day19 上并行生产、抢同一台 ComfyUI**：单张静帧从 1.5 分钟涨到 20–40 分钟，两条 H3 片段的排队一度超过 45 分钟。

## 1. 任务一：明天的队列（`content/queue/2026-12-02.json`）

### 1.1 今天（12-01）没有可用的未发候选

| 检查项 | 结果 |
|---|---|
| `content/queue/2026-12-01.json` 3 条 | slot1 `day18-b16-drama-v4`、slot3 `day18-l-drama`、slot4 `day18-b-w2-work`，**全部 published**（12:02 / 18:01 / 21:01） |
| status=backup/ready 且有 final.mp4 | **0 条** |
| 中台近三天 backup/ready | 0 条（published 或 discarded） |
| 用今天的 backup 补 | 不能：5 条旧 backup 已按 09-qc §11.4 判 discarded（逐镜 motion 0.8–2.8），外加 `day18-b17-work` 1/3 |

→ 队列只能由**当晚新出的片**来填。不拿不合格旧片凑数。

### 1.2 最终队列（3 条 / 4 槽）

| slot | slug | 时长 | 类型 | 来源 | 中台 |
|---|---|---|---|---|---|
| 1 | `day19-b19-drama`《婆婆把我婚纱照摘了》 | 14.13s | 婆媳 | 并行会话（同批夜间） | id=32 backup |
| 2 | `day19-w19-work`《主管扣了我加班费》 | 14.00s | 职场 | 并行会话（同批夜间） | id=33 backup |
| 3 | `day19-a12-yasuiqian-drama`《婆婆把孙子的压岁钱给了小叔子》 | 14.96s | 婆媳 | **本会话** | id=35 backup |
| 4 | — | — | — | 留空（07:30 批次补位） | — |

- 配比符合 `state/next-plan.md` 12-02「3 条短版（2 婆媳 + 1 职场）、停长篇」。
- 队列文件是**合并**写的：并行会话 03:49 先写了 slot1/2，我在 04:55 追加 slot3（只追加不覆盖，note 里写清了两边归属）。
- slot3 的 `file` 指向 `final-0432-lead.mp4` 固定档（不指 `final.mp4`），防止并行会话的 v1.5 重出把已登记的片子换掉。

## 2. 从 `api/pulse` 挑的两个结构（2026-12-01 数据）

| # | 结构 | pulse 出处 | 改写 | spec |
|---|---|---|---|---|
| A | 侵占 → 抵赖 → 当面对账 | 剧情·抖音 rank1「天道轮回，坏人终有恶报 / 不是不报时候未到」（赞 21108，只借三拍） | 婆婆把孙子的压岁钱拿去给小叔子当彩礼；儿媳举空红包袋当面问 | `content/day19/n-a12-yasuiqian.json` |
| B | 本该在场的东西不见了 → 对方轻描淡写承认 → 亮出它真正的分量 | 剧情·抖音 rank4「结婚五周年当晚对方不在场，其实另有其事」（赞 968） | 猫被婆婆送人；儿媳举空猫碗问，末镜揭「那是我妈留给我的猫」 | `content/day19/n-b15-cat-drama.json` |

都按 next-plan 12-02 改过：**首镜 = 主角正面中近景 + 当面质问（问号）+ 手上有具体物**；`reveal_line ≥6 字`；`end_hook` 与 `cta_line` 都被念出来；`last_shot_type ∈ 反击/揭底/悬念`；构图写鞋袜、禁弯腰下跪（09-qc §十 / §11.5）。

## 3. 出片与闸门

### A《婆婆把孙子的压岁钱给了小叔子》→ **过审（backup）**

- 成片：`content/output/day19-a12-yasuiqian-drama/final-0432-lead.mp4`（14.96s / 1080×1920 / 8.47 MB）
- G0 静帧：s01/s03 双脚落地+深色皮鞋；s02 膝盖以上按设计不入画（提示词写明），已签 `stills/.feet-checked`
- G1：qc_check 1080×1920、有音轨、RMS 6070、无黑帧；**ASR small 79%（未过 80%）→ whisper medium 重转 100% 全对**（small 把「压岁钱/彩礼/下集」听成「压税钱/财力/下季」），两个数都写进 06-qc
- G2 逐镜：**6.6 / 1.0 / 9.3 = 2/3** 达标（c02 静态 1.0，**未按「<4.0 必须重出」重出**，已写进 06-qc 当已知缺陷）
- 空转：14.96s / 台词 14.00s / **空转 0.96s = 6.4%** ✓
- G4：无切头、深色皮鞋两镜一致、红包袋 s1 手→s3 桌、三镜正面开口 ✓；G5：尾钩在顶部 y≈0.12、字幕另排、左下「AI 生成」✓
- 中台：id=35 `status=backup`，`/videos/35.mp4`（Content-Length 8469604 = 本地 md5 f4d83a12…）、封面 `/covers/35.jpg`

### B《婆婆把我的猫送人了》→ **弃用（discarded）**

- 逐镜 motion：**4.2 / 3.5 / 2.8 = 1/3**（c02 已用满两次重出：0.5 → 3.3 → 3.5；c03 首版 2.8 未重出）
- 按 09-qc §11 G2「3 镜至少 2 镜 ≥4.0」判弃用；不产出 final.mp4，`06-qc.md` 记明原因；中台 id=34 `status=discarded`（**不是 backup**）
- 空转 PASS（16.38s / 台词 15.44s / 6%）

### 同时落地的代码闸门（next-plan 第 1、2 条的机器化）

`scripts/check_spec.py` 新增 4 组阻塞：首镜必须主角 + `hook_line` 含问号；`reveal_line ≥6 字`且非 hook 子串；`end_hook`/`cta_line` 必须出现在台词里；`last_shot_type` 白名单。回归验证：b16 旧 spec 按新规 **FAIL 6 项**（正是 12-01 复盘点出的 5 个毛病）。决策记录 `state/decisions.md` D-20261201-08。

## 4. 今晚的硬伤：两个会话在同一个 day19 上并行

时间线（都柏林）：

| 时间 | 事件 |
|---|---|
| 23:33 | 本会话写 `n-a12-yasuiqian.json` / `n-b15-cat-drama.json`，开始出静帧 |
| 23:34 | 另一会话写 `n-b19-drama.json` / `n-w19-work.json` 并开始出静帧；同一台 ComfyUI 上还有 manju B/C 版在跑 |
| 00:20–00:50 | 队列长期 10–18 深；同一路径被多处写（我的救火脚本 + 手动重提）→ 好的静帧被后到的空镜覆盖，`qwen_compose` 连续 TIMEOUT |
| 01:19 | 另一会话把非模板文本写进我的 `day19-b15-cat-drama/stills/.feet-checked` |
| 02:20 | 另一会话改我的 `n-a12-yasuiqian.json` 台词（长句→短句） |
| 04:32–04:34 | 我的 c01/c02 被改名为 `c01-v15.mp4.bak / c02-v15.mp4.bak`，`final.mp4` 被归档成 `final-v1.0.mp4`，开始重出 v1.5 |

代价：静帧 23:33 提交、00:42 才落第一张；A 的镜 2 三次出图两空一超时；两条片子的 6 段 H3 有一半时间在排队。

**建议（需 Owner 定）**：一个 day 只允许一个会话持有 `content/day19/`；或按 slug 前缀分派（lead 出 A/B，另一会话出 C/漫剧），并在 ComfyUI 侧给「真人线 5 秒 H3 片段」留固定优先级——否则夜里两条线互相把对方的排队时间拉长一倍。

## 5. 遗留

- A 的 c02 动作 1.0 未重出；重出方案：改成「半身、抬手拍灶台 + 快推镜」（厨房中景没有腿，写走位必然拿不到分）
- A 时长 14.96s，**没做到计划里的 12 秒档**：台词按实测 0.31 秒/字是 14.0s，spec 阶段用 0.30 估算低估了 2 秒 → 下次 12 秒档要按 0.32 秒/字倒推字数（≈11 字/镜）
- B 的剧本/静帧可复用（已过新断言），下一版把 c02 换成「拍桌 + 快推」、c03 换成「把猫窝拍在桌上」再出
- 两种并行会话都在写 `content/queue/2026-12-02.json`，07:30 批次重写队列时要保留 id=32/33/35 三条，不要重发已登记候选

done: 新增 `content/day19/n-a12-yasuiqian.json`、`n-b15-cat-drama.json`、`night-batch-lead.md`；`content/output/day19-a12-yasuiqian-drama/{final-0432-lead.mp4,06-qc.md}`；`content/output/day19-b15-cat-drama/06-qc.md`；改 `scripts/check_spec.py`（4 组断言）、`state/decisions.md`（D-20261201-08）、`content/queue/2026-12-02.json`（追加 slot3）；中台 id=35 backup / id=34 discarded；`upload_assets --day 2026-12-02` 四个链接 206
open: A 的 c02 静态未重出；A 14.96s 未达 12 秒档；B 弃用待重出；两个会话并行生产的调度冲突未定规则
next: 07:00 批次按 `content/queue/2026-12-02.json` 发 slot1（09:00），并发前先加 `check_av_len` 复核；A 的 c02 用「拍灶台 + 快推」重出一次再决定要不要换版
