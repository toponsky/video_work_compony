# 开发组审查 · 2026-11-29 · b9 第 1 镜「没有下半身」

- 审查人：Owner（指令）／开发部经理记录
- 时间：2026-11-29 10:56（Europe/Dublin）
- 对象：`day15-b9-drama`《婆婆拆我快递，骂我乱花钱》
- 结论：**开发组审查扣 1 分**（Owner 指令）；记录在案，下次不得再犯

## 1. 事实

- 2026-11-28 16:40 该片发布到视频号。
- 2026-11-29 07:27 Owner 指出：第 1 镜「女的没有下半身」。
- 复核确认：第 1 镜是 `chest-up portrait`，按腰裁切；腰际线正好落在 1080×1920 下沿，玄关鞋架顶在腰下面，成片像「浮空上半身」。
- 该缺陷属于 09-qc 当时 5 条红线之外的漏项；发布前人工审查只看了脸、手、口型，没有检查腰线/下肢。

## 2. 扣分

| 项目 | 结果 |
|---|---|
| 开发组审查 | **−1 分** |
| 是否红线 | 是（新增 09-qc 红线第 6 条「身体截断」） |
| 影响 | 已发布片带缺陷，需删除重发 v2；用户可见 |

## 3. 已做的修正

1. 只重出第 1 镜：`medium-full shot from head to knees`，明确 `both legs and feet clearly visible`，负向词加 `missing legs / cropped legs / cut at waist / floating torso`。
2. 第 2、3 镜沿用 v1，重剪为 `day15-b9-drama-v2`，14.78s，QC PASS 94%，链接 `/videos/22.mp4` → 206。
3. 规则固化：
   - `company/09-qc.md` 红线新增第 6 条「身体截断」；
   - `company/03-sop-video.md` §8 新增第 9 个坑；
   - `company/10-h3-prompt.md` §9.3 新增「腰际线不能留在画面下沿」。

## 4. 下次检查（必须逐条打勾）

- [ ] 首镜出图后先看腰线：躯干是否被下沿切断、下面是否直接接背景物件
- [ ] 要「有下半身」就写 head-to-knees / cowboy shot，并写 `both legs and feet clearly visible`
- [ ] 只要胸像就裁到胸上，不把腰际线留在画面下沿
- [ ] 人工审查加一项「身体截断/下肢缺失」，不只看脸、手、口型

## 5. 执行结果

- 2026-11-29 11:04：已删除 v1《婆婆拆我快递，骂我乱花钱》（原 16:40 那条）。
- 2026-11-29 11:04：v2 重发成功，objectId `export/UzFfBgAAxPOTQG4fSQXskszT4DCa9-8F2tnqKoayw8PB7xzbEw`。
- 中台：v1 `day15-b9-drama` → status=deleted；v2 `day15-b9-drama-v2` → status=published、day=2026-11-29、video_id 已回填。
- 队列：`content/queue/2026-11-28.json` slot 4 标记 `replaced_by=day15-b9-drama-v2`。
