# 08 · 每日运营手册（Daily Ops）

> 目标：任何一天，照着这份手册走一遍，公司就能产出 4 条并发布、记账、复盘。
> 原则：一天只发一个平台，4 条，分时段；不批量；不用 MCP 发布。

## 0. 每日时间表

| 时间 | 动作 | 谁 |
|---|---|---|
| 08:00 | 选题：看 `/pulse` 当日关键词与时长建议 | 市场部 |
| 12:00 | 二次查热点，必要时换掉下午的选题 | 市场部 |
| 18:00 | 看上午数据，反应不好就换赛道 | 产品部 |
| 08:30 | 查当日热点（pulse + 平台热榜），定 4 个选题 | 市场部 |
| 09:00 | 写当天脚本（只写当天，不预产） | 编剧 |
| 09:00 | 出图（ComfyUI）+ 渲染（produce.py） | 开发部 |
| 10:00 | 配音（Edge TTS）+ 字幕 + BGM | 配音师 |
| 11:00 | 自检（钩子/字幕/时长/AI 标识/**腿与脚：双脚落地、无悬空腿**） | 审查 |
| 12:30 | 数据复盘（自动任务） | 市场部 |
| 13:00 | 发布第 1 条（当日平台） | IT |
| 16:00 | 发布第 2 条 | IT |
| 19:00 | 发布第 3 条 | IT |
| 21:00 | 发布第 4 条 + 回填中台 | IT |
| 21:30 | 向 鸣总 汇报当日经营（自动） | CFO |
| 00:30 | 生成「当日成片页」并挂到 `/company` 按天查看（自动，`scripts/daily_gallery.py`） | 开发部 |

## 1. 生产（一条命令）

```bash
cd /Users/yimingliu/视频翻拍公司
python3 scripts/produce.py content/dayN/<type>-<slug>.json
```

产出：`content/output/<slug>/final.mp4` + `scenes/` + `work/`（配音与中间件）。

脚本 JSON 必填字段：

```json
{
  "slug": "dayN-comedy-xxx",
  "type": "comedy | news | music | drama",
  "badge": "搞笑",
  "voice": "zh-CN-YunxiNeural",
  "hook": "前 1.6 秒的大字钩子（一句话）",
  "style": "全局画风前缀",
  "lines": ["台词 1", "台词 2"],
  "scenes": [{"prompt": "画面提示词", "seed": 20261701}],
  "keywords": ["要高亮的名词"],
  "audio": "music 类型专用：song.wav 路径"
}
```

## 2. 发布（ego，一天一个平台）

```bash
python3 scripts/publish_douyin.py "<mp4 绝对路径>" "<标题>" "<描述 #话题>" <space 名> 30000
```

- 抖音：`creator.douyin.com/creator-micro/content/upload`
- 小红书：`creator.rednote.com/publish/publish`（上传 → 填标题正文 → 坐标点击「发布」）
  - **标题上限 20**（中文/全角 1、英文/数字/空格 0.5、emoji 每码元 1，向上取整；20/20 可发，21/20 起计数变红）。超限点「发布」只弹 toast「标题最多输入20字哦~」**不提交** → 旧版误报 `PUBLISH_CLICK_FAILED`（2026-12-15 用气新闻，D-20261215-09）。
  - `scripts/publish_platform.py xhs` 已自动适配（`scripts/xhs_title.py`：去空格/千分位 → 丢尾句 → 截断），原题/适配题记 `xhs-flow/state/xhs-title-adapt.log`，结果带 `XHS_TITLE_FIT`；发布器另有 `TITLE_TOO_LONG` 前置拦截与 toast 抓取。队列标题可写长题，xhs 自动缩短；关键标题建议直接 ≤20。
- 视频号：**已打通**（ego lite，公司自持发布器 `scripts/vendor/sph_publish.js`；见 D-20261125-16）
  - `python3 scripts/publish_platform.py sph --file a.mp4 --title "..." --desc "..."`，`--dry` 只跑到「发表」按钮可用为止
  - 注意：封面生成完成前「发表」是 disabled；按钮常在视口外，必须先滚动再点
- YouTube：**未打通**（当前 Google 账号无频道）

**平台策略（D-15）**：视频号为主，每天 4 条；小红书备用每周 2–3 条；抖音暂停。

## 3. 回填中台

```bash
curl -X PATCH "http://192.168.178.132:8080/api/company/<slug>" \
  -H 'Content-Type: application/json' \
  -d '{"status":"published","platforms":["douyin"],"published_at":"<ISO时间>"}'
```

**PATCH 只更新已登记的 slug；未登记的会返回 404「not found or empty patch」（D-20261125-17）。**
新片登记必须用 POST /api/company（upsert），字段：slug / day / type / title / platforms / status / published_at / video_path / note。

- `scripts/daily_publish.py` 已内置：发布成功后先 PATCH，404 就自动 POST 登记
- 批量补登记历史队列：`python3 scripts/backfill_company.py`（已存在的跳过，`--force` 覆盖）

## 4. 每日复盘（自动，12:30）

自动任务会跑：
- `scripts/data_loop.py` → `reviews/data-YYYY-MM-DD.md`
- `scripts/pulse_benchmark.py` → `reviews/benchmark-YYYY-MM-DD.md`

人工确认三件事：
1. 逐条播放 vs 100 播放目标
2. 哪类内容在涨、哪类停滞
3. 是否调整「四类配比」

## 5. 每周校准（周五）

- 用 `state/ledger.csv` 结算成本
- 用 `reviews/` 数据校准审查权重（见 `07-data-loop.md` §3）
- 更新 `state/product-direction.md`

## 6. 停线条件

- 单账号一天发布 >4 条 → 立即停
- 连续 3 条播放 <10 → 该类暂停，换选题
- 出现违规 → 当天停发，复盘后恢复
- 账号被限流 → 停发 48 小时

## 7. 当前账号与人

| 平台 | 账号 | 状态 |
|---|---|---|
| 抖音 | 明天无云 | 已发 18 条，播放待恢复 |
| 小红书 | 明天无云 | 已发 4 条，最高 16 播放 |
| 视频号 | 明天无云 | 未自动打通 |
| YouTube | — | 无可用频道 |

## 8. 排程发布（已自动化）

队列文件：`content/queue/YYYY-MM-DD.json`

```json
{"day":"2026-11-25","platform":"xhs","items":[
  {"slot":1,"slug":"...","file":"content/output/.../final.mp4","title":"...","desc":"...","status":"pending"}
]}
```

四个定时任务每天 09:00 / 12:30 / 18:00 / 21:00 各跑一次：

```bash
python3 scripts/daily_publish.py --slot N
```

- 只发当天 `slot=N` 且 `status=pending` 的那一条
- 成功自动改 `status=published` 并回写中台
- 失败标 `failed`，不自动重试
- 没有队列文件就安静退出（NO_QUEUE），不会乱发

平台由队列的 `platform` 字段决定（xhs / dy / sph），**一个队列只放一个平台**，保证「一天一个平台」。
## 9. 产量与质量（D-20261125-01）

- **只做当天**：不提前生产后几天的片子，当天反应不好就换题材
- **质量优先**：宁可少出一条，也不发凑数的；每条必须过自检（钩子/字幕/时长/AI 标识）
- **4 条是上限，不是指标**：数据不好时降到 2–3 条，把完播和点击率做上去

## 10. 成本口径（D-20261125-06；网费停记 D-20261201-01）

| 项目 | 金额 | 口径 |
|---|---|---|
| 电费 | 3 元/度 | 5090 整机 550W：出图 60s + BGM 30s；CPU 渲染 120s；Pi 配音 60s |
| DeepSeek | 0.15 元/条 | 约 1 万 token（估算） |
| tikhub | 0.15 元/条 | 12 次/天 × $0.007 |
| 火山 Seedance | 1 元/秒 | 15 秒 ≈ 15 元（账单实测 14.94）；整片 240 秒 ≈ 240 元，重出 1 条 15 元 |
| Rnote API | 实测 | 爬虫 $0.01/次、蒲公英 $0.02/次；`rn.py` / `market_scan_rnote.py` 跑完自动记 `rnote`（×7.2） |
| 存储 | 0.02 元/条 | NAS 分摊 |
| **单条合计** | **0.22 元** | DeepSeek 改余额差实测（D-20261202-03），另按日计入 `deepseek` |
| 宽带 | 不记账 | 2026-12-01 起停止分摊，`network` 类目已停用（D-20261201-01） |
| 折旧 | 不计 | 鸣总 决定 |

日成本 = 条数 × 0.22 + DeepSeek 实测日均；按 3 条/天 ≈ 0.7 元/天（+ DeepSeek 实测）。
查询：`GET /api/cost?from=&to=`（by_day / by_category / totals）。

## 11. 时长与标题规则（2026-11-26 起）

依据 11-26 pulse：≤15 秒中位爆款比 3.7，15–30 秒仅 0.1；标题 84% 带话题、平均 67 字。

- **时长：10–15 秒**（台词 5 句以内，每句不超过 14 字）
- **描述：60 字以上，话题 5–6 个**
- **标题：前 16 字写在人设卡上，钩子句短而具体**
- **小红书标题 ≤20 字**（2026-12-15 实测口径，详见 §2「小红书」条）：中文 1 / ASCII 0.5 / emoji 每码元 1（通常按 2 计），向上取整；超限不提交。三平台同题时 `publish_platform.py xhs` 自动适配并留痕，不用手改队列标题。
- pulse 每天读一次作为参考，但**不为单日波动改方向**；连续 3 天同向才调整

## 12. 两条产线

| 线 | 技术 | 单条耗时 | 适用 |
|---|---|---|---|
| A | 2D 卡通静帧 + 逐帧动效（produce.py） | 3–5 分钟 | 搞笑、快改、低成本 |
| B | H3 真人短剧（h3_drama.py） | 20–30 分钟 | 情感剧情、真人唱歌 |

B 线要点：
- 每镜先出 photoreal 静帧，同一角色所有 prompt 用**完全相同的描述串**（脸/发/衣）
- H3 i2v 自带中文语音与口型，不需要另配 TTS
- 拼接后用 ASS 烧字幕，钩子只在前 1.6 秒出现
- 分辨率越高越慢：640×1152 约 3–4 分钟/镜，768×1376 约 9 分钟/镜
