# 12-30 B#2 A/B + 集2 完播/AVG/留存补采（2026-12-31 20:45，IT）

> 口径：12-30 三发 sph 于 **12-31 13:10–13:13 补发成功**；补采用 `sph_stats_api.py --days 10 --curves`（20:43，25 条）→ `import_sph_api.py --json`（videos_new 1 / metrics 25 / curves 25）→ `sync_company.py`（updated 122）→ `check_12h.py` 现显示完整。
> ⚠️ clipKey（发布回执）≠ sph API `object_id`：A clipKey 15088779055285800159 ↔ API object_id 15088779232562515980（按 create_time/标题对齐）；B 15088779621251026138 ↔ 15088779827428200448。

## sph（12-31 20:43 采；补发后 ~7.5h）
| slug | 标题 | sph 补发 | 播放 | 完播率 | 均播 | 1s / 2s / 3s / 5s 留存 | 时长 |
|---|---|---|---|---|---|---|---|
| 20261230-news-b2-A | 租房的人注意：抵税只多 150 欧 | 13:10:56 | **238** | **5.44%** | **15.18s** | 88.2 / 76.4 / **64.7** / 41.1 | 39s |
| 20261230-news-b2-B | 1 月 1 日起，租房抵税 1,150 欧 | 13:12:07 | **235** | **1.70%** | **8.73s** | 87.6 / 75.2 / **62.8** / 38.0 | 39s |
| 20261230-remake-jike-ep2 | 季可 集2《出门》 | 13:13:30 | **155** | **1.29%** | **7.42s** | 88.5 / 76.9 / **65.4** / 42.3 | 40s |
- 对照 20:30 前 `check_12h`（A 206 / B 149 / 集2 125，完播 None/AVG None）→ 现 A 238/5.44%/15.2s、B 235/1.70%/8.7s、集2 155/1.29%/7.4s。
- 3 秒留存均 62–65%（**<45 未过线**口径仍在）；A 均播/完播明显高于 B/集2（15.18s vs 8.73/7.42；5.44% vs 1.70/1.29）。

## dy/xhs（已跑采集，但完播/AVG 无源）
- 20:47 `bash scripts/collect_video_stats.sh douyin,xhs` → **douyin 141 / xhs 130 条导入**（20:51 done；EXIT=0；补采不发日报）。
- **videostats.db 全表核**：channels 139 / douyin 141 / xhs 130 的 `full_view_rate`、`avg_view_s`、`finish_5s_rate`、`avg_watch_s` **全为 NULL**（仅 youtube avg_view_s 44 条有值）→ **现有采集器对 dy/xhs 不产出完播/AVG**，不是漏采；`/api/company` 的 completion_rate/avg_view_s 现由 sph 补发后提供（sync_company updated 122）。
- 如 CFO 要 xhs 单条完播：可用 rnote（$0.01/0.02 per note，需批）；**douyin 无通路**。12h/48h 判定以 sph 完播为准即可（12h 补核 01-01 09:00 / 48h 补核 01-02 13:30）。

## 12-27 s4 猫 72s（TITLE×3）→ 已修且已重试成功
- **根因**：sph API 单分片上传上限 5MB → `publish_sph_api` 单分片（BlockSum=1）对 76MB/72s 成片 `PART_FAIL 404 -5202037`；旧压缩 11.35MB 仍 >5MB → 必失败；回退浏览器转码/封面超时 → 发表未生效 **NOT_SUBMITTED**；旧 `detect_reason` 把含 "title" 字段的输出误判 **TITLE**（12-31 已修，`publish_all.py` 现在认 NOT_SUBMITTED）。
- **修复**：`scripts/sph_shrink.py` 阶梯压缩（720p 10.83 → 540p 4.89 → **480p crf30 3.21MB** ≤4.6MB/<5MB）。
- **重试结果**：20:15:13 `publish-all-2026-12-27-slot4.log` GATE PASS → SPH_API_SHRINK → 20:16:07 3.21MB → sph 新条目 `15088993638172921861`《哎呀我滴妈》（create 12-31 20:16；read 0 数据待采）→ **13 条 sph 全部补齐**（12 早补 + 猫 20:16）。
