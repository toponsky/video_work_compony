# YouTube 新类型长视频试点日志（D-20261216-13）

> 2026-12-17 14:22 CFO 交接：新 CFO `session-bf38f703-44e4-4355-978f-4e2084ad5fd1`；R&D 已改报新 id。状态页：`research/rd/youtube-pilot-2026-12-17/RND-STATUS-2026-12-17.md`

> 首轮判死线（相对基线）：**12h 播放 ≥30 且 48h AVD ≥60s → 续第 2 条；否则停**；≥100 且 AVD≥90s 为满血活（等频道基础后再启用 100）。
> 类型：1 工具实测（实录替代）｜2 无脸故事｜3 榜单 Top5

| 序号 | slug | 类型 | 状态 | 发布 | URL | 12h 播放 | 48h AVD | 判定 |
|---|---|---|---|---|---|---|---|---|
| 01 | yt-pilot-01-top5 | 3 榜单 | **已发布 + Shorts**（sha dba34c4d/172.7s；主片 Public 11:58；Shorts 导流 24s Public 12:05；重切 26.25s 备审不发） | 2026-12-17 11:58 / Shorts 12:05 | https://www.youtube.com/shorts/itfn2YAx_so ｜ https://www.youtube.com/shorts/dOicWsnjxJk | **12h 精确点未核（调度延迟）**；T+19.2h=**3**（主片 Shorts 版式）｜导流 1 | 12-19 15:45 手读（T+51.8h）：主片 **9**｜导流 **2**；AVD n/a（Shorts 无字段，未核） | **不达**（主片 9<30；导流/主切<100；Shorts 版式另记） |
| 02 | yt-pilot-02-tools | 1 工具实测（日志摘录） | **已发布 + Shorts**（主片 b6b790dc/187.58s Public 14:11；Shorts 30.04s 6c35d61f Public **15:21**） | 2026-12-17 14:11 / Shorts 15:21 | https://youtu.be/7xl1dWO3ypE ｜ https://www.youtube.com/shorts/LMjHyrhUyTQ | **12h 精确点未核（调度延迟）**；T+17.0h=**4** | 12-19 15:45 手读（T+49.6h）：主片 **4**｜**AVD 0:52（27%）**；Shorts **170**（stayed 25.8%/swiped 74.2%，AVD 无字段） | **不达→停**（主片 4<30；AVD 52s<60s）；**Shorts 另记：170@T+48.2h 不崩（166→170）→ 12h≥100+48h不崩成立 → 单独报「Shorts 方向」** |
| 03 | yt-pilot-03-snow | 2 无脸故事 | **已发布 + Shorts**（主片 e6761eb0/185.46s Public 14:03；Shorts 28.26s 015426a9 Public **15:40**；Notices 列 Other notices 未核） | 2026-12-17 14:03 / Shorts 15:40 | https://youtu.be/uIZ6HmV9Lkw ｜ https://www.youtube.com/shorts/b4p-Q0ACoxE | **12h 精确点未核（调度延迟）**；T+17.1h=**4** | 12-19 15:45 手读（T+49.7h）：主片 **5**｜**AVD 1:04（34%）**；Shorts 1（stayed 0%/swiped 100%） | **不达→停**（主片 5<30；AVD 64s≥60s 但 12h 不达）；Shorts 1 冷 |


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


## 12h 判点补采（2026-12-18 07:12；**schedule 延迟：23:58/02:03/02:11 未在点触发，07:10 批量送达**）
- **说明**：三条 schedule 均在 07:10 才送达 → **12h 精确点记「未核（调度延迟）」**（已转 IT/开发部查 DSH 调度）；07:12 用 ego 手读 Studio（Videos+Shorts tab）得 T+17~19h 读数；`yt_metrics.py` 两次因 ego 被采集会话占用失败（rows=0 写 error）；数据另存 `state/youtube-pilot-12h-late-20261218.json`。
- **读数（captured 07:12 Dublin 12-18）**：
  - pilot01 主 `itfn2YAx_so`（2:53 Shorts 版式，T+19.2h）**3**；导流 `dOicWsnjxJk`（24s，T+19.1h）**1**
  - pilot02 主 `7xl1dWO3ypE`（3:07，T+17.0h）**4**；Shorts `LMjHyrhUyTQ`（30.04s，T+15.9h）**166**（19:50 早读 140@4.5h）
  - pilot03 主 `uIZ6HmV9Lkw`（3:05，T+17.1h）**4**；Shorts `b4p-Q0ACoxE`（28.26s，T+15.5h）**1**
- **判定（D-20261216-13 / D-20261217-44）**：
  - 主片 12h≥30：**均不达**。依据：播放单调不减，当前 T+17~19h 仅 3–4 视 → 12h 读数必 ≤ 当前 <30（**无需精确 12h 点亦确定不达**）；pilot01 主片为 Shorts 版式另记（3<30）。
  - → **本轮长视频试点（3 类）按 D-25/D-11/D-44 收口：停、不追投、不删**；结论+归因写周报/复盘报鸣总。
  - **Shorts 另记（参考线 12h≥100=有信号，不纳入主判据）**：pilot02 Shorts 4.5h 已 140、T+15.9h 166 → **12h≥100 成立**；pilot03 Shorts 1、pilot01 导流 1、pilot01 主 3 → 冷。→ **pilot02 Shorts 待 48h（12-19 15:21）不崩 → 作「Shorts 方向」单独报鸣总**；不新增放量、不自行续量。
  - **48h AVD**：主片 12-19 14:03/14:11（pilot01 23:58）→ Studio Analytics 手读；**未核不猜**（未到点先标未核）。

### 工具状态注记（2026-12-18 07:19）
- `state/youtube-metrics.json` 现为 error 状态（07:11/07:13 两次 `yt_metrics.py` 均 rows=0：ego 被 `videostats-youtube`/`sph-check`/`sph-apipre` 采集/发布 space 占用，R&D 的 space 被结束）；**本日 12h 补采数据以 `state/youtube-pilot-12h-late-20261218.json` + 本 log 为准**；待 ego 空闲后重跑 `yt_metrics.py` 恢复正常文件。

## 早读 2（2026-12-18 08:04–08:05，T+18h；非 48h 判点，AVD 为早读数）
- **Insights AVD 读法验证**：`https://studio.youtube.com/video/<id>/analytics/hub_overview` → 页面文本「Average view duration · Since published」；**主片（Videos tab）有 AVD；Shorts（pilot01 主 2:53、导流、pilot02 Shorts、pilot03 Shorts）Insights 无 AVD 字段**（只有 Views/engaged）→ Shorts AVD 记「未核（Shorts 无 AVD 字段）」；Shorts「48h 不崩」以 views 轨迹判（pilot02 Shorts 166@T+15.9h → 12-19 15:21 复核）。
- 早读（08:04–08:05）：
  - pilot02 主 `7xl1dWO3ypE`：views **4**，**AVD 0:52（27%）**（T+17.9h）
  - pilot03 主 `uIZ6HmV9Lkw`：views **4**，**AVD 1:10（37%）**（T+18.0h）
  - pilot01 主 `itfn2YAx_so`（2:53 Shorts）：views 3，AVD n/a；导流 `dOicWsnjxJk`：views 1，AVD n/a
  - pilot02 Shorts `LMjHyrhUyTQ`：views **166**，AVD n/a；pilot03 Shorts `b4p-Q0ACoxE`：views 1
- 说明：**早读不作 48h 判**；48h 点（12-19 14:03/14:11/15:21/23:58；12-20 00:05 导流）按 schedule `12-19 15:45` / `12-20 00:10` 复读 AVD+views 并判（主片 12h 已不达 → 48h 仅补 AVD/归因；AVD 未核不猜）。

### ego space 被清根因（2026-12-18 08:40，开发部定位；R&D 备注）
- `sph_api_precheck.py` finally 调 `ego_spaces.py --close --keep sph-login-qr` → 会清掉**所有 agent space**（含 R&D 手读 space 与在飞发布 space）；`daily_publish.fanout_platforms` 同样全量 `--close`。→ 今晨 07:11–07:26 我建 `youtube-12h`/`yt-*` 后即失、`yt_metrics.py` rows=0 与此一致。
- 开发部补丁中（按前缀清理 + 保护在飞前缀）；**R&D 已请求把 `youtube-`/`yt-` 前缀也纳入保护**。48h 读点（12-19 15:45 / 12-20 00:10）若 space 被杀 → 重试或直接 Insights 手读；数据以手读快照为准。

### ego 保护收口（2026-12-18 09:00）
- 开发部 `4803e65`：根因修复（`sph_api_precheck` 按前缀清 + `ego_spaces --close` 保护在飞前缀 + 测试 5/5+12/12）；证据 `state/incidents/2026-12-18-cc-hotpot-dy-task-space-closed.md`。
- R&D 手读保护：`d002b22`（DSH OOM 线提交，含 `ego_spaces.py`：`RD_PROTECT=["youtube-","yt-","yt_"]`、`--include-rd`、含 `--force` 也保护）+ R&D 补回归测试 **`aa332ba`**（`test_rd_protect_in_global_close`；guard 6/6、false_alarm PASS，均 push）。
- → 48h 读点（12-19 15:45 / 12-20 00:10）R&D `youtube-*`/`yt-*` space 不再被全局 `--close` 误杀；R&D 仍 `finish({keep:[]})` 自清、不跑 `--include-rd` 清别人。


## 48h 判读（2026-12-19 15:45–15:47 手读；T+48~52h；ego free、无冲突）
- 来源：`yt_metrics.py`（Videos tab，15:45:26，30 行 → `state/youtube-metrics.json`）+ ego 手读 Shorts tab + Insights `/video/<id>/analytics/hub_overview`；ego space `youtube-48h`/`youtube-48h-avd` 已关。
- **读数**：
  - pilot01 主 `itfn2YAx_so`（2:53 Shorts 版式）**9**（12h 时 3；T+51.8h）；导流 `dOicWsnjxJk` **2**；AVD 无字段（Shorts）→ 未核；engaged：stayed 100%/swiped 0%（n 极小）
  - pilot02 主 `7xl1dWO3ypE` **4**（12h 时 4）；**AVD 0:52（27%）**（早读 08:04 同为 0:52）
  - pilot03 主 `uIZ6HmV9Lkw` **5**（12h 时 4）；**AVD 1:04（34%）**（早读 08:04 1:10）
  - **pilot02 Shorts `LMjHyrhUyTQ` 170**（12h 时 166；4.5h 140）→ **不崩**；engaged：**stayed to watch 25.8% / swiped away 74.2%**（AVD 无字段 → 未核）
  - pilot03 Shorts `b4p-Q0ACoxE` 1（engaged：stayed 0%/swiped 100%）；pilot01 导流 2
- **判定（D-20261216-13 / D-44）**：
  - 主片：pilot02 主 4<30、AVD 52s<60s → **不达→停**；pilot03 主 5<30、AVD 64s≥60s（AVD 过线但 12h 不达）→ **不达→停**；pilot01 主（Shorts 版式另记）9<30 → 不达。→ **长视频试点收口结论不变：停、不追投、不删**。
  - **Shorts 另记（参考线 12h≥100；48h 不崩）**：**pilot02 Shorts：12h≥100 成立（4.5h 140）+ 48h 170 不崩 → 成立**；pilot01 主 9、导流 2、pilot03 Shorts 1 冷 → 仍 **1 热 3 冷**。→ 按 D-44 **单独报「Shorts 方向」**（素材：`research/rd/youtube-pilot-2026-12-17/shorts-direction-note.md`）；不新增放量、不自行续量。
  - 48h AVD：主片已读（pilot02 0:52 / pilot03 1:04；pilot01 主 Shorts 无字段=未核）；**不猜**。

### 更正（2026-12-19 15:50）· pilot01 48h 点
- 正确：pilot01 主 48h 点 = **12-19 11:58**（Public 12-17 11:58 + 48h）、导流 = **12-19 12:05**；此前排期误写为「12-19 23:58 / 12-20 00:05」（多算 12h）。
- 已按 15:45 手读（主 9 / 导流 2；T+51.8h，已过 48h 点 ~4h）；**原 `12-20 00:10` schedule 已删除**，不重复读；上文 49/61/65/70 行的「23:58/12-20 00:10」为历史排期原文，以此更正为准。

## D-20261219-07 执行（Shorts 方向 1 条小试；2026-12-19 15:52）
- 裁定：长视频收口维持；Shorts 方向 D-44 触发成立（仅方向信号 n=1，报鸣总知悉）；**批 1 条小试**（仅验证、不设先例）；零新增 GPU/现金/不新拍；先审后发（审查部 ≤15min 另审）；排 12-20 后；**今日不启动**（DeepSeek 12-19 15.07/15 超限）；观察线 12h≥100、48h 不崩、stayed≥25%、评论>0；n≥2 才报方向成立；鸣总叫停则停。
- **已出 1 页方案待 CFO 核**：`research/rd/youtube-pilot-2026-12-17/shorts-trial-01-proposal.md`
  - 选片：ep1 账本 `final.mp4`（sha 8938412a；1080×1920@24；已含内嵌字幕+左下 AI 角标；G5 已签）——与 winning Short 同题族不同问题，测结构可复制性（n=2）
  - 剪法：6 段拼接 **28.58s**：ep1 0.00–3.00（标题卡=问题+数字首帧）→ 22.00–27.17（答案 0.22 元）→ 110.50–115.67（561 秒/镜）→ 187.21–193.08（$0.0444/张）→ 251.64–256.80（$0.02/词）→ pilot02 177.65–181.85（CTA 尾卡+VO 4.20s）；零新卡/新 TTS/新字幕/新拍
  - 标题拟 `AI 做短视频，一条到底花多少钱？30 天账本：0.22 元 + 3 笔隐形成本`；desc 带主片 `Jy8-NDIuU1M`+CTA 问句+来源+AI 披露+#Shorts
- 状态：**等 CFO 回「放行 / 换备选（pilot02 翻车二剪）/ 不试收口」**；不放行不动素材、今日不剪不发。

## D-07 放行与排期（2026-12-19 16:00；CFO 已核 ep1 8938412a + 6 段剪法 28.58s）
- 条件：① 先送审查部另审（旧片复用重签：新 sha/28.58s/内嵌字幕/角标/数字 0.22·561·$0.0444·$0.02 不改数/CTA/audio_gap）；② 签后 Unlisted→自检→Public；**发布时点 = 12-20 20:00–20:30**（未就绪 → 12-21 12:30；避开 12-20 18:00 视频号档与 23:30 夜班、不占发布班）；③ **今日（12-19 超限）不启动**，12-20 起做、≤2 轮会话；④ 观察线 12h≥100 / 48h 不崩 / stayed≥25% / 评论>0；n≥2 才报方向成立；鸣总叫停则停；备选 pilot02 二剪不启用。
- 已建 3 条 schedule（本会话）：`schedule-4dcdb76d…` **12-20 09:30** 剪辑+自检+送审查部；`schedule-a513def2…` **12-20 19:50** 发布窗口 20:00–20:30；`schedule-7931aa0c…` **12-21 12:10** 兜底 12:30。
- 目录拟：`content/output/yt-pilot-shorts-trial-01/`（final.mp4 / shorts-trial-01-qc.md / shorts-sign.md / UPLOAD-RECORD.md）。
- 今日不动素材、不剪不发。

## Shorts 小试 01 · 剪辑完成并送审（2026-12-20 09:30–09:35）
- 成片：`content/output/yt-pilot-shorts-trial-01/final.mp4`｜**sha256_12 `ec29bd748c8f`**｜**28.625s**｜1080×1920@24｜5.38MB；6 段 = ep1 0–3.00/22.00–27.17/110.50–115.67/187.21–193.08/251.64–256.80 + pilot02 177.65–181.85（CTA）；理论 28.58s→实测 28.625s（帧对齐）。
- 自检：audio_gap **0.01s**｜vo_qc **PASS**（−16.0 LUFS / TP −2.1 / 静音 0.0%）｜ASR 远端 medium：0.22/561/0.0444/0.02 全对、CTA 完整、无截句（「不含机时→不含计时」「单镜→单净」「LinSeek→Linsig」「rnote→R-Note」为同音/专名偏差，原片音轨原样）；抽帧 `check-frames-contact.png`/`check-subs-boundary.png`：切点无半句/残字、左下 AI 角标全程、内嵌字幕原样。
- **送审查部另审** 09:34（`session-9a82955c…`）：请判 ① [1]/[4]/[2]/[3] 脚注编号上屏（ep1 原片已签「脚注编号保留」；desc 已补 [1]-[4] 对照；若要求去 [N] → 重烧 6 段字幕 CPU ~10min、改发 12-21 12:30）；② 片头卡含「长口播 12-15」字样（原片卡原样）。回：签或打回。
- 签后 Unlisted→Public **20:00–20:30**（未就绪→12-21 12:30）；`UPLOAD.md`、`shorts-trial-01-qc.md` 已备。

## Shorts 小试 01 · 上传与自检（2026-12-20 09:38–09:45）
- 审查部 09:40 签（sha ec29bd748c8f；条件：desc 带 [1]–[4] 脚注对照 + 标题卡「长口播 12-15」注记接受）。
- **Unlisted 预传 09:42**（ego 手动；Checks complete 115s）→ id **`-eR68LIAiAc`**｜URL **https://www.youtube.com/shorts/-eR68LIAiAc**；title `AI 做短视频，一条到底花多少钱？30 天账本：0.22 元 + 3 笔隐形成本`；desc 含主片 `Jy8-NDIuU1M`+「完整版见主页」+「评论区说说：你最想先拆哪笔账？」+ 来源 + [1]–[4] 对照 + AI 披露 + `#Shorts`；tags `AI短视频成本, AI视频制作, 短视频成本, 账本, AIGC`。
- **AI use=Yes**（09:43 核对 Yes=true 并保存）→ **观众端 AI 标识已核=显示**：watch 页 channel 名旁「AI」chip + 播放器左上「AI 生成」（此前 6 条「观众端未核」可参照，待 API/无痕复核）。
- Unlisted 自检 09:43：`dur=28.641s`、readyState=4、可播 0→3.07s；截图 `check-watch-unlisted.png`；ego space 已关。
- **Public 待 20:00–20:30**（19:50 schedule 执行；未就绪→12-21 12:30）；发布后建 12h（12-21 08:00–08:30）/48h（12-21 20:00–20:30）观察点；回 CFO+审查部+值班；不占 12-20 队列表。

## Shorts 小试 01 · 已 Public（2026-12-20 20:00:10；窗口 20:00–20:30 内）
- **URL https://www.youtube.com/shorts/-eR68LIAiAc**（id `-eR68LIAiAc`；sha ec29bd748c8f；28.625s）；Public 保存 **20:00:10**；20:00:22 核 `Public | Published | 1 view`；watch 可播、title/desc 一致、观众端「AI」chip + 左上「AI 生成」；截图 `check-watch-public.png`。
- 观察：**12h 判点 ≈ 12-21 08:00–08:30**（12h≥100；stayed≥25%；评论>0）；**48h ≈ 12-21 20:00–20:30**（views 不崩；评论>0；stayed≥25%；Shorts 无 AVD 字段=未核）；n≥2 才报方向成立；鸣总叫停则停；不新增放量。
- 已报 CFO/审查部/值班（20:02 一行）；ego space 已关；`12-21 12:10` 兜底 schedule 转为「若已发→只核对」。

### 小试 01 · 排期清理（20:03）
- 已发（Public 20:00:10）→ **`12-21 12:10` 兜底 schedule 已删**（无未发风险）；保留观察点：`12-21 08:20` 12h（`schedule-a4e68afe…`）、`12-21 20:20` 48h（`schedule-61378290…`）。


## Shorts 小试 01 · 12h 判点（2026-12-21 08:20–08:21 手读；Public 12-20 20:00:10 → T+12.3h）
- **读数**（Studio Content→Shorts tab 行 + Insights `hub_overview`）：
  - **Views 511**（Insights since published=511；Content 行 08:21=508；Views 图：510 / 340 / 170 分桶；**Watch time 1.0h**；**Subscribers +2**）
  - **How viewers engaged：Stayed to watch 30.4% / Swiped away 69.6%**；**Likes 0；Comments 0**（Content 行 `508 | 0`）
  - AVD：**Shorts 无字段 → 未核**（不猜）
- **判（观察线：12h≥100 / stayed≥25% / 评论>0）**：**12h≥100 ✓（511）**｜**stayed≥25% ✓（30.4%）**｜**评论>0 ✗（0）**；likes 0；subs +2。
- **对照**：pilot02 Shorts 12h 166 → 48h 170（stayed 25.8%）；pilot01/03 Shorts 1–9；同结构第 2 条（ep1 账本题）**12h 511 = pilot02 同点 166 的 ~3.1×** → **n=2 候选成立（12h 侧）**；待 **48h（12-21 20:20）不崩** → 报 CFO/鸣总判「Shorts 方向」；**不新增放量、不批量**；评论仍 0（CTA 未转化，两片均 0）→ 归因里注明。
- 记录：`UPLOAD-RECORD.md`（12h 段）、`shorts-direction-note.md`（更新 n=2 候选）。


## Shorts 小试 01 · 48h 观察（2026-12-21 20:21–20:22 手读；Public 12-20 20:00:10 → T+48.3h）
- **读数**（Studio Shorts tab + Insights）：**48 hour views 513**（Views since published 512；Content 行 503@20:22，平台回算波动）；**Watch time 1.0h**；**Subscribers +2**；**Stayed to watch 30.3% / Swiped 69.7%**；**Likes 0 / Comments 0**；流量来源 **Shorts feed 97% / YouTube search 1% / Other 0%**；AVD 无字段=未核（Watch 1.0h ÷ ~512 视 ⇒ 粗算 ≈7s，非 Studio AVD 字段，仅注记）。
- **判（观察线）**：**views 不崩 ✓**（12h 511 → 48h 512–513，基本持平/微增；对照 pilot02 Short 12h 166→48h 170→今 171）；**stayed≥25% ✓（30.3%）**；**评论>0 ✗（0）**；likes 0。
- **n=2 条件**：**12h≥100 ✓ + 48h 不崩 ✓ → 同结构第 2 条复现成立（n=2）**；两片（pilot02 Short 170/48h、本试 512–513/48h）均为 30s 闭环 + 问题数字标题 + 工具/成本题族，Shorts feed 97% → **由 CFO/鸣总判「Shorts 方向」**；R&D 只报数+归因；**不新增放量、不批量、不自行续量**；鸣总叫停则停。
- 归因：结构可复制（n=2）；**评论 0/赞 0 两片皆然**（CTA 未转化；观看靠 Shorts feed 推送、stayed ~30%）；ep1 长视频 3 视 vs 本 Short 512 视 = 同素材同数字，形态差 170× → 归因指向「形态/结构/标题+CTA 尾卡」而非题材/数字。
- 记录：`content/output/yt-pilot-shorts-trial-01/UPLOAD-RECORD.md`（48h 段）、`shorts-direction-note.md`（更新为 n=2）。


## D-20261221-08 收口（2026-12-21 20:30）= YouTube 本轮全线程收口
- **裁定**：① **报「Shorts 方向（分发/播放侧）成立 n=2」**；**互动侧不成立**（评论 0/赞 0 两片一致、stayed ~30%、subs +2/片）→ 不称互动/转化成立；② **小试 1 条收口（D-07）**；**R&D 不新增放量/不批量/不自行续量**；③ 若续：**1 条/周、先改 CTA 话术/评论钩子（A/B）**、不加量、0 新 GPU/现金（旧片复用）、需 CFO+审查部批；**待鸣总一句；鸣总叫停则停**；④ CFO 21:30 日报报鸣总。
- **本轮 YouTube 全线程**：长视频试点（ep1 8:33 + pilot01/02/03 主片）**收口**（停/不追投/不删）；**Shorts 方向（分发/播放侧）n=2 成立**（pilot02 Short 166→171；小试01 511→513；stayed 30.4%→30.3%；Shorts feed 97%）；**互动侧不成立**（评论/赞 0 两片一致）；小试 01 收口。
- 观察 schedule 全部执行完（无待跑）；R&D 不再自动续量；后续动作等 CFO/鸣总。

## 长尾复核（2026-12-25 10:16 手读）→ Shorts 脉冲式、48h 后走平
- 小试 01 `-eR68LIAiAc`：12h 511 → 48h 513 → **5d 505**（评论 0）；pilot02 Short `LMjHyrhUyTQ`：12h 166 → 48h 170 → **8d 175**（评论 0）；pilot03 Short 1、pilot01 导流 2（8d 不变）。
- 判读：推流集中头 48h、之后走平（平台回算波动级）→ **Shorts 分发=脉冲式（单条 ~500 视级），非长尾**；互动 0 未解。当前主线=翻拍（D-20261223-05）→ Shorts 线维持收口、不新增放量；供 CFO/鸣总裁。

## 长尾终确认（2026-12-29 10:18 手读）
- 小试 01 `-eR68LIAiAc` **505**（12-25 同 505；48h 513）；pilot02 Short `LMjHyrhUyTQ` **175**（12-25 同 175；48h 170）；pilot03 Short 1、pilot01 导流 2；评论/赞 0。
- 读：**48h 脉冲后 4 天零增长（8–12 天长尾=0）** → Shorts 仅「零成本脉冲曝光/测试」工具，非增长引擎；当前主线=翻拍 → **本线维持收口、不新增放量**；R&D 无待跑。
