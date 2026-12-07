---
name: sph-stats
description: >-
  抓取微信视频号后台的详细数据并入库：播放、完播率、平均播放时长、推荐、喜欢、评论、分享、关注，
  以及每条视频的「观众留存趋势」曲线（像素还原成 0–100% 的数值序列）。
  用于每日复盘、判断爆款/哑火原因、给内容迭代提供依据。
---

# 视频号数据抓取

> 发布请用 `sph-api-publish`；本技能专注数据采集与兜底方案。

把视频号后台的明细数据抓下来，写进 Pi 数据中台（`192.168.178.132:8080`）的 SQLite。

## 前提

- ego lite 的 `Profile 2`（视频号「明天无云」）**已登录**
- Pi 可 SSH：`pi5@192.168.178.132`
- 本地有 `ffmpeg`、`python3`、`PIL`


## 首选：统计 API（2026-11-27 起）

比 UI 抓取可靠得多，一次拿全：完播率、平均播放时长、播放/赞/评论/转发/关注、**秒级留存曲线**。

```bash
python3 scripts/sph_stats_api.py --days 7 --curves   # 抓
python3 scripts/import_sph_api.py                    # 入库
```

接口（POST，Cookie 从 ego 现取）：

| 接口 | 作用 |
|---|---|
| `/micro/statistic/cgi-bin/mmfinderassistant-bin/statistic/post_list` | 逐条视频指标 |
| `.../get_feed_lost_rate` | 单条留存曲线（按秒） |

`post_list` 关键字段：`objectId`（feedId）、`exportId`、`readCount`、`likeCount`、`commentCount`、`forwardCount`、`followCount`、`fullPlayRate`（完播率）、`avgPlayTimeSec`、`desc.media[0].videoPlayLen`（时长）。

`get_feed_lost_rate` 返回 `data.items[{sec, rate}]` + `videoLen`，比截图像素还原精确。

CSV 导出与像素还原保留为**兜底方案**（API 失效时用）。

## 一键流程

```bash
cd /Users/yimingliu/视频翻拍公司

# 1) 导出 CSV 明细（完播率/平均时长/播放/推荐/喜爱/评论/分享/关注）
python3 scripts/collect_sph_detail.py

# 2) 抓前 N 条的留存曲线，并按标题匹配到视频 ID 入库
python3 scripts/collect_sph_curves.py --n 5
```

## 分步说明

### 1. CSV 明细

`collect_sph_detail.py` 做的事：

1. 打开 `https://channels.weixin.qq.com/platform/statistic/post`
2. 点「单篇视频」→ 点「下载表格」
3. 等 `~/Downloads/视频号动态数据明细*.csv` 出现新文件
4. 调 `import_sph_csv.py` 解析并写入 `video_metrics`

字段映射：

| CSV 列 | 数据库列 |
|---|---|
| 视频ID（去掉 `export/`） | `video_metrics.video_id` |
| 完播率 | `completion_rate`（0–1） |
| 平均播放时长 | `avg_view_s` |
| 播放量 / 喜欢 / 评论量 / 分享量 | `views` / `likes` / `comments` / `shares` |
| 推荐 / 关注量 | `recommends` / `follows` |

### 2. 留存曲线

`collect_sph_curves.py --n N`：

1. 逐条点第 i 行的「查看」进入 `单篇视频分析`
2. 把视口拉高到 1908×3000（否则图表在折叠线以下截不到）
3. 定位「观众留存趋势」标题，按其坐标裁剪图表区域
4. `retention_curve.py` 找橙色曲线像素 → 用 0/25/50/75/100% 网格线校准
5. 输出每 5% 时间点的留存率，按**标题前缀**匹配 CSV 里的视频 ID，写入 `retention_curves`

## 数据库

```sql
-- 明细（每视频一行，按采集日）
video_metrics(platform_id, video_id, captured_on, views, likes, comments, shares,
              avg_view_s, completion_rate, recommends, follows, ...)

-- 留存曲线（每视频一行，series_json 为 [{t, retention}]）
retention_curves(id, platform_id, video_id, captured_at, series_json, screenshot_path, note)

-- 发布记录（/publish 页面用）
publish_events(id, platform, day, started_at, finished_at, title, status, ...)
```

## 网页

- `/publish` 顶部有「视频号明细」表：播放 / 完播率 / 平均时长 / 推荐 / 关注，带「查看」展开留存曲线
- 数据接口：`GET /api/channel-stats?days=7`、`GET /api/retention/:videoId`

## 排错

| 现象 | 原因 | 处理 |
|---|---|---|
| `DOWNLOAD_BUTTON_NOT_FOUND` | 登录失效或页面改版 | 重新扫码；确认按钮文案仍是「下载表格」 |
| `NO_CURVE` | 该视频统计窗口还没到（今天发的看不了） | 等次日再抓 |
| `video_id` 为空 | 标题对不上（CSV 与页面不一致） | `collect_sph_curves.py` 会打印 UNMATCHED，人工核对 |
| 曲线数值全 0/100 | 裁剪区域包含了下面的第二张图 | 调整 `collect_sph_retention.py` 的裁剪高度 |
| 抓取时页面空白 | wujie 微前端未加载完成 | 加长 `waitForTimeout`，或重跑 |

## 定时任务

- 05:10 `视频号明细采集` → `collect_sph_detail.py`
