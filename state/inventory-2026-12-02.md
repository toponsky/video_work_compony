# 2026-12-02（北京）产出清单

> 口径：北京时间 12-02 全天（= 都柏林 12-01 16:00 起）。本地 5090 出片 + 线上 RunningHub / 火山。
> 统计时间：2026-12-02 18:10（北京）

## 一、剧本 / 分镜 spec（6 份）

| 文件 | 类型 | 镜数 | 标题 |
|---|---|---|---|
| `content/day19/n-b19-drama.json` | 剧情 | 3 | 婆婆把我婚纱照摘了 |
| `content/day19/n-w19-work.json` | 职场 | 3 | 主管扣了我加班费 |
| `content/day19/n-a12-yasuiqian.json` | 剧情 | 3 | 婆婆把孙子的压岁钱给了小叔子 |
| `content/day19/n-b15-cat-drama.json` | 剧情 | 3 | 婆婆把我的猫送人了（弃用） |
| `content/day19/n-l-bracelet-drama.json` | 剧情 | 8 | 婆婆把我妈给的镯子换成了假的（在制） |
| `content/day18/m-ep01-final.json` | 漫剧 | 18 | 赤金缠丝镯，我娘的遗物 |

队列：`content/queue/2026-12-01.json`、`content/queue/2026-12-02.json`

## 二、Prompt 文本

- 逐镜驱动 prompt：`content/output/*/clips/*.prompt.txt` 共 **11 份**（H3 的 `integrated_multimodal_description` 格式）
- 漫剧 54 张静帧的提示词：写在 `content/day18/m-ep01-final.json` 每镜的 `subject` 字段，由 `scripts/manju_batch.py` 拼上画风锚点 + 三参考锁定句
- 线上：`scripts/volc_manju.py` 按 12 段自动生成 12 条火山提示词（含人物文字锚点）

## 三、图片（今日新增 PNG 121 张）

| 来源 | 张数 | 位置 |
|---|---|---|
| 漫剧 A（国漫厚涂） | 18 | `content/output/manju-ep01/A/s01–18.png` |
| 漫剧 B（日漫平涂） | 18 | `content/output/manju-ep01/B/` |
| 漫剧 C（半写实） | 18 | `content/output/manju-ep01/C/` |
| 真人线静帧 | 23 | `day19-{b19,w19,a12,b15,l-bracelet}/stills/` |
| 漫剧人物脸卡 | 3 | `assets/faces/`（知微/柳氏/知柔） |
| 对比与帧 | 5 | `reviews/compare-2026-12-02/` |
| H3 图像模型测试 | 4 | `knowledge/h3-image-test/` |

## 四、视频

### 本地（5090，免费）

| 产物 | 时长 | 大小 | 说明 |
|---|---|---|---|
| `day19-b19-drama/final.mp4` | 14.1s | 7.7 MB | **已发布**（中台 id=32） |
| `day19-w19-work/final.mp4` | 14.0s | 7.4 MB | backup（id=33） |
| `day19-a12-yasuiqian-drama/final.mp4` | 12.7s | 6.8 MB | backup（id=35） |
| `manju-ep01/A/final.mp4` | **185.0s** | 61.7 MB | 国漫厚涂版 |
| `manju-ep01/B/final.mp4` | 185.0s | 63.4 MB | 日漫平涂版（返工中） |
| `manju-ep01/C/final.mp4` | 185.0s | 57.5 MB | 半写实版 |
| 逐镜片段 | — | — | 真人线 9 段 + 漫剧 54 段 = **63 段** |

### 线上

| 产物 | 条数 | 成本 | 说明 |
|---|---|---|---|
| 火山 Seedance 2.0 整片 | 12 条 | **¥164.34** | 10/12 首轮就绪，后 2 条欠费补跑；已拼成 `volc-full.mp4` 228.9s |
| 火山拒稿 | — | ¥0 | 真人参考图被内容策略 400 拒绝 |
| RunningHub Seedance2.0-Mini 480p | 1 条（4s） | **¥1.2** | `rh-4s-480p.mp4` + 本地超分 1080p |
| RunningHub 失败尝试 | 0 | ¥0 | 40310（CN 下线）/ 1014（权限）/ 806（key 无效） |

## 五、今日新增工具（20 个脚本）

`h3_image.py`（H3 图像出图）、`manju_batch.py`（漫剧批量静帧）、`manju_assemble.py`（漫剧装配）、`manju_review.py`（严格审查）、`manju_fill.sh`（补齐）、`night_orchestrator.py`（夜间总装）、`volc_manju.py`（火山整片）、`comfy_queue.py`（队列纪律）、`check_spec.py`（G0 断言）、`api_credit_watch.py`、`collect_retry.py`、`daily_publish.py`、`fill_selection.py`、`llm_cost.py`、`log_cost.py`、`night_drive_one.py`、`render_subs_fix.py`、`run_tomorrow_compare.sh`、`sync_versions.py`、`tikhub.py`、`upload_assets.py`

## 六、文档（15 份）

`AGENTS.md`、`company/{03-sop-video,08-daily-ops,09-qc,16-volc-prompt,17-manju}.md`、`roles/accountant.md`、`state/{decisions,insights,next-plan}.md`、`knowledge/{h3-image-workflow,volc-seedance}.md`、`reviews/{2026-11-30-local-vs-volc,2026-12-01-review,compare-2026-12-02/report}.md`

## 七、成本（中台实测）

| 类目 | 金额 |
|---|---|
| 火山 | **¥164.34** |
| RunningHub（CN） | ¥1.20 |
| RunningHub（账户差） | ¥8.83 |
| DeepSeek（余额差实测） | ¥11.58 |
| 电费/存储/采集分摊 | ¥0.54 |
| **合计** | **¥186.66** |

## 八、结论一句话

今天产出的**主体是本地 5090**：3 条真人短片 + 3 版漫剧（各 185 秒、共 54 镜静帧、63 段镜头片段）；
线上只跑通 **1 条 4 秒的 RH 测试**（¥1.2）和 **1 部火山的 12 段整片**（¥164.34，已停用）。
