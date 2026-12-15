# 12-16 建队 precheck 数据包（生产班 80e3cbce · 2026-12-15 20:19 实测；供 22:30 建队班/值班 取值）

> 只在建队前把「四槽 ready + slot5 pending」的实核数据钉死；队列文件 `content/queue/2026-12-16.json` 由 22:30 建队班（值班经理 db051b1d）写。

## 四槽（ready；全部 gate_align 1 OK / 0 FAIL，20:16 实跑）

| slot | 时点 | slug | 时长 | G4 | G5 | final（sha / size / mtime） | spec | qc |
|---|---|---|---|---|---|---|---|---|
| 1 | 08:30 | `20261216-news-sppi` | 51.38s | fails=[] | 新闻组 **17:58:43** 六项 | `content/output/20261216-news-sppi/final.mp4` / **6d059ebd**（17731746B / 17:53:13） | `content/2026-12-16/20261216-news-sppi.json` | `content/output/20261216-news-sppi/qc.json` |
| 2 | 08:30 | `20261216-insight-sweater` | 15.60s | fails=[] | 生活真相组 **15:11:15** 六项 | `content/output/20261216-insight-sweater/final.mp4` / **51d91ab3**（26646715B / 14:25:45） | `content/2026-12-16/20261216-insight-sweater.json` | `content/output/20261216-insight-sweater/qc.json` |
| 3 | 12:30 | `20261213-c19-deposit` | 16.33s | fails=[] | 搞笑组 12-13 **19:51:34** 六项 | `content/output/20261213-c19-deposit/final.mp4` / **7a59cb96**（9770984B / 19:36:57） | `content/2026-12-13/20261213-c19-deposit.json` | `content/output/20261213-c19-deposit/qc.json` |
| 4 | 18:00 | `20261214-c29-onebite` | 16.33s | fails=[] | 搞笑组 **02:23:46** 六项 | `content/output/20261214-c29-onebite/final.mp4` / **a4522807**（8831115B / 02:14:26） | `content/2026-12-14/20261214-c29-onebite.json` | `content/output/20261214-c29-onebite/qc.json` |

- 四槽均：qca=成片 sha ✓；`precheck`（入队后跑）= 应 5 可发/0 坏；`gate_align --queue` 应 5 OK/0 FAIL（含 slot5 判定后）。
- 边界如实：slot2 毛衣 = **−15 重混版**（−13.56 不合 4-insight；旧 68964193 → `final-v2-lufs1356.mp4`）；slot3 c19 = 12-13 已签未发（19:36:57 重绑 sha 7a59cb96）；slot1 SPPI 新闻（L1/≤24h 口径按新闻组交付单 `content/output/20261216-news-sppi/DELIVERY.md`）。

## slot5（pending → 23:15 判）

- `20261216-longform-02`：spec `content/2026-12-16/20261216-longform-02.json`（18:51:29；**181.30s / 31 镜 / DH 18 段 90.66s**；A′ 砍稿版；title《AI 写作能不能替人写？…》）；**无 final**（A′ 渲：dh01–09 已完 → dh10–18 续渲 → ~21:03 齐 → 超分 19m → ~21:20–24 → 装配/QC → G4 22:20–40 → G5 22:45–23:10）。
- 建队口径：**22:30 写 pending（不放 empty_slots）**；**23:15 判**：G5 签 → ready/回填 sha；未签 → **slot5 空 + `empty_slots:[5]` + 报备（All Hands+邮件）**；**不拿未签核片顶**。
- slot5 备选：空（`state/12-16-slot-plan-draft.md` 05:40 定稿：slot5 空，周三非舞日；产品部 05:30 裁定旧舞不占位）。

## 备货/池（参考）

- `buffer_scan` 20:16:04 = **23 正选 + 1 备**（approved_total 63；含 c23/c24/c25 3shot）。
- 12-17 备货 **8 条**：c23/c24/c25/c26/c27（2 镜 25.5s）+ c23/c24/c25 3shot（3×9.5s=29.0s）；**B2 c26-parcel-3shot 顺延 12-17**（spec/G0 18:50:29/stills/PASS 保留）。
- 12-15：**5/5 三平台齐**（sph 19:00 恢复补发 19:01–19:07；verify ALL_OK）；**不写「缺视频号 5 条」**。
