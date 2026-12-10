# oh-story 试跑记录 · EP001《盐和味精》

> 日期：2026-12-10 00:30–00:45｜执行：R&D（session-ff065aa9）｜成本：**0 元**（纯文本，无媒体生成）
> 用途：验证 oh-story-dsh 的短剧五文档流程能否跑通、产出是否可用。**本稿不进产线**，仅作插件评估。

## 1. 产出

项目：`research/rd/trials/ohstory-run/demo-001/`（9:16 / 15s / MiniMax-H3 口径 / prompt_language=en）

| 文档 | 内容 | 结构校验 |
|---|---|---|
| `剧集/EP001/剧本.md` | 农村小院双人对白，《盐和味精》：买盐买成味精，末句「咸不咸不知道，反正挺鲜」 | PASS |
| `剧集/EP001/视觉设定.md` | 2 人物 + 2 造型（含连戏锁 LOCK）+ 1 地点 + 1 道具，含声线 | PASS |
| `剧集/EP001/分镜.md` | 3 镜 × 5s = 15s，含首帧提示词、出场设定、参考槽位 | PASS |
| `剧集/EP001/图片提示词.md` | 3 张设定图提示词（大强/秀兰/小院空镜，英文） | PASS |
| `剧集/EP001/视频提示词.md` | 3 条 MOTION，H3 三段式（integrated_multimodal_description / overall_soundscape / non_diegetic_music），含 `<d>[Chinese]` 台词与时间锚 | PASS |

**校验命令与结果**：
```bash
python3 .../short-drama/scripts/creator_markdown_check.py research/rd/trials/ohstory-run/demo-001/剧集/EP001
# → OK: .../剧集/EP001   exit=0
```

## 2. 时间对账（H3 口径）

- 台词 4 句共 ≈12.4s（按 H3 中文 4.2 实读字/秒），分镜 3×5s=15s，留 2.6s 给动作与停顿 → 时长匹配。
- 每镜都在 H3 单次 4–15s 区间内。

## 3. 插件用起来怎么样（评估）

**好的**
1. 五文档 + 固定 ID（SC/SHOT/MOTION/IMG/LOCK）确实能把「剧本→设定→分镜→提示词」串起来，检查脚本能抓结构错。
2. 连戏锁（LOCK 锁定词原字进提示词）正好补我们 G0/G5 靠人眼抓穿帮的缺口（见 `2026-12-10-drama-skills-borrow.md`）。
3. 工作台可被 `oh_story_production open_section` 定位到剧集/分镜/画布，UI 侧能看到五份文档。

**别扭的**
1. 它是「剧集制」结构（剧集/EP001/五份 md），我们现有产线是 `content/<日期>/<slug>.json` + 脚本，**两套并行会打架**；只能作为前置写作台，产出再转我们 spec。
2. 图片/视频提示词是给它自己的 produce 流程用的（要配 OpenAI/MiniMax key），**不接我们 tela/linseek**，要出片得手工搬运。
3. 文本由当前 DSH 模型（flash）写，按公司规定正式文本必须走 `deepseek-pro`；本稿仅试跑。

## 4. 结论与去向

- 流程：**可用**（结构校验 PASS、0 元、15 分钟一条）。
- 定位建议：当「前置创作台/评审台」用（分镜与连戏锁），不用它替代现有 spec+脚本产线。
- 本稿：留在 `research/rd/trials/` 作证据，不进 `content/`、不进队列。
- 要往下走（出设定图/出片）需付费且要接 key，见 `2026-12-10-oh-story-dsh-trial.md` §五。
