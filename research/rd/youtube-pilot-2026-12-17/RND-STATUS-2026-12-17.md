# R&D · YouTube 三试点状态页（2026-12-17 14:27；交新 CFO `session-bf38f703…`）

## 在线（全部发布，ego 手动上传；频道 GravityZero / UCSZVSRqRCDL1VPnAU42Bi5w）
| # | 类型 | 成片 sha / 时长 | 在线 URL | Unlisted→Public | 12h 判点 | 48h AVD 判点 |
|---|---|---|---|---|---|---|
| 01 | 3 榜单 Top5（按 CFO 裁 = **Shorts 数据点**） | dba34c4de65f / 172.7s | 主片 https://www.youtube.com/shorts/itfn2YAx_so ｜导流 https://www.youtube.com/shorts/dOicWsnjxJk（24s，12:05） | 11:54→**11:58** | **12-17 23:58** | 12-19 23:58 |
| 02 | 1 工具实测·日志摘录（长视频 3:07） | b6b790dc7eb4 / 187.58s | https://youtu.be/7xl1dWO3ypE | 14:09→**14:11** | **12-18 02:11** | 12-19 14:11 |
| 03 | 2 无脸故事（长视频 3:05） | e6761eb0e5e8 / 185.46s | https://youtu.be/uIZ6HmV9Lkw | 14:02→**14:03** | **12-18 02:03** | 12-19 14:03 |
- 判据（首轮相对基线）：**12h 播放 ≥30 且 48h AVD ≥60s → 续第 2 条**；否则停；≥100 且 AVD≥90s = 满血活。
- 12h 采集：`python3 scripts/yt_metrics.py`（ego 只读 Studio Channel content → `state/youtube-metrics.json`；**views 有，AVD 需 Studio Analytics 手读 = 未核**）；B 表见 `state/youtube-pilot-log.md`。
- 记录：`content/output/yt-pilot-0{1,2,3}-*/UPLOAD-RECORD.md`（含自检、时刻）；`state/youtube-pilot-log.md`。

## Shorts 导流（**先不发**；修后另审）
- pilot01：旧 24s（12.0–36.0，断半句/无钩子）已发 `dOicWsnjxJk` 不追溯；**已重切 0.0–26.25s**（hook 口播+dh01+完整 Top5 榜）→ `content/output/yt-pilot-01-top5/shorts-1.mp4`，待审。
- pilot02：`shorts-1.mp4` 25.87s（0–25.84s：s0 hook 答+dh01+完整 c1 工具表）；CFO 要求「25.9s 加 CTA」，待定后重切，先不发。
- pilot03：`shorts-1.mp4` 23s（63.0–86.0 开箱+雪段）旧切，需按新片重核后另审，先不发。

## 本轮返工要点（已锁进流程）
- **`refit_spec.py`**：`build_spec` 估时 vs `h3 --exact` 实出 119/124 帧失配 → 装配前按实际 clip 回填；`finalize_pilot.sh` 已串联（refit→subs（subs_wrap/v2+补 hook）→WAV 音轨重建→bed 循环→左下角标→loudnorm→whisperq ASR→拼图→Shorts）。
- **发音验收**：VoxCPM clone 会把「雪」读 xuè；改词修法（白雪/今年头一场雪/的雪）已验证；远端 whisperq ASR 对 xuè/xuě 不稳（同句不同轮不同判）→ 关键句人耳/多轮 ASR 复核；`雪→血` 15 句改词 + hook2「这是一箱白雪的故事」。
- **格式规则（CFO 20:17/D-20261217-25）**：YouTube 长视频 = >3min 竖版或 16:9；≤3min 竖版=Shorts。pilot02/03 均 >3min；pilot01 按裁作 Shorts 数据点。
- **上传注意**：等对话框 "Checks complete" 再点 Next/Save；否则上传未处理完会进 Draft（pilot03 遇到，`Resume upload` 修复）；ego 用完 `finish({keep:[]})`。

## R&D 待办
1. 12h 判点数据回填（pilot01 23:58 / pilot03 02:03 / pilot02 02:11 12-18）→ 报新 CFO；48h AVD 手读 Analytics。
2. Shorts 三条按 CFO/审查部意见重切→另审→再发（先不发）。
3. lf03/lf02 返工不在 R&D（产品部口径 → 执行会话/值班；改稿文本 `state/longform-script-fixes.md`）。

## 12h 判点排期（2026-12-17 14:37 值班口径：YouTube 12h 由 R&D 跑、不双开；平台侧 12h 值班/发布班跑）
- 已建 3 条一次性 schedule（target=本会话；到点自动跑 `yt_metrics.py` → 回填 log → 报新 CFO + 抄值班）：
  - pilot01 23:58 → `schedule-1df0f6be-9e41-4aa0-9a99-4fb599b5df70`
  - pilot03 02:03 → `schedule-4897b894-0660-45f8-88a0-d063aaf56a80`
  - pilot02 02:11 → `schedule-205bffa1-2b4a-49ed-ae99-8ea1aec0f0e3`
- ego 窗口：值班 17:50–18:00/18:10/18:45（c24 预核/核验）→ R&D 12h 在 23:58/02:03/02:11，无冲突；R&D 不跑平台侧 12h（RPPI/wrapfilm 23:05、c23 00:57、c24 06:05）。
- Shorts 不进发布队列 ✓（pilot01 0–26.25s 备；pilot02 25.9s 待 CFO；pilot03 旧 23s 待重核）。

## Shorts 上线（2026-12-17 15:21 / 15:40；审查部 15:05 另审签 → CFO 15:16 可发）
- pilot02 Shorts：`LMjHyrhUyTQ`（30.04s，`6c35d61f225a`）https://www.youtube.com/shorts/LMjHyrhUyTQ ｜ Public **15:21**
- pilot03 Shorts：`b4p-Q0ACoxE`（28.26s，`015426a98f73`）https://www.youtube.com/shorts/b4p-Q0ACoxE ｜ Public **15:40**；⚠️ Notices 列 `Other notices`，内容未核（已请审查部复核）
- pilot01：24s `dOicWsnjxJk` 在架（12:05）；重切 26.25s `fd5b2d78294e` 备审不发（CFO：不换不发）
- 下条 Shorts 规则：0–7s 静态标题卡偏长 → ≤3s 或直接进画面；desc 必带主片链接 + 完整版见主页 + CTA 问句 + AI 披露 + 来源 + #Shorts

## pilot03「Other notices」已核（2026-12-17 17:58）
- Studio Notices 列 tooltip 原文：「This video has an AI label — Based on available info, an AI label has been applied for this video. Review the disclosure to verify.」
- 六条核对：pilot01 主/导流、pilot02 主/Shorts = **No notices**；**pilot03 主（uIZ6HmV9Lkw）+ Shorts（b4p-Q0ACoxE）= AI label**（自动合成内容披露，非触达/收益/功能限制）；与 desc/片内「本视频含 AI 生成内容」一致；不追溯不删；建议 Studio「Review the disclosure」确认一次。
- 三路收口：Studio 已核；IT OAuth 修复后 API 可复核；12h 数据观察（播放 0/不进 Shorts 流/邮件 → 立报 CFO）。

## AI use 披露统一（2026-12-17 18:40；CFO D-20261217-38）
- 六条全部在 Studio「AI use」问题答 **Yes**（已逐条在编辑页核对 `Yes aria-checked=true`）：pilot01 主 `itfn2YAx_so` + 导流 `dOicWsnjxJk`；pilot02 主 `7xl1dWO3ypE` + Shorts `LMjHyrhUyTQ`；pilot03 主 `uIZ6HmV9Lkw` + Shorts `b4p-Q0ACoxE`。
- 保存后 Content 列表 Notices 列：六条均显示 **No notices（reaching viewers and earning according to your settings）**；pilot03 两片原先的自动「AI label」提示在确认 Yes 后不再以 notice 形式出现。
- 观众端是否显示 AI label：本轮未能从公开页核到（页面 body 未含 label 文案）→ **未核**；待 IT OAuth 恢复后 API 或人工无痕窗口复核。
- 今后上传即设 AI use=Yes（主片+Shorts 一致）→ 已写 `UPLOAD-SOP.md`。

## 早读（2026-12-17 19:46–19:50；非判点，12h 到点为准）
- Videos tab（yt_metrics）：pilot02 主 1 视、pilot03 主 1 视。
- Shorts tab（ego 手读）：**pilot02 Shorts 140 视**（Public 15:21→~4.5h）；pilot03 Shorts 1；pilot01 导流 1；pilot01 主（2:53 Shorts 版式）3（~7.9h）。
- 结论（早读）：主片冷；唯一有量=pilot02 Shorts。按「主片为准」判据，主片 12h≥30 预计全不过 → 已报 CFO 请裁是否把 Shorts 纳入判定/形态结论。
- 工具：`yt_metrics.py` 只读 Videos tab，Shorts 需 Shorts tab 手读；三条 schedule（23:58/02:03/02:11）prompt 已更新为「yt_metrics + Shorts tab 手读」。

## ep1 48h 判读（2026-12-18 07:27；同批 YouTube 长视频对照）
- `Jy8-NDIuU1M`（8:33，Public 12-16 05:57/06:00）：views **3**｜AVD **0:44（8%）**｜Impressions 247｜CTR 0.8%｜Suggested 66%/Channel 33%。
- 判（D-20261216-01）：**AVD<60 → 停**；已报 CFO+值班+市场部（市场部内容归因用）。记录 `state/publish-notes/ep1-48h-read-20261218.md`。

## 48h 终值（2026-12-19 15:45–15:47 手读；T+48~52h）→ 收口完成
- 主片：pilot02 主 4 / AVD **0:52（27%）**；pilot03 主 5 / AVD **1:04（34%）**（12h 4<30）；pilot01 主（2:53 Shorts 版式）9 / AVD 无字段；导流 2 → **长视频试点最终收口（停/不追投/不删）**。
- **pilot02 Shorts 170@T+48.2h 不崩**（140@4.5h→166→170；stayed 25.8%/swiped 74.2%；赞0评0）→ 12h≥100+48h不崩成立 → **D-44 单独报「Shorts 方向」**：`shorts-direction-note.md`；pilot03 Shorts 1、pilot01 导流 2 → 仍 1 热 3 冷。
- 更正：pilot01 48h 点=12-19 11:58/12:05（原排期 23:58/12-20 00:05 误）；15:45 已读；`12-20 00:10` schedule 已删。
- 记录：`state/youtube-pilot-log.md`（48h 判读+更正）、`pilot-round1-closeout-draft.md`、`shorts-direction-note.md`、`state/youtube-metrics.json`。
