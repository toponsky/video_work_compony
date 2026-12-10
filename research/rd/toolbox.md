# R&D 工具箱（已验证 / 待验证）

> 规则：只登记「对我们产线有用」的；每条要有证据（命令、文件、实测数字），不许只给链接。
> 状态：已生产验证 / 已验证（实测） / 待试跑 / 阻塞 / 不建议

| # | 工具/能力 | 适用产线 | 成本 | 状态 | 证据 |
|---|---|---|---|---|---|
| 1 | 本地 H3（tela + ComfyUI `minimax_h3` 权重） | 搞笑/生活真相/MV 口型 | 0 元（电费不计） | 已生产验证 | `company/16-volc-prompt.md`、`content/output/20261210-insight-fridge/final.mp4`（G5 已签） |
| 2 | linseek `gpt-image-2.6-sunburst` 静帧 | 全部分镜/人物卡 | $0.0444/张 | 已生产验证 | `state/policy.yaml` providers.linseek_image；`state/linseek-cost.json` |
| 3 | ComfyUI 本地 LTX-2.3 22B（distilled/nvfp4 + 音频 VAE + gemma 文本编码） | 15s 以内短视频（候选替 tela） | 0 现金，占卡 | 阻塞：官方模板是 2.0 19b 一体包，与 2.3 transformer-only 不匹配，需自搭图 | `curl :8188/object_info` 实测权重；`Comfy-Org/workflow_templates` 的 video_ltx2_* 模板引 19b 文件 |
| 4 | ComfyUI 动作迁移节点族（Wan-Animate / WanDancer / SCAIL / WanMove） | 跳舞线 | 0 现金，需权重 | 阻塞：缺权重 | 同上 `object_info` 含 `WanAnimateToVideo` 等节点；`UNETLoader` 无 Wan-Animate 模型 → 需 >5GB 下载，CFO 批 |
| 5 | RunningHub Kling motion-control（`kling-v2.6-std/motion-control` ¥0.35/s；v3.0-pro ¥1.08/s 未试） | 跳舞线（动作给定） | 8s 实测 ¥2.8；14s ≈ ¥4.9 | **已验证（实测）**：motion 2.2→5.3（快舞参考），角色一致/全耳入镜；限制：参考视频须真人上半身完整，动物视频 `[1525]` 拒 | `research/rd/trials/2026-12-09-kling-motion-control.md`；余额 13.0326→7.4326 实扣 ¥5.60 |
| 6 | RunningHub H3 云端端点（`minimax/hailuo-h3/context-ir-*`） | 本地卡忙时备用出片 | 见 pricing.public.json | 待试跑（阻塞：无 key） | 同上 |
| 7 | RunningHub gpt-image-2 官方（¥0.06–0.19/张起） | 静帧降本候选 | 约我们现价的 1/5–1/2 | 待验证质量 | 同上 |
| 8 | 漫剧 skill 包 `drama-skills`(MIT) / `shuohao-skills`(Apache-2.0) | 搞笑线分镜/提示词/审查 | 0（文本） | 待评估（先读 LICENSE + 读规范） | `TWO-ICE/awesome-manyu`（322 项目，2026-12-07 更新） |
| 9 | RunningHub 云端 LTX-2（`rhart-video/ltx-2/text-to-video-lora`） | 替代本地 2.3 试跑 | 未公开（本地 capabilities.json 无参数/报价） | 待补参数 | `--info rhart-video/ltx-2/text-to-video-lora`（2026-12-09）|
| 10 | RunningHub key 现状 | 所有云端试跑 | — | cn 商用 SHARED + cn 个人 NORMAL + ai 个人 NORMAL 可用；**ai 商用缺** | `--check --account cn/ai` 实测；key 存 `~/.openclaw/openclaw.json`（不在仓库） |

## 本机现状速查（2026-12-09 实测）
- ComfyUI `http://192.168.178.104:8188`：0.47.0 / torch 2.11 cu130 / 68GB RAM；节点 5050 个。
- 已装权重：`minimax_h3`（fl2va int8/int4/pruned、image、ref2va）、`LTX-2.3`（22B dev nvfp4 + distilled + 音频 VAE）、`Qwen-Image-Edit 2511`（fp8 + Lightning 4/8步 + multiple-angles LoRA）、`SCAIL wan2.1 14B`、`Wan2.1 InfiniTalk`、`minimax_music3`、`Ace Step 1.5`、`Flux.2 Klein`、`sam3.1`、`RealESRGAN_x4plus`。
- 未装：Wan-Animate 系列权重。
- 复现命令：`curl -s http://192.168.178.104:8188/object_info -o /tmp/oi.json`，再查 `UNETLoader`/`VAELoader`/`CLIPLoader` 的选项列表。

## 2026-12-10 补：Skill 生态（详见 2026-12-09-skills-scan.md）

| # | 工具/能力 | 适用产线 | 成本 | 状态 | 证据 |
|---|---|---|---|---|---|
| 11 | `zenstory-ai/drama-skills`（MIT，5565★）12 个短剧/漫剧 skill | 搞笑/生活真相 | 0（纯文本） | 已试读（vendor 副本） | `research/rd/trials/vendor/`；`2026-12-10-drama-skills-borrow.md` |
| 12 | `@oh-story/dsh` 0.1.32（MIT，DSH 插件，33 skills + 7 roles + 4 工作台） | 全部视频线 | 0 安装成本；出图/视频按调用计 | **试装过、已按 鸣总 令清理**（2026-12-10 00:4x，环境回退到试装前） | `2026-12-10-oh-story-dsh-trial.md`；`dsh --profile ohstory --dump-config` 组合成功 |
| 13 | `SlavaSexton/ComfyUI-Agent-Kit`（Apache-2.0，128★）ComfyUI/H3 驱动 + 75 提示词配方 | ComfyUI 出片 | 0 | 待读（只读评估） | GitHub API 元数据；README |
| 14 | `eternityspring/shuohao-skills`（Apache-2.0，7608★）拆角色/分镜 | 搞笑线 | 0 | 待读 | GitHub API 元数据 |

## 2026-12-10 补：VoxCPM（TTS / 音色克隆）

| # | 工具/能力 | 适用产线 | 成本 | 状态 | 证据 |
|---|---|---|---|---|---|
| 15 | `ComfyUI-VoxCPM` 节点 + `~/.agents/skills/voxcpm/` skill（VoxCPM2 2B / 1.5 / 0.5B） | 配音线（生活真相旁白、搞笑对白、角色声线） | 0 现金；单次 7–10s；首次下载 4GB | **已装已测**（脚本自检 6.99s→3.2s 音频） | `research/rd/trials/voxcpm/notes.md`、`2026-12-10-voxcpm-skill-handoff.md` |
