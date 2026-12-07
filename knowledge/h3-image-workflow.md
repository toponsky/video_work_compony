# MiniMax H3 图像模型 · 工作流实测（2026-12-01）

> 来源：Owner 给的 `Minimax H3 Image text-to-image.json`（API 格式，17 节点）。
> 本文记录**它是什么、实测数据、能替我们干什么、不能干什么**。工作流原文件与测试图都在 `knowledge/h3-image-test/`。

## 1. 它是什么

不是"图生图手改"，是 **H3 图像模型的文生图工作流**，但因为核心节点支持参考图，所以同时具备「带参考的编辑」能力：

```
ResolutionSelector ─┐
UNETLoader(minimax_h3_image_pruned_int8) → LoraLoaderModelOnly(尘星 @0.8) → KSampler(lcm, 6 步, cfg 1)
CLIPLoader(qwen3vl_32b_minimax_h3, type=minimax) ─┐                     ↑
VAELoader(minimax_h3_image_vae) ──────────────────┴→ MiniMaxH3ImageConditioning → (conditioning, LATENT)
                                                          ↓
                                            ConditioningZeroOut(负向=零) → KSampler ×3(不同 seed) → VAEDecode ×3 → SaveImage ×3
```

- **模型**：`minimax_h3_image_pruned_int8_convrot` + **和 H3 视频同一个 32B 文本编码器**（`qwen3vl_32b_minimax_h3_int8`）+ `minimax_h3_image_vae`
- **LoRA**：`KOOK-Minimax-H3-image-尘星` @ 0.8（人像/影调风格）
- **采样**：lcm、6 步、cfg=1、sgm_uniform → 极快
- **一次出 3 张**：三路 KSampler 只换 seed（原文件 353028… / 341875… / 664509…）
- **分辨率**：`ResolutionSelector` 3:4 + **16 MP**（最大档）→ 实际输出 3552×4736

### 关键发现：这个节点能带参考图

`MiniMaxH3ImageConditioning` 的可选输入：

- `vae`：接上后参考图**同时作为参考 latent 锚定**（不只影响文本编码）
- `images`（autogrow，`image_1…image_n`）：prompt 里用 `<Picture 1>`、`<Picture 2>` 指代；**image_1 是要被编辑的那张**

也就是说：我们只要在 LoadImage 里塞「场景图 + 人物卡」，就是一条 **H3 版的 qwen_compose**。官方节点说明原文：
> Text-to-image, or with images an edit guided by them.

云端缺省工作流里没有 LoadImage 节点，所以它默认只跑文生图。

## 2. 实测（本机 5090，2026-12-01 23:03）

| 测试 | 配置 | 执行耗时 | 输出 | 结论 |
|---|---|---|---|---|
| A 原样跑 | 中文人像 prompt + 尘星 LoRA，3:4 / 16MP，3 seed | **58.0s**（≈19s/张） | 3552×4736 ×3 | 质感极强：毛孔、睫毛、发丝、侧光都对；人像/封面级 |
| B 带参考图 | 场景图 + mother 卡塞进 `images`，9:16 / 1.33MP，1 张 | **11.5s**（热态） | 896×1568 | 出片干净、双脚落地、手正常；但**房间重排、脸换了人** |

测试产物：
- `h3-image-test/t2i-16mp-seed1.png`（A）
- `h3-image-test/ref-scene-mother.png`（B）
- `h3-image-test/compare-scene-card-qwen-h3.png`（场景 / 人物卡 / Qwen 静帧 / H3 静帧 四联对比）
- `h3-image-test/workflow-t2i.json`（原工作流备份）

## 3. 和现有 Qwen 线的正面对比（同一镜 b16 镜1）

| 维度 | Qwen-Image-Edit（现用） | H3 image（新） |
|---|---|---|
| **场景保真** | 高：门洞、晾衣架、沙发位置、茶几/橘子/纸巾盒、窗光都对得上 | **低**：墙变了（相框挂到墙上搁板）、绿萝挪到右边、沙发换了 |
| **人物一致性** | 高：脸和 `mother.png` 基本同一人 | **低**：变成另一位更胖的老太太 |
| 质感/皮肤/发丝 | 好 | **明显更好**（更接近真实摄影） |
| 速度 | 22 步，单张约 1–2 分钟 | **6 步，热态 11.5s/张**（带 2 张参考） |
| 一次多张 | 单张 | **一次 3 张**（省一半时间挑片） |
| 可控分辨率 | 固定 864×1536 | 0.1–16 MP 任意，需再缩到 864×1536 |

**判定**：H3 image 目前**不能**替换分镜静帧（场景+人脸锁不住），但**擅长**单张交付物：封面、头图、脸卡、角色定妆、漫剧角色卡、情绪板。

## 4. 建议用法（三档）

1. **立刻可用**：封面/头图/脸卡。我们的封面一直是「抽帧 + 加字」，用 H3 image + 尘星 LoRA 出 16MP 主视觉再压字，质感直接上一个档。
2. **值得一试**：漫剧（`m-ep01`）角色卡。18 镜的漫剧线最缺「同一张脸跨镜」，H3 的重绘力比 Qwen 强，但恰恰是"跨镜一致"最弱——需要先验证 reference latent 能不能锁脸（B 测里没锁住，可能是 prompt 没强调 `<Picture 2>` 的脸部细节，或 0.8 的 LoRA 权重把参考图压过去了）。
3. **不建议**：直接替换 `qwen_compose.py`。分镜静帧的连续性是命门，场景漂移会让相邻镜穿帮。

## 5. 若要接进管线（待 Owner 决定）

最小实现：`scripts/h3_image.py`，接口对齐 `qwen_compose.py`：

```
--scene a.png --char b.png --prompt "..." --out c.png [--w 864 --h 1536] [--mp 1.33]
[--seeds 3]  → 一次出 3 张，按 G0 静帧闸门人工挑一张
```

- 默认 9:16、1.33MP（≈864×1536），**不要用 16MP**：模型按 2048×2048 面积调优，16MP 只是把图放大，速度 ×5 且不增加细节
- 走同一套 G0：出完先看脚、看手、看场景是否还认得出是我们那间客厅
- 不替换 Qwen，两条线并存：**Qwen 出分镜静帧，H3 出封面/定妆**

## 6. 复核点

- 下次要封面时，用 H3 出 3 张 16MP，比一次「抽帧+加字」的观感
- 若漫剧线立项，先做一次「同一角色卡 + 3 组不同 prompt → 3 张脸是否同一人」的一致性实验，再决定是否把角色卡交给 H3

## 7. 已接入公司（2026-12-01）

脚本：`scripts/h3_image.py`（接口对齐 `qwen_compose.py`，可直接替代调用）

```bash
# 文生图：封面 / 头图 / 情绪板（默认 6 步 lcm、9:16、1.33MP、挂尘星 LoRA）
python3 scripts/h3_image.py --prompt "…" --out cover.png --w 1080 --h 1920 --seeds 3

# 带参考图：<Picture 1>=场景、<Picture 2>=人物卡、<Picture 3>=道具
python3 scripts/h3_image.py --scene a.png --char b.png --prompt "…" --out s.png --w 864 --h 1536

# 不挂 LoRA（要更素的基底质感时）
python3 scripts/h3_image.py --prompt "…" --out x.png --no-lora
```

- 输出像素自动对齐到 32 的倍数（`--w 1080` → 实际 1056）
- `--seeds N` 一次出 N 张，文件名自动加 `_1/_2/…`
- 走的是 ComfyUI 队列，**卡忙照常提交**（见 `roles/rd-manager.md` §队列纪律）

### 首次实拍验证

| 用例 | 命令要点 | 结果 |
|---|---|---|
| 封面 | 1080×1920、2 seed、无参考图 | 35.5s 出 2 张；人物全身、双脚落地、顶部留白够压标题 |
| 带参考图 | 场景+人物卡、864×1536 | 9.4s 出 1 张；但**房间换成另一间、polo 衫变碎花上衣、脸也变了** |

→ 结论固化：**H3 image 只做单张交付物，不进分镜**。公司内指引写在 `company/03-sop-video.md` §3.10、`AGENTS.md` §1、`assets/README.md`。

样例：`content/output/day18-b16-drama-v4/cover-h3_1.png`（封面候选）。
