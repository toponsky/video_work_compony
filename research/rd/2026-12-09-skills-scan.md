# Skill 扫描 · AI 视频 / AI 漫剧（2026-12-09）

> 问题：市面上有哪些值得用的「AI 视频 / AI 漫剧」Agent skill？
> 口径：只列**给 agent 用的 skill/插件/工具包**（不含纯平台、不含提示词合集）；星数与 license 均 2026-12-09 用 GitHub API 实测；商用红线单独标。

## 一、结论（按「对我们有没有用」排）

| # | 名称 | 星 | License | 是什么 | 对我们哪条线 | 值不值 |
|---|---|---|---|---|---|---|
| 1 | [zenstory-ai/drama-skills](https://github.com/zenstory-ai/drama-skills) | 5565 | **MIT** | 12 个技能：原著分析→分集剧本→视觉设定→分镜→图片/视频提示词→确认后生产→剪辑→独立审查；5 份 Markdown 管项目，带「连戏锁/锁定词」跨镜防穿帮 | 搞笑线（3 镜短剧）、生活真相（单镜科普）、连载（停用中） | **最值得**：制度和文档结构可直接借；纯文档技能零依赖 |
| 2 | [zenstory-ai/oh-story-dsh](https://github.com/zenstory-ai/oh-story-dsh) | 883 | **MIT** | **DSH 原生插件**：小说/短剧/互动游戏/视频解说 4 个工作台，内置 drama-skills 0.14.0（12 skills）；短剧产线可接 OpenAI 图 / Seedance / **MiniMax H3** / MiniMax 语音与音乐 | 全部视频线（尤其中台化生产） | **高杠杆但需批**：本机 DSH 正好是它默认配套的 `0.2.2-rc.5`、Node 25.5 ≥ 24.9 → 装得上；但要动 profile、需重启 Web |
| 3 | [SlavaSexton/ComfyUI-Agent-Kit](https://github.com/SlavaSexton/ComfyUI-Agent-Kit) | 128 | **Apache-2.0** | 给各类 coding agent 驱动本地 ComfyUI：~90 工具 MCP、75 条模型提示词配方（68 个模型，含 MiniMax H3 独立 skill）、163 模型硬件索引、按 VRAM 选变体 | 我们的 ComfyUI + H3 出片（提示词方言/批量/构图） | **值得读**：H3 提示词配方和硬件选型可直接抄；单人维护、128★，先不进产线 |
| 4 | [eternityspring/shuohao-skills](https://github.com/eternityspring/shuohao-skills) | 7608 | **Apache-2.0** | 5 类技能：拆角色、排大纲、场景道具设定、写剧本、切分镜 | 搞笑线分镜拆解 | 可以并读：Apache 商用最宽松，分镜表模板可借 |
| 5 | [zhuyansen/awesome-claude-video-skills](https://github.com/zhuyansen/awesome-claude-video-skills) | 3653 | 索引（NOASSERTION） | 180 个 AI 视频 skill 索引 + **16 个 skill 同题实测**（同一条 15 秒宣传片） | 选型依据 | 选型参考：实测第一名 explainroo（2 分钟出片）、onetake（一镜到底）、remotion 官方 skill（4.5 分钟稳定） |
| 6 | [HBAI-Ltd/Toonflow-app](https://github.com/HBAI-Ltd/Toonflow-app) | 24078 | **MIT** | 无限画布 AI 短剧平台：剧本、智能分镜、角色场景资产、生图生视频 | 人肉工作台 | 平台不是 skill；和我们脚本/闸门重复，暂不装 |
| 7 | [shijue-aid/aid-studio](https://github.com/shijue-aid/aid-studio) | 1996 | **MIT** | 自托管 AI 短剧/动态漫画工作室：多模型接入、导演台、预演台 | 同上 | 同上 |

**商用红线**：`huobao-drama`（18k★）是 **CC BY-NC-SA**，商用不行；索引里带 ⚠️ 自定义协议的都要先读 LICENSE 原文。MIT/Apache-2.0 的两家（drama-skills / shuohao-skills）可放心用。

## 二、实测过的细节（不是只看 README）

- drama-skills 已 clone 到 `/tmp/drama-skills` 读过：12 个技能，SKILL.md 带 `name/description/license: MIT` frontmatter，**格式与 DSH 的 `~/.agents/skills` 兼容**，可挑纯文档技能软链；带脚本的 7 个技能要 Python 3.9+，剪辑/拆解要 ffmpeg/ffprobe。
- 它的核心制度值得抄：**连戏锁**（跨镜不变的穿着造型写成可原样贴入提示词的固定短语，每镜首帧写明出场设定，脚本自动核对跨文档引用）+ **先预览后花钱**（图片/视频/配音任务整批列清数量与参数，确认后才批量调用）。
- oh-story-dsh 兼容性实测：本机 `dsh 0.2.2-rc.5`、`node v25.5.0`，正好落在它支持区间 `>=0.2.2-rc.5 <0.2.3-0`。
- 反常识一条（来自 16-skill 同题实测）：**不装 skill 的 Claude Code 也 4.4 分钟出了通过全部检查的片**；skill 的价值在「流程、风格、处理已有素材」，不在「凭空变强」。

## 三、对我们现有的重叠与空档

- 已覆盖：文本（`deepseek-pro`）、出片（`tela`）、风格卡（`style-card`）、单项目控制（`video-project`）、发布（`sph-*`）、Remotion（`remotion-*` 已在册）。
- 空档：① 短剧结构/分镜的**书面模板与跨镜连戏制度**；② H3 的**提示词方言配方库**；③ 「预览单→确认→批量花钱」的文档化。
- 若批：优先①（drama-skills 纯文档技能试读）→③（抄它的预览单制度）→②（ComfyUI-Agent-Kit 配方）。

## 四、建议动作（0 成本）

1. 把 drama-skills 的 5 个**纯文档技能**（novel-analyze / write / assets / storyboard / review）复制到 `research/rd/trials/vendor/` 试读，出一份「可借鉴制度清单」——不进 `~/.agents/skills`、不碰产线。
2. 向 IT/CFO 提 `oh-story-dsh` 试装申请（DSH 插件，动 profile，需重启 Web；不是生产脚本改动）。
3. ComfyUI-Agent-Kit 只读：把它 H3 的提示词配方和 `company/10-h3-prompt.md` 对一遍，列差异。
