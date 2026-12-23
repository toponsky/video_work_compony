# h3_audio_drive 口型/切镜 prompt 规则（2026-12-23 夜班 实证，开发部；复用）

夜班 集1 `20261226-remake-nomeal` 现场（23:37–23:58）：
- `s01-v1`：**1.583s 镜内硬切到双人宽景**（scene 0.579）→ E4 FAIL
- `s01-lock`：构图/E4 过，但 **口型晚 2.8s**（VO 0–2.68s，嘴 2.9s 才动）
- `s02-v2`：**0.625s 硬切到「男+厨房/烤箱」异景**（scene 0.454）→ 人物/声音错位

**真因（夜班定位）**：
1. **prompt 写了首帧里没有的人/多个演员**：`Same two actors in every shot (…另一演员…)` → audio_drive 单首帧下，H3 见「另一演员」→ **切镜换景**（s01/s02 同因）。
2. **`and speaks` + lock 句** → **口型推迟**（s01-lock 晚 2.8s）。

**规则（audio_drive 对话镜）**：
- prompt **只写首帧里出现的人**：s01 只男 / s02、s05 只女 / s03 只男 / s04 无人；**不写 "same two actors"、不写 "另一演员"、不写不在画的人**。
- 动作句用 **`only natural lip movement and subtle head motion`**，**不写 `and speaks`**（避免口型偏移）。
- lock 句保留（`single continuous take, locked camera, one clean frame, no cuts`）。
- 验收：**口型覆盖** = VO 时段内嘴动覆盖（0.2…2.6s 抽帧；晚 >1.0s → 换 seed 单镜重跑）；**scene gt0.20 无镜内硬切**（E4 ±3 帧之外 0）。
- 换 seed 单镜重跑（每镜 ~5min；无台词镜 tela 快）。
- 集2（猫 15s）同法：**单猫镜只写该猫**（防同坑）。
