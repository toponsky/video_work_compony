# YouTube 新类型长视频试点日志（D-20261216-13）

> 2026-12-17 14:22 CFO 交接：新 CFO `session-bf38f703-44e4-4355-978f-4e2084ad5fd1`；R&D 已改报新 id。状态页：`research/rd/youtube-pilot-2026-12-17/RND-STATUS-2026-12-17.md`

> 首轮判死线（相对基线）：**12h 播放 ≥30 且 48h AVD ≥60s → 续第 2 条；否则停**；≥100 且 AVD≥90s 为满血活（等频道基础后再启用 100）。
> 类型：1 工具实测（实录替代）｜2 无脸故事｜3 榜单 Top5

| 序号 | slug | 类型 | 状态 | 发布 | URL | 12h 播放 | 48h AVD | 判定 |
|---|---|---|---|---|---|---|---|---|
| 01 | yt-pilot-01-top5 | 3 榜单 | **已发布 + Shorts**（sha dba34c4d/172.7s；主片 Public 11:58；Shorts 导流 24s Public 12:05；重切 26.25s 备审不发） | 2026-12-17 11:58 / Shorts 12:05 | https://www.youtube.com/shorts/itfn2YAx_so ｜ https://www.youtube.com/shorts/dOicWsnjxJk | T+12h≈23:58 | T+48h | 待判 |
| 02 | yt-pilot-02-tools | 1 工具实测（日志摘录） | **已发布 + Shorts**（主片 b6b790dc/187.58s Public 14:11；Shorts 30.04s 6c35d61f Public **15:21**） | 2026-12-17 14:11 / Shorts 15:21 | https://youtu.be/7xl1dWO3ypE ｜ https://www.youtube.com/shorts/LMjHyrhUyTQ | T+12h≈12-18 02:11 | T+48h≈12-19 14:11 | 待判 |
| 03 | yt-pilot-03-snow | 2 无脸故事 | **已发布 + Shorts**（主片 e6761eb0/185.46s Public 14:03；Shorts 28.26s 015426a9 Public **15:40**；Notices 列 Other notices 未核） | 2026-12-17 14:03 / Shorts 15:40 | https://youtu.be/uIZ6HmV9Lkw ｜ https://www.youtube.com/shorts/b4p-Q0ACoxE | T+12h≈12-18 02:03 | T+48h≈12-19 14:03 | 待判 |


## AI use 披露统一（2026-12-17 18:40，CFO D-20261217-38）
- 六条全部 Studio「AI use」= Yes（编辑页逐条核对 Yes=true）：pilot01 `itfn2YAx_so`/`dOicWsnjxJk`；pilot02 `7xl1dWO3ypE`/`LMjHyrhUyTQ`；pilot03 `uIZ6HmV9Lkw`/`b4p-Q0ACoxE`。
- 保存后 Content→Notices：六条均「No notices（reaching viewers and earning according to your settings）」；pilot03 两片原自动「AI label」提示不再以 notice 出现。
- 观众端 AI label 是否显示：**未核**（公开页 body 未含 label 文案；待 IT OAuth 恢复后 API 或人工无痕复核）。
- 不删、不重传；今后上传即设 AI use=Yes（主片+Shorts 一致）→ `UPLOAD-SOP.md`。

## 早读（2026-12-17 19:46–19:50，非判点；12h 到点为准；AVD 未核）
- yt_metrics（Videos tab，19:46:41 抓）：pilot02 主 `7xl1dWO3ypE` **1** 视；pilot03 主 `uIZ6HmV9Lkw` **1** 视（+历史 lf01 3 / lf02 0 等）。
- Shorts tab（ego 手读 19:50）：**pilot02 Shorts `LMjHyrhUyTQ` 140 视**（Public 15:21 → ~4.5h）；pilot03 Shorts `b4p-Q0ACoxE` **1**；pilot01 导流 `dOicWsnjxJk` **1**；pilot01 主 `itfn2YAx_so`（2:53 Shorts 版式）**3**（Public 11:58 → ~7.9h）。
- 时点：pilot01 主（11:58→）12h 判点 23:58 还差 ~4h；pilot02/pilot03 主 12h 在 12-18 02:11/02:03。
- 注：`yt_metrics.py` 只读 Channel content **Videos tab**；Shorts 行需在 **Shorts tab** 另读（pilot01 主片属 Shorts tab → 23:58 需手读 Shorts tab）。

### 早读段补充 · pilot02 Shorts 归因（2026-12-17 20:00；CFO D-20261217-44：Shorts 不纳入主判据、另记；参考线 Shorts 12h≥100=有信号；现 1 热 3 冷不据此判「Shorts 有量」）
- 观察（19:50 早读）：pilot02 Shorts `LMjHyrhUyTQ` **140**（30.04s，Public 15:21 → ~4.5h）；pilot03 Shorts `b4p-Q0ACoxE` **1**（28.26s，15:40）；pilot01 导流 `dOicWsnjxJk` **1**（24.0s，12:05）；pilot01 主 `itfn2YAx_so` **3**（2:53，11:58）。
- **pilot02 Shorts 与另三条的差异（归因假设，n=1 不结论）**：
  1. **闭环完整**：Hook（0–6.4s「做一条 15 秒视频，AI 要多久？/3 镜，15 到 16 分钟」）→ 产线出处（dh01）→ 完整 5 工具表（ch01 14.25s，收在「后面三组数字都从这条线出来」）→ **CTA**（4.2s「评论区说说：你最想先拆哪个工具的成本？下期见。」）；另三条无 CTA、pilot01 导流还断半句/无钩子。
  2. **CTA/互动指令**：唯一带明确评论区提问 + 下期钩子的一条。
  3. **主题/需求**：工具实测（「15 秒视频 AI 要多久」= 问句+数字，AI 工具/教程向）vs 榜单/故事；Shorts 搜索/推荐或更吃「问题+工具清单」。
  4. **标题/封面一致**：标题「…5 个工具 + 3 组真实数字」与首帧标题卡同构（问题+数字）；pilot03 标题无问句；pilot01 主 2:53 长 Shorts 可能不在 Shorts 主池。
  5. **时长不是差因**：pilot03 28.26s ≈ pilot02 30.04s，却 1 视 → 更像「结构/CTA/主题」差异而非长度。
  6. **随机性/样本**：n=1、~4.5h 读数；不据此判「Shorts 有量」、不新增放量；等 12h/48h（pilot02 Shorts 12h≈03:21、48h 12-19 15:21）再定续测。
- **收口口径（照 CFO D-20261217-44）**：主判据不变（pilot02/03 主片 12h≥30 且 48h AVD≥60s；pilot01 主版式 Shorts 另记）；主片 12h <30 → 本轮长视频试点按 D-25/D-11 收口（停、不追投），结论+归因写周报/复盘报鸣总；若 pilot02 Shorts 12h≥100 且 48h 不崩 → 作「Shorts 方向」单独报鸣总。
