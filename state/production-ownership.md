# 会话分工（2026-12-07 10:45 Owner 定）

**Owner 原话：「这个对话是公司层面的对话啊。生产不应该放在这里。」**

## 本会话（lead / CFO）= 公司层面

只做这五件事：

| 做 | 具体 |
|---|---|
| **公司级决策** | 改 `state/policy.yaml`、跑 `policy_apply`、广播 |
| **数据复盘** | 播放/完播/关注/粉丝趋势，日报、周报 |
| **预算** | 记账、报警、月度结算 |
| **机制与技能** | company-policy / video-project / 闸门审计 / 生产级口径 |
| **监控** | 发布是否成功、登录是否有效、队列是否断档 |

**不做**：渲染、拼接、出片、改队列、写 spec。

## 生产会话 = 出片

- 23:30 生产任务（独立会话）
- tela / ComfyUI 调度、MV 制作、搞笑/生活真相出片
- 各自按 `state/policy.yaml` + `state/production.yaml` 执行

## 交接方式

- 我做决定 → `state/inbox/开发部.md` 广播
- 生产报结果 → `content/queue/*.json`、`projects/*/qc-log.md`
- 我看结果 → 复盘时读这些文件

**互不越界。**

---

## 2026-12-08 08:45 产线归属调整（Owner 定）

| 产线 | 归属会话 | 生效 |
|---|---|---|
| **跳舞视频**（《它跳得够妖娆》/ dance 线） | `session-8886e5cf-8dd7-4491-a2e7-9778d00c81af` | 2026-12-08 08:43 |
| **搞笑视频**（comedy 线） | `session-66cfea1c-ba5a-497a-bf2d-9420acd8cc96` | 2026-12-08 08:43 |
| 其他（MV / cliff 类、19-music-mv、生活真相等） | 本会话 `session-150766c7` | 继续 |

**边界（避免再次互相覆盖）**：
- 本会话**不再产出** dance / comedy 两线的 spec、静帧、成片、qc.json、队列条目改动
- 两线的 `content/output/<slug>/`、`content/2026-12-08/` 下对应 spec、以及 `content/queue/*.json` 里对应条目的 note/status，由各自会话维护
- 共用设施（`scripts/strict_qc.py`、`scripts/daily_publish.py` 闸门、`company/23-quality-gate.md`）仍由本会话维护；两线要改判据 → 先提，不直接改
- 12-08 队列里已在的两条（09:00 cliff、12:30 dance）保持现状；dance 那条的状态与 note 由 dance 会话接管

---

## 2026-12-08 11:55 开发部组织：一管三（Owner 定）

**本会话 `session-150766c7` = 开发部管理者**，下辖三个开发组。这是 Owner 明确指定的组织关系，不是自封。

| 组 | 会话 | 负责产线 | 产出边界 |
|---|---|---|---|
| **跳舞组** | `session-8886e5cf-8dd7-4491-a2e7-9778d00c81af` | dance 线（《它跳得够妖娆》/拟人动物舞） | 该线 spec、静帧、成片、qc.json、队列条目 |
| **搞笑组** | `session-66cfea1c-ba5a-497a-bf2d-9420acd8cc96` | comedy 线（《今天又没做到》系列、cliff 类翻拍） | 同上，限 comedy 线 |
| **MV 组** | `session-150766c7-839d-4d7d-a386-0e7e4e31e16b`（我兼） | 19-music-mv 线（原创歌 + 数字人 + 多机位） | 同上，限 MV 线 |

### 我的管理职责（五条）

1. **排产与边界**：谁做哪条线、什么时间交，写在本文件与 `content/queue/*.json`；同一 slug 不许两个组同时做
2. **统一闸门**：`company/23-quality-gate.md` 是唯一标准。组内**不许改判据**；要改先报我，我报 Owner
3. **复审（反自审）**：组里签核过的成片，我抽查——重点 `same_person`、`joke`、`props`。发现「签了但不合格」→ 打回重做，并在本文件记一笔
4. **资源纪律**：GPU 只有一张，排队走 `scripts/gpu_gate.py`；**不许 kill 别的组的渲染进程**；抢不到就等，不许绕闸
5. **汇报**：每天 21:30 前给 CFO 一条摘要——三组各交了几条、过了几条、打回几条、卡在哪

### 我不做的事

- 不替组改他们的 spec/静帧/成片（除非 Owner 当次指派，如 MV）
- 不越权改公司政策、预算、账号
- 不因为赶时间放宽闸门（这是 12-07 的最大教训）

### 交接与冲突约定

| 情况 | 处理 |
|---|---|
| 一个 slug 两个组都想做 | 先到先得，后到的换 slug 或停手；写进本条 |
| 组交的片子我复审不过 | 打回该组重做，不许我自己接手（除 Owner 指派） |
| 组之间抢卡 | 都等 `gpu_gate`；谁 kill 别人进程，谁的组当天停产 |
| 我要用卡做 MV | 按同一排队规则，没有优先权 |

---

## 2026-12-08 15:30 会话间消息通道打通（实操验证）

**结论：不用文件邮箱、不用 Team 子会话、不用多实例。** 四个平级会话之间可以直接发消息。

- 插件：`@ryuu-64/dsh-session-tools@0.11.0`（peers 精确匹配 dsh `0.2.2-rc.5`，安装未降级任何核心包）
- 提供的工具：`list_sessions` / `session_send` / `session_wait` / `session_create` / `session_create_group` / `session_goal`
- **实测（2026-12-08 15:25）**：向执行会话、搞笑组、跳舞组各发一条测试消息，**三个都在几十秒内回执**，状态 `turnCompleted`

### 三个硬约束（踩过一次）

1. **归档会话（put away）发不过去**，返回 `messageStatus=blocked`。要发先把对方在侧栏「取消归档」
2. `session_send` 默认 `delivery=steer`（插进当前轮）；要等对方这一轮做完再进，用 `delivery=queue`
3. `wait: true` 只保证「等到对方这一轮结束」，超时不代表失败，**不要重发**

### 新的协作动线（取代文件邮箱）

```
组 ──session_send──▶ 执行会话   （下单：slug + spec 路径 + 交付判据 + 期望完成）
执行会话 ──session_send──▶ 组   （回执：final.mp4 + qc 结果 / 退单原因）
组 ──session_send──▶ 管理者     （签核结果 / 卡点）
涉及审计与复盘的，仍然落文件（qc.json / render-report.md / 队列 note），聊天只是通知层
```

**文件仍然是真相，消息只是传话**：任何「已完成/已退单」的说法，都要能在 `content/output/<slug>/` 里找到对应文件才算数。
