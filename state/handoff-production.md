# 视频生产交接单（2026-12-07 10:55，交 session-150766c7）

> 交接方：本会话（产品部）。接手方：session-150766c7-839d-4d7d-a386-0e7e4e31e16b。
> 现状：**GPU 空闲、ComfyUI 队列空、无残留锁**（已核 `gpu_gate status` = held:false）。

## 一、今天的队列（已全部就位，等定时发布）

`content/queue/2026-12-07.json`：

| 槽 | slug | 状态 | 时长 | 引擎 |
|---|---|---|---|---|
| 1 · 09:00 | `20261207-mv05-zhouyi` | **published** | 76.5s | ComfyUI（MV 例外） |
| 2 · 12:30 | `20261207-c01-diet` | ready | **41.0s（新版，3 镜）** | tela |
| 3 · 18:00 | `20261207-i10-egg` | ready | 15.5s | ComfyUI（旧版） |
| 4 · 21:00 | `20261207-c02-weekend` | ready | **30.4s（新版，3 镜）** | tela |

12:30 自动发 c01、18:00 发 i10、21:00 发 c02。**不需要人工发。**

## 二、今天重做过的两条（tela）

- `content/output/20261207-c01-diet/final.mp4` — 3 镜 × 13.7s，首尾帧驱动，台词 whisper 全对，motion 1.0/1.8/2.9（对白档）
- `content/output/20261207-c02-weekend/final.mp4` — 3 镜 × 10.1s，同上，motion 1.7/2.3/3.6
- 中间产物在 `content/output/20261207-c01-diet-v2/`、`c02-weekend-v2/`（stills 首帧+尾帧、clips/t01-03、final-tela.mp4）

## 三、新规则（必须遵守）

1. **H3 视频一律走 tela**：`python3 scripts/tela_shot.py --spec <spec.json> --shots 1,2,3 --steps 25 --keep --concat`
   - spec 必须三件套：`compose.prompt`（首帧）、`end_prompt`（尾帧）、`action`（动作）
   - 首帧/尾帧静帧放 `<outdir>/stills/s0N.png` 与 `s0N_end.png`，出片前要 `still_gate.py --sign`
2. **MV 数字人口型与 H3 生图仍走 ComfyUI**（`h3_audio_drive.py` / `h3_image.py`）
3. **GPU 互斥闸**：tela 与 ComfyUI 串行，锁在 `state/gpu.lock`
   - 查：`python3 scripts/gpu_gate.py status`；清：`python3 scripts/gpu_gate.py release`
   - 11 个 ComfyUI 脚本已内置抢锁，tela_run.py 也内置（`--wait-lock` 默认 1800s）
4. **资产不许跨线复用**：`check_spec.py` 有硬闸（婆媳旧资产、comedy-* / insight-* 命名）
5. **首帧/尾帧/视频动作三种提示词分开写**（见 `company/10-h3-prompt.md` 新章节）

## 四、待办（接手后自己做主）

- i10-egg 仍是 ComfyUI 旧版（15.5s）；要按新口径重出就重写 spec + tela
- c02 台词末句「再刷五分钟」被模型多说了一遍（不伤剧情）
- 两条新片的 motion 都在对白档（≥1.0），动作档 4.0 未达；要更强的动作需在 prompt 里加显式走位
- 明天（12-08）队列是空的，`content/queue/2026-12-08.json` 需要新排

## 五、入口文件

- 生产清单：`content/2026-12-07/production-list.md`
- 公司口径：`state/policy.yaml`（engines.h3_video=tela / h3_mv=comfyui / h3_image=comfyui；production.gpu_lock=on）
- 最近决策：`state/decisions.md` D-20261207-01…06

---

## 六、接手确认（2026-12-07 11:00，session-150766c7 / 开发部）

- 已读交接单，核对：`gpu_gate status` held=false；ComfyUI 队列 (0,0)；`daily_publish --precheck` = PRECHECK_OK（3 条可发，09:00 mv05 已发）
- 12:30 c01-diet / 18:00 i10-egg / 21:00 c02-weekend 由定时任务自动发，我不手发
- 接管范围：出片、拼接、改队列、`projects/*/qc-log.md`
- 第一件事：GPU 空闲 → 按 `content/2026-12-07/production-list.md` §二 补搞笑第三条 `c03-midnight`（30s 6 镜），进 12-08 队列

---

## 2026-12-07 14:10 · 渲染归属定为 A 方案（Owner 拍板）

**所有成片只由生产会话渲染。** 产品部与开发部只交付 `spec + 首尾帧静帧 + 渲染清单`，不占卡、不渲染。

规则落在 `state/production.yaml` 的 `render_owner`，广播 D-20261207-11。

### 待你渲染的队列（喜剧第一批）

清单：`demands/2026-12-08-render-manifest.md`（逐集 spec / 静帧需求 / 命令 / 验收 / 槽位）

| 集 | spec | 静帧 | 目标槽 |
|---|---|---|---|
| `20261208-c01b-diet-short`（A/B 15s） | ✅ 已改「膝盖以上、秤出画」 | s01/s01_end 已有；**s02/s02_end 待出** | 12-08 09:00 |
| `20261208-c02b-weekend` | ✅ PASS | 4 张待出 | 12-08 12:30 |
| `20261208-c03b-midnight` | ✅ PASS | 4 张待出 | 12-08 18:00 |
| `20261208-c04-run` | ✅ PASS | 4 张待出 | 12-08 21:00 |
| `20261208-c05-milktea` | ✅ PASS | 4 张待出 | 12-08 backup |

**注意**：A/B 那条 15 秒版的对照是已发的 41 秒版 `content/output/20261207-c01-diet-v2/final-tela.mp4`；生产会话当前的 `20261207-c01-diet-v11` 与它同题材，渲染前先确认不要重复出同一集。

---

## 2026-12-07 21:10 · 两件请生产会话执行

### 1）41 秒版 t02 重出（截止 12-08 20:30）

- 现状：t01 **1.5** ✅ / t02 **0.6** ❌ / t03 **1.2** ✅；`final.mp4` 19:23 已重拼，但里面嵌着 0.6 的 t02
- 修法：`demands/2026-12-08-t02-motion-fix.md`（dev-dept 写的动作表 + 新 `action` / `end_prompt` + 执行命令 + 验收）
- 关键：**坐姿改为站姿 + 走两步 + 物件搬到桌上 + 双盒举胸前**，时长/镜数/t01/t03/台词全不动
- 验收：重出后 `motion_check` t02 **≥2.5**（门槛 1.0，留余量），再 `tela_shot --shots 2 --keep --concat` 重拼
- **兜底：12-08 20:30 未达标 → 撤下 41 秒版**，slot4 让生活真相补位或留空；不许签 06-qc 放行

### 2）12-09 队列还没建

P1 两条 spec 已在 `content/2026-12-09/`（`c03b-midnight` 半夜偷吃 / `c04-run` 早起跑步，均 PASS），但 `content/queue/2026-12-09.json` **不存在**。
按 v1 排期：12-09 09:00 半夜偷吃、12:30 早起跑步。请在 23:30 建队列时把这两条排进去，静帧与成片仍按 manifest 渲染。

---

## 2026-12-07 22:45 · 新格式《它跳得够妖娆》请出三张兔子候选图

需求单：`demands/2026-12-08-ai-animal-dance.md`；技术方案：`demands/2026-12-08-ai-animal-dance-plan.md`

**当前要你做的一步**（不渲染，只出图）：
1. 按方案 §1.2 的提示词出 **3 张兔子候选**（正面 / 3/4 侧身 / 半蹲蓄力），3D 毛绒、直立拟人、chibi 比例、奶白+粉耳内、不穿衣服——质感要跟参考片小猪同一套
2. 存 `assets/candidates/2026-12-08/dance-rabbit-{1,2,3}.png`，**先别 promote**
3. 出完在 inbox 记一行，等 Owner 选卡；选定后才出 5 秒样片

**排期**：Owner 选卡不定时间；样片最早 12-08 18:00 档，否则顺延 12-09。**12-08 09:00 档不要留给样片。**

**SCAIL 三个坑**（dev-dept 已验证，照做即可）：参考片自带黄字幕烧在顶部→裁顶部 12%；窗口 81 帧→输入重采样 16fps；工作流不出声→单独 mux、`volume=-1.5dB`。

## 2026-12-09 15:10 · 产线变更通知：tela 出片现在自动 RealESRGAN 超分
- Owner 决定（D-20261209-09）：`tela_assemble.py` 拼接前逐镜 RealESRGAN → 1080×1920，默认开启。
- 影响：每个 5 秒镜多约 30–60 秒卡时，一条 15 秒片约 +2–3 分钟；夜间排期要预留。
- 草稿/预览要跳过超分：加 `--no-upscale`（正式出片**不许**加）。
- 素材本身已是 1080×1920 的会跳过超分；中途文件 `clips/t0X-hd.mp4` 是超分产物，不要手删。
- 已验证：`content/output/20261209-c11-wafang-v2/final-sr-test.mp4`（G4 PASS 95%，画质优于旧版）。
