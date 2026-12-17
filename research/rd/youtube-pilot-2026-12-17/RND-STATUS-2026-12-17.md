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
