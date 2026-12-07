# b9 第 1 镜「没有下半身」修正记录

- 时间：2026-11-29 07:30
- 触发：用户指出「婆婆拆我快递，骂我乱花钱，第一个镜头，女的没有下半身」
- 原片：`content/output/day15-b9-drama/final.mp4`（2026-11-28 16:40 已发布）
- 结论：**确认缺陷**。第 1 镜是 `chest-up portrait`，按腰裁切；腰际线正好落在 1080×1920 下沿，鞋架顶在腰下面，成片像「浮空上半身」。

## 根因

1. 静帧 prompt 写的是 `Close-up, chest-up portrait`，本来就没有腿；
2. 裁切按「腰上」执行，腰线留在画面下沿；
3. 玄关背景的鞋架正好接在腰下，形成「上半身直接接鞋架」的错觉；
4. 09-qc 原 5 条红线没有「身体截断/下肢缺失」，人工审查只看了脸、手、口型，漏了腰线。

## 修正

- 新建 `content/day15/n-b9-drama-v2.json`：只改第 1 镜。
  - 构图改 `medium-full shot from head to knees`，明确 `both legs and feet clearly visible`；
  - 负向词加 `missing legs, cropped legs, cut at waist, floating torso, disembodied body`；
  - 动作改为「调整箱子、向镜头走一步、说话」，让腿脚有运动；
  - 运镜 `medium-full → face` 缓慢推近。
- 第 2/3 镜沿用 v1 的 still/clip/vo，避免重出好镜头。
- 输出目录：`content/output/day15-b9-drama-v2/`。
- 修正版**不发布**；是否重发由 Owner 决定（原片已发布，视频号不能原地替换）。

## 已固化的规则

- `company/09-qc.md` 红线新增第 6 条「身体截断」；
- `company/03-sop-video.md` §8 新增第 9 个坑「成片像没有下半身」；
- `company/10-h3-prompt.md` §9.3 新增构图规则「腰际线不能留在画面下沿」。

## 状态

- v1：published（缺陷保留，中台 note 已标注）
- v2：已完成。`content/output/day15-b9-drama-v2/final.mp4`，14.78s，QC PASS 94%，中台 id=22 status=backup，链接 `/videos/22.mp4` → 206 video/mp4。
- 是否重发：**已重发**。2026-11-29 11:04 视频号发布成功，objectId `export/UzFfBgAAxPOTQG4fSQXskszT4DCa9-8F2tnqKoayw8PB7xzbEw`；原 v1 已于 11:04 删除。
