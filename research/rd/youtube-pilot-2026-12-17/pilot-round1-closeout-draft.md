# YouTube 首轮长视频试点 · 收口草稿（2026-12-17 20:00；数字待 12h/48h 回填）

> 状态：草稿。**主判据**（D-20261216-13 / D-20261217-44）：pilot02/03 主片 **12h≥30 且 48h AVD≥60s → 续第 2 条**；否则停；pilot01 主片为 Shorts 版式另记；Shorts 不纳入主判据、另记（参考线 Shorts 12h≥100=有信号）。
> 数据源：`state/youtube-pilot-log.md`（12h 列）、`state/youtube-metrics.json`；AVD 未核不猜（Studio Analytics 手读，12-19）。

## 一、结果（待填）
| # | 类型 | 形态 | 主片 | Public | 12h 播放 | 48h AVD | 判定 |
|---|---|---|---|---|---|---|---|
| 01 | 3 榜单 Top5 | Shorts 版式（2:53） | `itfn2YAx_so` | 12-17 11:58 | [23:58 填] | [12-19 填] | 主片 Shorts 另记 |
| 02 | 1 工具实测·日志摘录 | 长视频 3:07 | `7xl1dWO3ypE` | 12-17 14:11 | [02:11 填] | [12-19 填] | [填] |
| 03 | 2 无脸故事 | 长视频 3:05 | `uIZ6HmV9Lkw` | 12-17 14:03 | [02:03 填] | [12-19 填] | [填] |

Shorts 另记（参考线 12h≥100）：
| Shorts | Public | 12h 播放 | 48h | 备注 |
|---|---|---|---|---|
| pilot02 30.04s `LMjHyrhUyTQ` | 15:21 | [03:21 填] | [12-19 填] | 19:50 早读 140 |
| pilot03 28.26s `b4p-Q0ACoxE` | 15:40 | [03:40 填] | — | 早读 1 |
| pilot01 24s `dOicWsnjxJk` | 12:05 | [填] | — | 早读 1；已发不追溯 |
| pilot01 主 2:53 `itfn2YAx_so` | 11:58 | 23:58 | [12-19 填] | 早读 3；Shorts 版式 |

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
