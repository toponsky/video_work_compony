# YouTube 首轮长视频试点 · 收口草稿（2026-12-17 20:00；数字待 12h/48h 回填）

> 状态：草稿。**主判据**（D-20261216-13 / D-20261217-44）：pilot02/03 主片 **12h≥30 且 48h AVD≥60s → 续第 2 条**；否则停；pilot01 主片为 Shorts 版式另记；Shorts 不纳入主判据、另记（参考线 Shorts 12h≥100=有信号）。
> 数据源：`state/youtube-pilot-log.md`（12h 列）、`state/youtube-metrics.json`；AVD 未核不猜（Studio Analytics 手读，12-19）。

## 一、结果（待填）
| # | 类型 | 形态 | 主片 | Public | 12h 播放 | 48h AVD | 判定 |
|---|---|---|---|---|---|---|---|
| 01 | 3 榜单 Top5 | Shorts 版式（2:53） | `itfn2YAx_so` | 12-17 11:58 | **3**（T+19.2h；12h 精确点未核） | **9**（T+51.8h；AVD 无字段=未核） | 主片 Shorts 另记（9<30）→ 不达 |
| 02 | 1 工具实测·日志摘录 | 长视频 3:07 | `7xl1dWO3ypE` | 12-17 14:11 | **4**（T+17.0h；12h 精确点未核） | **4；AVD 0:52（27%）**（T+49.6h） | **不达→停**（4<30；AVD 52s<60s） |
| 03 | 2 无脸故事 | 长视频 3:05 | `uIZ6HmV9Lkw` | 12-17 14:03 | **4**（T+17.1h；12h 精确点未核） | **5；AVD 1:04（34%）**（T+49.7h） | **不达→停**（5<30；AVD 64s≥60s 但 12h 不达） |

Shorts 另记（参考线 12h≥100）：
| Shorts | Public | 12h 播放 | 48h | 备注 |
|---|---|---|---|---|
| pilot02 30.04s `LMjHyrhUyTQ` | 15:21 | **166**（4.5h 140 → 12h≥100 成立） | **170（T+48.2h）→ 不崩**；stayed 25.8%/swiped 74.2%；赞0评0 | **成立 → 单独报「Shorts 方向」**（`shorts-direction-note.md`） |
| pilot03 28.26s `b4p-Q0ACoxE` | 15:40 | 1（T+15.5h） | 1（T+48.2h）；stayed 0%/swiped 100% | 冷 |
| pilot01 24s `dOicWsnjxJk` | 12:05 | 1（T+19.1h） | 2（T+51.8h） | 冷；已发不追溯 |
| pilot01 主 2:53 `itfn2YAx_so` | 11:58 | 3（T+19.2h） | 9（T+51.8h）；AVD 无字段=未核 | Shorts 版式；<30 |

## 二、归因（草稿；12h/48h 后定稿）
1. **形态**：3min 竖版长视频在 0 订阅新频道上分发极弱（早读 1–3 视）；30s 闭环 Shorts（hook 答案→清单→CTA）唯一起量（pilot02 Shorts 140@4.5h，待 12h/48h 验证）→ **若坐实：本轮「3 类长视频」方向收口，转「Shorts 方向」单独报鸣总**（CFO D-44）。
2. **长视频内部差异**（pilot02 vs pilot03 主片均 1 视 → 暂无可归因差异；待 48h AVD）。
3. **Shorts 内部差异**（pilot02 140 vs pilot03 1 vs pilot01 导流 1 vs pilot01 主 3）：① 闭环完整 ② 唯一 CTA ③ 主题（工具实测/问题+数字）④ 标题=首帧问题+数字 ⑤ 时长非差因（28.26 vs 30.04）⑥ n=1 随机性。
4. **旧片对照**：频道 lf01 8:34 3 视（T+~30h）、lf02 8:34 3 视 → 频道基础 ≈0；“长视频无人看”非本轮试点独有。

## 三、处置（照 D-25/D-11/D-44）
- 主片 12h 均 <30 → **本轮长视频试点收口：停、不追投**；不删不追投已发片。
- Shorts：不纳入主判据、另记；pilot02 Shorts 若 12h≥100 且 48h 不崩 → 作「Shorts 方向」单独报鸣总；否则同为信号不足。
- 不新增放量、不自行续量；结论+归因写周报/复盘报鸣总。
- 资产留档：`research/rd/youtube-pilot-2026-12-17/`（PLAN、rework-v2 ×2、RND-STATUS、UPLOAD-SOP、Make 卡/refit/finalize 脚本、radar）；成片与 Shorts 在 `content/output/yt-pilot-0{1,2,3}-*/`。

## 四、经验（可复用）
- **spec 估时 vs 实出失配** → `refit_spec.py` 强制按实际 clip 回填；DH 实出 119/124 帧。
- **VoxCPM clone 声调盲区**（雪→血；改词修法）；ASR 远端对 xuě/xuè 不稳 → 关键句人声/多轮复核。
- **上传**：等 Checks complete 再 Save；Shorts 先审后发；AI use=Yes 六条统一；>3min 竖版或 16:9；`yt_metrics` 只读 Videos tab，Shorts 需 Shorts tab 手读。
- **Shorts 结构**：0–7s 静态标题卡偏长（下条 ≤3s 或直接进画面）；完整体（hook→答案→清单→CTA）比片段/无 CTA 更可能起量（待验）。


---

## 五、收口结论（2026-12-18 07:15 初稿；待 48h AVD 补齐）
- **主片（长视频 3 类）**：pilot01 主 3（Shorts 版式）、pilot02 主 4、pilot03 主 4（T+17~19h；12h 时点未采，但当前 <30 → 12h 必 <30）→ **12h≥30 不达，本轮长视频试点收口：停、不追投、不删**（D-25/D-11/D-44）。
- **Shorts 另记**：pilot02 Shorts **166@T+15.9h**（4.5h 已 140 → 12h≥100 成立）；pilot03 Shorts 1、pilot01 导流 1、pilot01 主 3 → 冷。→ **pilot02 Shorts 待 48h（12-19 15:21）不崩 → 单独报「Shorts 方向」**；不新增放量。
- **归因（主片）**：0 订阅频道 + 3min 竖版长视频分发弱（早读 1–3 视，T+17–19h 仍 3–4 视）；同频道 lf01/lf02 8:34 也仅 3 视 → 频道基础问题 + 3min 形态在 Shorts 主导的推荐里弱势。
- **流程事故**：12h 判点 schedule（23:58/02:03/02:11）**未在点触发**，07:10 才批量送达；12h 快照未采（用 T+17~19h 单调上界判定不达）；`yt_metrics.py` 因 ego 被采集会话占用两次 rows=0。→ 报值班/CFO：12h 判点 schedule 需检查；ego 采集窗口与 R&D 读取需错峰。

## 六、同批对照：ep1（8:34 长口播，YouTube `Jy8-NDIuU1M`）48h（2026-12-18 07:27 手读；T+49.4h）
- views **3**（48h views 3）｜**AVD 0:44（8%）**｜Impressions **247**｜CTR **0.8%**｜Watch time 0.0h｜流量 Suggested 66% / Channel pages 33%（无 Browse/Shorts/搜索）；Audience retention = Not enough data。
- 判（D-20261216-01）：**AVD 44s <60 → 停**。
- 与 pilot 长视频同向：频道基础≈0 + 长视频在 Shorts 主导推荐里几乎无曝光（247 曝光 / CTR 0.8%）；**唯一例外是 pilot02 Shorts（30s 闭环+CTA）166 视** → 归因指向「短、闭环、问题+数字标题、CTA」而非时长/题材本身。
- 证据：`state/publish-notes/ep1-48h-read-20261218.md`、`ep1-48h-insights-20261218.png`。

## 七、48h AVD 早读（2026-12-18 08:05，T+18h；非判点，48h 点复读）
- pilot02 主：views 4｜**AVD 0:52（27%）**；pilot03 主：views 4｜**AVD 1:10（37%）**；pilot01 主（2:53 Shorts）/导流/Shorts：**Insights 无 AVD 字段 → 未核**（Shorts 用 views 轨迹）。
- 判读提示：pilot03 主 AVD 早读 70s（≥60s）但 12h<30 已不达 → 仍停；pilot02 主早读 52s（<60s）→ 亦停。→ **48h 补齐后结论不变：长视频全收口（停/不追投/不删）**；唯一待验：pilot02 Shorts 48h views 不崩 → 「Shorts 方向」。
- 读法：`/video/<id>/analytics/hub_overview` → 「Average view duration · Since published」；Shorts 无该字段。


## 八、48h 判读终值（2026-12-19 15:45–15:47 手读）与最终收口
- **主片 48h AVD**：pilot02 主 **0:52（27%）<60s** → 不达；pilot03 主 **1:04（34%）≥60s** 但 12h 播放 4/5 <30 → 仍**不达**；pilot01 主（2:53 Shorts 版式）9 视、AVD 无字段=未核 → 另记不达。→ **长视频试点最终收口：停、不追投、不删**（D-44/D-25/D-11）。
- **Shorts 另记**：**pilot02 Shorts 170@T+48.2h 不崩（140@4.5h → 166@T+15.9h → 170）**，12h≥100 成立 → **按 D-44 单独报「Shorts 方向」**（素材 `shorts-direction-note.md`；n=1、赞0评0、增长已放缓、绝对值小，不新增放量、不自行续量，待 CFO/鸣总）。
- 其余 Shorts：pilot03 Shorts 1、pilot01 导流 2、pilot01 主 9 → 冷（仍 1 热 3 冷）。
- 归因维持：0 粉频道 + 长视频在 Shorts 主导推荐里无曝光（ep1 曝光 247/CTR 0.8%）；唯 Shorts 30s 闭环+CTA+问题数字标题+工具实测主题起量（n=1 假设）。
- 证据/记录：`state/youtube-pilot-log.md`「48h 判读」段；`state/youtube-metrics.json`（15:45:26）；`shorts-direction-note.md`；本次 ego `youtube-48h`/`youtube-48h-avd` 已关。


## 九、最终收口（2026-12-21 20:30；D-20261221-08）= 本轮 YouTube 全线程结项
- **长视频**：ep1 8:33（3 视/AVD 0:44）＋ pilot01/02/03 主片（9/4/5 视；48h AVD 0:52/1:04）→ **收口：停、不追投、不删**。
- **Shorts**：**「Shorts 方向（分发/播放侧）成立 n=2」**（pilot02 Short 12h 166→48h 170→今 171；小试 01 12h 511→48h 513；stayed 30.4%/30.3%；Shorts feed 97%）；**互动侧不成立**（评论 0/赞 0 两片一致、subs +2/片）。
- **小试 01 收口（D-07）**：1 条、旧片复用、零新增 GPU/现金；R&D 不新增放量/不批量/不自行续量；若续：1 条/周、先改 CTA 话术/评论钩子（A/B）、旧片复用、CFO+审查部批；待鸣总；鸣总叫停则停。
- 资产：`content/output/yt-pilot-0{1,2,3}-*/`、`content/output/yt-pilot-shorts-trial-01/`、`research/rd/youtube-pilot-2026-12-17/`（含 closeout、shorts-direction-note、RND-STATUS、UPLOAD-SOP、radar）；记录 `state/youtube-pilot-log.md`、`state/publish-notes/ep1-48h-read-20261218.md`、`state/youtube-pilot-12h-late-20261218.json`。
- 经验（可复用）：① 0 粉频道长视频=无曝光（ep1 曝光 247/CTR 0.8%）；② 30s 闭环 Shorts（问题+数字标题=首帧→答案→清单→CTA）分发可复制 n=2；③ 互动未解（评论/赞 0）→ 下步 CTA 话术 A/B；④ 12h 延迟时用单调上界判；⑤ Shorts 无 AVD 字段（用 stayed/views 轨迹）；⑥ 观众端 AI 标识：AI use=Yes 后可见（AI chip + 左上「AI 生成」）；⑦ ego 保护/错峰/上传 Checks complete/Shorts 先审后发。
