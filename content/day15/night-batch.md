# 夜间批次 · 2026-11-27 23:30 · B 线备用候选 ×2

- 阶段：④素材（静帧）→ ⑥剪辑合成 → ⑦终审 → ⑧中台登记（已完成）
- 负责人：开发部（视频组）
- 上游：`company/03-sop-video.md` §3–§4、`company/11-series.md`、`company/10-h3-prompt.md`、`state/next-plan.md`（11-28 计划）、Pi `/api/pulse` 2026-11-27
- 产出目录：`content/day15/`（day15 = 2026-11-28，沿用 day14 = 11-27 的编号）

## 1. 从 pulse 挑的 2 个结构

| # | 结构 | pulse 出处（2026-11-27） | 我们的改写 | spec |
|---|---|---|---|---|
| 1 | 偷拿我的东西 → 还个大的 | 抖音「剧情」rank4，赞 4954：「你知道的，偷拿我的东西，可是要还个大的」<https://www.douyin.com/video/7684221317712710922> | 婆婆把儿媳那套护肤品送小姑子，还理直气壮；反转：那是公司样品，拆了要赔三万 | `content/day15/n-b8-drama.json` |
| 2 | 先贬后扬（被当众看轻 → 身份反转） | 抖音「剧情」rank1，赞 1151：同学会笑他乡下养猪，不知他身价过亿<https://www.douyin.com/video/7709618508069473546> | 换成家里场景：拆快递骂乱花钱；反转：那是给你买的护膝，你腿疼半年了 | `content/day15/n-b9-drama.json` |

两条都按 `state/next-plan.md` 11-28 第 2 条：**冲突先出、答案留到第 3 镜**；第 3 条：**只做 13–15 秒**；第 4 条 A/B：b8 结尾用「评论区提问」，b9 保留「第 2 集」钩子。

## 2. 规格落实（SOP §3 / §4 / §8）

- 3 镜 × 5 秒：b8 = 14.80 秒，b9 = 14.78 秒；每镜有物理动作 + 运镜（横移/弧/推）
- 场景一律 `assets/scenes/*-v2.png` 当 image1；双人镜用 `--prop` 三参考；双人镜写 `two_shot` + `drive_note`
- 首帧人脸（`first_frame: face`），钩子大字前 1.6 秒；结尾钩子 1.3 秒
- 声音：BGM 0.50 + 压缩 3:1 + 室内底噪 0.08，淡入 1.2s / 淡出 1s；实测 b8 −14.8 dB、b9 −15.5 dB
- 配音时长按 IndexTTS 实测回夹（>4.8s 用 atempo 收紧），三镜落在 14.8 秒
- 自动 QC：b8 覆盖率 97% PASS；b9 覆盖率 94% PASS

## 3. 过程中的两个坑（已绕过，需 IT 修）

1. **GPU 排队**：`192.168.178.104:8188` 被另一个会话的 451 个 Qwen3.5 帧分析任务占满，单机首尾相接约 3 小时；期间 ComfyUI 自己崩了两次（端口消失后自动重启，队列丢失）。夜里重交了 4 次静帧，直到队列空窗才拿到。
2. **第 3 镜 Qwen 合成连续失败**：浮空半身、裁掉脸、空房间、浮空手臂各一次（3 次重绘）。最终改为**从已生成的 c01/c02 成片帧里取第 3 镜首帧**（b8 取 c01 4.8s 裁到胸部以上；b9 取 c02 4.8s 双人帧），H3 直接音频驱动，视觉连续、零重绘风险。
3. **`upload_assets.py` 的 cover/url 回填 404**：`server/company.ts` 的 `patchCompany` 白名单没有 `cover`/`url`，脚本 scp 完就抛 404。本次用 Pi 上 sqlite 直接补了两条的 cover/url（与脚本想做的事一致）；建议 IT 把这两列加进白名单，否则以后每次都要手工补。
4. **05:01 中台 restore 把 assets 和路由一起清了**：`/opt/videostats/data/assets` 整个目录消失、`server/index.ts` 里 `/videos`、`/covers` 的 `serveStatic` 也不在，所有链接变成 399 字节的 `text/html`（Range 仍回 206，最会骗人）。已按 `infra/ARCHITECTURE.md` 的修法处理：备份 `server/index.ts.bak`、补回两条 `serveStatic`、重启 `videostats`、重传全部 15 条成片+封面、回填 cover/url。现在 15/15 链接都是 206 + video/mp4。**根因是 restore/deploy 覆盖了这两条路由和 assets 目录，建议写进部署源。**

## 4. 交付状态

| 候选 | 标题 | 时长 | 中台 | 链接 |
|---|---|---|---|---|
| b8 | 婆婆把我的护肤品送小姑子 | 14.80s | id=14 · status=backup · note=夜间备用候选 | `/videos/14.mp4` → **206 video/mp4** |
| b9 | 婆婆拆我快递，骂我乱花钱 | 14.78s | id=15 · status=backup · note=夜间备用候选 | `/videos/15.mp4` → **206 video/mp4** |

封面 `/covers/14.jpg`、`/covers/15.jpg` 均 200。未改 `content/queue/`，未发布。

## 5. 人工复核建议（早上 1 分钟）

- b8 第 1 镜 0.5 秒处在眨眼（脸在，但眼睛闭着）；b9 首帧正常。介意就重出 b8 的 c01（只换 seed）。
- b9 第 3 镜是复用第 2 镜双人帧，景别与第 2 镜偏像；如果要更强反转，建议下次给双人镜单独留一张「举护膝」的三参考静帧。
