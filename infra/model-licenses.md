# 本地模型商用授权核查（G1）

> 2026-12-03 08:30 首次核查｜核查人：lead｜依据：官方 LICENSE / model card / 厂商页面（链接见每行）
> 背景：`company/19-music-mv.md` §9 G1 要求"每个权重查一次 license"

## 结论（先看这张）

| 模型 | 我们用它做什么 | 授权 | 在**爱尔兰（欧盟）**能否商用 |
|---|---|---|---|
| **MiniMax H3**（video + 它的 image 权重重） | 全部出片：剧情、MV 对口型、定妆、机位卡 | **MiniMax H3 Community License**，`Excluded Territories = EU / UK / KR / US`；§V.4 明确"不得在适用区域外使用、展示 Outputs" | ❌ **不能** |
| ACE-Step 1.5 | 出原创歌 | MIT | ✅ 能 |
| Qwen-Image-Edit-2511 / Qwen-Image | 分镜静帧、图像编辑 | Apache 2.0 | ✅ 能 |
| InsightFace `inswapper_128.onnx`（经 ReActor） | 换脸（v1 用过，v2 未用） | 预训练模型**仅非商业研究**，商用需单独授权 | ❌ 不能（除非买授权） |

## 细节与出处

### 1. MiniMax H3 —— 最大风险

- 出处：官方 LICENSE（HuggingFace `MiniMaxAI/MiniMax-H3`，镜像副本 <https://huggingface.co/buckets/jszc520/vdn-minimax-h3-bucket/tree/LICENSE>）
- 原文关键句：
  - `"Excluded Territories" means the European Union, the United Kingdom, the Republic of Korea and the United States of America.`
  - `"Applicable Territory" means worldwide, excluding the Excluded Territories.`
  - §V.4：`You may not use, reproduce, modify, distribute, or display the MiniMax H3 Works or any of their Outputs or results outside the Applicable Territory.`
  - §II：授权 `Solely within the Applicable Territory`
- 含义：**我们团队在爱尔兰（欧盟）运行它、并把它的产物发出去，都属于"适用区域外"**。
- 不是"小公司豁免"能解决的：条款里有 2000 万美元营收门槛那条是**区域内**的额外商业条款，跟区域排除是两回事。
- 官方给出路：§II 写明排除区域的部署"欢迎联系我们取得许可"，商业条款联系邮箱 `api@minimax.io`（主题 `MiniMax H3 licensing - authorization request`）。
- 影响面：**不止 MV**。现有剧情线、定妆、机位卡、H3 单镜出片全部烧的是这套权重。

### 2. ACE-Step 1.5 —— 干净

- 出处：`ACE-Step/Ace-Step1.5`（HuggingFace）+ `ace-step/ACE-Step-1.5`（GitHub），第三方许可清单明确 `ACE-STEP 1.5 — MIT`（<https://huggingface.co/FluidInference/ace-step-webgpu-models/blob/main/THIRD_PARTY_LICENSES>）
- 结论：MIT，可商用、可改、可闭源。

### 3. Qwen-Image / Qwen-Image-Edit-2511 —— 干净

- 出处：`Qwen/Qwen-Image-Edit-2511` model card 与 LICENSE：`Qwen-Image is licensed under Apache 2.0.`（镜像说明 <https://huggingface.co/unsloth/Qwen-Image-Edit-2511/raw/main/NOTICE>）
- 注意：**Qwen-Image 2.1 是另一套授权**（社区讨论过"不可付费使用"），我们用的是 2511，不受影响；以后升级 2.1 要重新查。

### 4. InsightFace inswapper —— 不能商用

- 出处：InsightFace 官方 <http://www.insightface.ai/> / <https://www.insightface.ai/ja/solutions/face-swapping>：代码 MIT，但"**预训练模型仅供非商业学术研究使用**"，商用需单独购买授权。
- 现状：v1 用过 ReActor 换脸（侧脸特写），**v2 成品未使用换脸**，所以条 1 成片不含 inswapper 产物。

## 待办（交给 Owner / CFO 定）

1. **H3 的三条路**（选一）：
   - a) 联系 `api@minimax.io` 拿排除区域授权（周期未知）
   - b) 换引擎：出歌用 ACE-Step（已干净）；画面换 Qwen-Image（静帧）+ 其他可商用视频模型（如 Wan 系 / LTX / 可商用的云 API），产线要重排
   - c) 认风险继续用（不建议：这是账号级、平台级风险，不是单条片的风险）
2. **inswapper**：从默认工具链移除，或买授权后再用。
3. 已产出的 H3 成片（含 12-03 的 MV）在授权问题解决前**不新增发布**；已发的不动，但要知道暴露面。

## 附：核查方法（下次照做）

1. 打开权重所在仓库的 `LICENSE` / model card，只看**官方**仓（不看搬运/二次分发仓）
2. 搜三个词：`Excluded Territory`、`non-commercial`、`commercial use`
3. 结论只写"能 / 不能 / 需另行授权"，不要写"应该没问题"

## 行动记录

- **2026-12-03 08:33** MV 从 09:00 队列撤下（未发布）。
- **2026-12-03 08:40** 今日全队列（4 条）status 改 `blocked`，08:40 兜底任务已删除。
  - 恢复命令（Owner 一句话后执行）：`python3 scripts/resume_queue.py --day 2026-12-03`
  - 或手工把 items[].status 改回 `pending`、删掉 `block_reason`。
