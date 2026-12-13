# 渲染单 · trial-talkhead-60s（数字人长口播 60 秒技术样片）

- 状态：**SUBMITTED**
- 提交：开发部（执行会话）2026-12-13T22:28
- 下单：鸣总 2026-12-13 22:26；交片：**2026-12-14 12:00 前**
- 性质：**技术验证样片**——不进队列 / 不进池 / 不进发布；产物落 `content/output/talkhead-trial-60s/`
- spec：`content/2026-12-14/trial-talkhead-60s.json`（check_spec **PASS**，5 镜，6 条警告均为「无 end_prompt」）
- 文案：169 字（由 news-saving 那篇改写，未另写）
- 图表卡：`content/output/talkhead-trial-60s/cards/c1-saving-rate.png` / `c2-12m-flows.png`（**matplotlib 代码生成，零 LinSeek 图**）

## G0（开发部自检，2026-12-13T22:28）

| 项 | 值 |
|---|---|
| 首帧 | `assets/characters/host-a.png` —— **5 段共用同一张**（零新增图） |
| seed | **20261240** —— 5 段共用 |
| prompt 模板 | 逐字不变，只改 `line` 与 `action` |
| 段数/段长 | 5 段 × 7.5s（180 帧）；**刻意例外**：见 spec `spec_exception`（段数多才暴露漂移） |
| 音色 | 走 H3 **原生口播**（shot.native=true，不挂 voice） |
| 字幕 | **整片一次烧**（不逐段烧） |
| 响度 | −15 LUFS / TP −1.5 |

**check_spec**：PASS（5 镜，6 警告：无 end_prompt ×5 + 碎片镜提示，均已知/已写例外）
**资产**：`assets/characters/host-a.png` 已登记 ✓；图表卡 2 张已出（代码生成）✓

## 渲程（明天白天窗口）

```
09:00–09:30  5 段数字人（900 帧 × 1.65 s/帧 ≈ 25 分钟）
09:30–09:50  图表卡转视频 + 装配（片头/卡1/段1-3/卡2/段4-5/尾）
09:50–10:10  静音闸 + 锚点核 + 字幕整片一次烧
10:10–10:30  抽帧核脸/背景/衣着（每段 3 帧）+ strict_qc
11:00 前     出片报主管
```

## 验收（三条不过即作废）

1. **能播 / 声音清楚 / 字幕对得上**
2. **每段抽 3 帧核脸/背景/衣着**，漂了就重渲该段
3. **同首帧 + 同 seed 全段一致**（本次核心变量，不换）
