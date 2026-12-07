# AI 漫剧 / AI 视频制作经验包（comic-drama-pipeline）

一个可直接导入 Hermes 的技能包，包含完整的 AI 视频/漫剧制作管线、工具参数、踩坑记录与改进方案。

## 一、这个包里有什么

| 内容 | 说明 |
|---|---|
| `SKILL.md` | 主文档：七步流程、五阶段项目管理、工具链选型、50+ 条 pitfalls、长剧模式 |
| `references/` (35 篇) | 每个环节的专题：H3、Wan 2.2、SeedVR2 超分、Qwen 三参考、Flux GGUF、IndexTTS2、配音对齐、夜间批处理、网页工作台…… |
| `scripts/` (7 个) | 可直接改表复用的批处理脚本（Flux 出图、Qwen 三参考、H3 批量、Qwen3.5 质检、多人镜收敛） |
| `templates/` (3 个) | Wan 2.2 的 4 步加速 / 首尾帧 / smoothMix 工作流 JSON |

**先读**：`references/production-lessons-2026-11.md`（最新实战教训合集）。

## 二、怎么导入 Hermes

技能就是目录，放进 skills 目录即生效：

```bash
# 解压到你的 Hermes skills 目录（分类目录 creative 可自定）
tar xzf comic-drama-pipeline.tar.gz -C ~/.hermes/skills/creative/

# 验证
hermes skills list | grep comic-drama
```

导入后在对话里说「做漫剧」「视频生成」「分镜」等，会自动命中。

如果只想看不想装，直接读 `SKILL.md` 也行。

## 三、环境要求（按需，不是全部必装）

| 组件 | 用途 | 备注 |
|---|---|---|
| **ComfyUI**（带 GPU 的机器） | 出图/出视频主框架 | 所有 API 调用指向它的 `/prompt`、`/history`、`/view` |
| **Flux.2-Klein GGUF** | 角色卡/道具文生图 | 需 `UnetLoaderGGUF` 三节点 |
| **Qwen-Image-Edit 2511** | 三参考场景合成 | 多角色+背景 |
| **MiniMax H3** | 图生视频 + 原生音频（首选） | 输出 736×416，须超分 |
| **Wan 2.2 GGUF + LoRA** | 备选图生视频（4 步加速） | 16fps，单次 ≤120-160 帧 |
| **SeedVR2 3B** | 视频超分到 1080p | 必须按幕拆段跑 |
| **IndexTTS2** | 声音克隆配音 | 节点常挂→回退 EdgeTTS |
| **Ace-Step 1.5** | BGM | 30s 柔和背景乐 |
| **ffmpeg** | 拼接 / 混音 / 压制 | Pi5 本地跑 |
| **Qwen3.5-27B（ComfyUI）** | 图片质检（替代云 Vision） | 提示词反推，禁用云 API |

**硬性替换项**：包内所有 `192.168.178.104`（ComfyUI 主机）和 `192.168.178.20`（NAS）
都是原作者的内网地址，**导入后按你自己的环境改**（`grep -rn "192.168.178" .`）。

## 四、七步流程（速览）

```
1 剧本 → 2 分镜 → 3 源图 → 4 视频 → 5 配音 → 6 BGM → 7 拼接归档
   👤审      👤审      👤审⚠️     👤审
```

每步都要人工确认才进下一步。详细表、工具对应、参数见 `SKILL.md`。

## 五、最容易踩的三个坑（先记住）

1. **不等人审就跑下一阶段** → 白跑一集。每步停下等「通过/可以/继续」。
2. **整片直接超分** → 爆显存。必须按幕拆 4 段。
3. **背景没写否定词** → 模型自己加轮胎堆、油桶、杂物。显式写「无杂物、地面干净空旷」，出图后抽帧检查。

## 六、版本

- 打包日期：2026-11-25
- 来源：Happy Children（EP01-EP09）、instruments、insects、english_kids 等实战项目
- 配套发布技能（不含在本包）：`ego-lite-publishing` / `douyin-publishing` / `wechat-channels-publishing`
