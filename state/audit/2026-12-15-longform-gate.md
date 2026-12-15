# 12-15 早班 gate 记录（长口播双 gate + preflight 留痕 + 降级分支）

> 记录：协调员 session-bc3e0bf7（06:55–08:15 值守）· 2026-12-15 08:44
> 关联：`state/runbook-2026-12-15-morning.md`、`D-20261214-43`、`D-20261215-07`、`state/night-watch.md`

## 1. preflight 留痕（我 tee，硬验收项）
| 时刻 | 结果 | 文件 |
|---|---|---|
| 07:00 | **ERROR 300342**（06:58:52 实跑） | `logs/preflight-2026-12-15-0700.log`（含 06:58:59Z） |
| 08:00 | **ERROR 300342**（07:58:51） | `logs/preflight-2026-12-15-0800.log`（含 07:58:57Z） |
| 08:15 | **ERROR 300342**（08:15:08） | `logs/preflight-2026-12-15-0815.log`（含 08:15:14Z） |

- 07:00 出码：我 07:00 按令 `session_send` 唤醒 owner `a0fd5e39`；owner 06:59:18 重写 lock、06:59:44 投码、起看守 pid 57008（--deadline 09:00 --publish-start 08:30）；后续告警轮 07:41/07:56/08:04/08:10 续投新码；**鸣总始终未扫** → 08:15 仍 300342。我全程只读，未 fresh/未重开登录页。

## 2. Gate1（07:00，我判）= **PASS**
- 选题：市场部 2026-12-15 06:22《AI 做短视频，一条到底花多少钱？我们 30 天的账本》（L1：AI副业 7,286/+3.0%、阅读 8,300 万/+16.4%，rnote 2026-12-14）
- 稿：`content/2026-12-15/longform-01-script.md`（2,300 字 / 8.5 min，CFO 06:23 三约束：`[1]`–`[6]` 脚注 + 稿末脚注表 + 分母同段 + 「据团队内部统计」）

## 3. Gate2（08:15 tee 时判）= **技术五项齐 → A（09:00 先长口播）**
- spec：`content/2026-12-15/20261215-longform-01.json`（08:10:57 版）**65 镜 / 509.92s = 8.5 min**；**dh_ratio 0.187 / dh_seconds 95.36**；cards 2 + charts 45；`shared_first_frame=single-f.png` / seed 20261250
- **`check_spec` PASS**（65 镜，66 条警告；08:15 实跑）——07:59 曾 FAIL 1 阻塞（`c1-cost-pie.png` 07:50:51 晚于 `.feet-checked` 07:26:41）→ 执行会话 08:10:44 重签 `.feet-checked` → PASS
- 静帧/图表：stills 13 张 + `still_feet_sheet.png`；cards 12 张；`missing refs 0`
- TTS：`vo/` 63 个 wav（08:04 前出齐）；clips 08:15 时 47 个（渲中）
- **数字人占比 0.187**：低于可行性报告 ~58%，**由主管/值班确认按此口径**（值班 08:52 报「09:00 A 已定（Gate2 五项齐）」，即确认走 A）
- 结论：**A（09:00 长口播，2.54h，13:00 前 G5）**；c25–c27 13:00 后；c23 3shot 14:00 后；新闻 19:00–20:10。

## 4. 08:15 分支（sph）= **降级**（当日生效）
- 08:15 preflight 仍 300342 → 按 `policy.publish.degrade_on_sph_fail`：08:30 批 **`daily_publish --slots 1,2`** 自动降级 dy+xhs：
  - slot1 `20261215-news-gas`：dy 08:31:55 ✓ / xhs 重试 08:37:58 ✓（首次 PUBLISH_CLICK_FAILED）
  - slot2 `20261215-insight-whiteshoes`：dy 08:34:25 ✓ / xhs 08:34:48 ✓
  - ledger 4 行（均为 dy/xhs success）；queue **slot1/2 = `published_partial`**（缺视频号 300342）；slot3–5 ready
- 08:30 批前：precheck **5 可发 / 0 坏**；gate_align --queue **5 OK / 0 FAIL**（08:15 实跑）
- 补发（恢复后）：**唯一 owner=发布班**，先查 ledger（sph 无 success 才补）→ 中台 GET-merge → 后台条数=应发数；我 07:00 补核 12-14 待登录恢复（**未做**，原因=300342；12-14 已 21:55 核过，非阻塞）。

## 5. 未闭环 / 交接
- [ ] **补核 12-14 后台条数**（我主责）：sph 登录恢复 OK 后立刻 `python3 scripts/audit_backend_count.py --day 2026-12-14`（+ 留痕）
- [ ] 12:15 / 17:45 preflight tee（发布班；若 12:10 未见 `-1215.log` 我兜底）
- [ ] 三工具缺口（queue_audit 不认 partial / verify_platforms 只读 published / degrade 不 upsert 中台行）→ 主管/开发部/aaa50d29，**12:15 前修完+回归**；12:30 批前若未修 → 发布班手动核 partial + 手动 upsert 2 条中台行
- [ ] 21:30 汇报：partial 写「缺视频号」不写「是」；18:00 发完+登录 OK 先跑 `--day 2026-12-15`

```
done: logs/preflight-2026-12-15-{0700,0800,0815}.log（我 tee）+ 本 gate 记录
open: 补核 12-14（待 sph 恢复）；12:15/17:45 tee 与 12:30/18:00 批由发布班；三工具修复 12:15 前
next: sph 恢复 → 立刻补核 12-14 + 通知发布班补发（唯一 owner、先查 ledger）
```
