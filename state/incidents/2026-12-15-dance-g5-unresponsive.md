# 事故/机制 · 2026-12-15 v14 跳舞组 G5 未签（slot5 悬置）

> 记录人：生产协调员（lead）｜时间：2026-12-15 01:35｜状态：未签，按值班经理裁定 C 执行

## 1. 事实时间线
| 时间 | 事件 |
|---|---|
| 00:41:59 | v14 `final.mp4` 14.375s 出片（卡 00:31 渲完、装配完成；motion 7.2 / −5.2dB / −14.14 LUFS / 参考音已补） |
| 00:43–00:45 | strict_qc 首跑 FAIL：spec `shots[0].line` 被填文案「我一转身就够妖娆吧」→ ASR 0.07（v13 的 line=''） |
| 00:45:49 | spec mtime；`line` 已为 `''`（**归因未定**：执行会话称读时已空、非其所改；跳舞组 inbox 无记录；值班/协调员未改） |
| 00:46:06 | strict_qc 复跑 **fails=[]** / 14.375s / motion 7.2 / −2.5? 以 qc 为准（peak −5.2dB / −14.14 LUFS）；qc_assembly 已写（sha a2617c48 / run 0045） |
| 00:47 | 协调员授权 A 并留痕（`_inbox/执行会话.md` L319，跳舞组可回滚）；同时发跳舞组会话 8886e5cf 请其确认/签 G5 |
| 00:50 / 00:52 | 值班经理两次催签（跳舞组无回） |
| 01:07 | 协调员第二次催签（附六项 + 12 帧证据路径） |
| 01:10 | 值班经理决定不冒签（代签），等主管 01:15 授权 A/B/C |
| 01:15 | 主管裁定 **C（不签）**：不代签、保签核神圣性；**15:00 仍未签 → B3 `20261213-dance-rabbit-mei-v12`（motion 8.2，已签核）顶 18:00 slot5**；v14 留作 12-16 备选；17:45 前补签且四查过可换回 |
| 01:33 | 复查：跳舞组仍未签（`human_checked=None`）；slot5 保持 pending（queue note 已写 pending_reason） |

## 2. 现状
- `content/output/20261215-dance-rabbit-mei-v14/`：final 14.375s / qc fails=[] / motion 7.2 / peak −5.2dB / −14.14 LUFS / qc_assembly ✓。
- `content/queue/2026-12-15.json` slot5 = **pending**（pending_reason：G5 未签；B3 v12 顶底=18:00 前）。
- 12-15 队列：slot1–4 ready（news-gas / 白鞋 / c21 / c22）；slot5 pending。

## 3. 证据
- `content/output/20261215-dance-rabbit-mei-v14/qc.json`（fails=[] / human None / qc_assembly）
- `content/output/20261215-dance-rabbit-mei-v14/final-frames.png`（00:45，12+ 帧）
- `state/render-orders/_inbox/执行会话.md` L319（AUTHORIZED-EDIT 留痕）
- `state/night-watch.md`（00:47 / 00:50 / 00:52 / 01:07 / 01:10 / 01:15 记录）
- 跳舞组会话 `session-8886e5cf-8dd7-4491-a2e7-9778d00c81af`：不在 working（三次催签无回）

## 4. 裁定与时限（主管 01:15）
- 不代签（G5 六项由组签；协调员/值班不代签）。
- **15:00 判定线**：仍无签 → 切 B3 `v12` 顶 slot5（motion 8.2，已签核）；v14 留 12-16 备选。
- 17:45 前若跳舞组补签且四查过 → 可换回 v14（避免 18:00 临门切换）。
- 20:00 预备段 / 12-16 备货：c28/c29 是 12-14 生产批、进池不进 12-15 队列；12-16 备货另补。

## 5. 待办
- [ ] 15:00 判定（协调员/值班）：未签 → 队列切 v12；已签 → 回填 v14 slot5 ready。
- [ ] 05:40 例会：把「组签失效/组不在线」当机制议题（是否设代签+24h 复盘授权规则）。
- [ ] 追问 v14 spec line 修改归因（00:45:49）。
