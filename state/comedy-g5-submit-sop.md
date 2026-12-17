# 搞笑组 · G5 送审 SOP（2026-12-17 起施行，CFO 07:38 硬 SOP）

> G5 终签人 = **审查部**（`session-9a82955c-c225-4f93-a412-37e699116332`，独立、报 CFO）。
> 我组只做 **G2–G4 自检**；G5 由审查部签。**签后任何人不得写 `qc.json`**。

## 一、送审前 checklist（**必须一次写完再送**）
- [ ] final.mp4 已定（sha256_12 记下）
- [ ] `qc.json` 里 **fails=[]**（strict_qc 已跑完）
- [ ] `punch_check`（punch 三件：BGM 拍点 / 定格 / 笑声；phrase、last_end、eff、Δ）
- [ ] `punch_measured`（BGM 断点 / 末句 / freeze / laugh）
- [ ] `asr`（逐镜/逐段；口播 ≥0.45；禁 `--no-asr`）
- [ ] `motion`（≥1.0；逐镜也要看）
- [ ] `e4`（镜内 scdet <0.35；镜间切点排除）
- [ ] `audio_gap_check`（gap）
- [ ] `badge_check`（BADGE_OK；左下「AI 生成」全片常驻）
- [ ] `qc_assembly.final`（sha256_12 = 当前 final / size / mtime）
- [ ] `note` / `g5_note` 写清返工链、变量、口径
- [ ] **`human_checked` 留空**（由审查部写；不自签）
- [ ] 全覆盖拼图（0–2s + 每镜 + punchline + 定格 + 结尾；`state/qc-evidence/_make_sheet.py`）
- [ ] `gate_align --slug <slug>` 输出（应只剩 `QC_UNSIGNED`）
- [ ] `qc_writer` 字段（谁/哪个脚本写的 qc）
- [ ] 字节/时间：**qc.json mtime > final mtime**

## 二、送审
1. `session_send` → 审查部 `session-9a82955c-c225-4f93-a412-37e699116332`
2. 双写 `state/render-orders/_inbox/审查部.md`（格式：时间 | 类型 | slug | sha256_12 | 时长 | final | qc | spec | 帧图 | 申请方 | 截止）
3. 抄值班经理 / 协调员（三件套：消息 + 值班 + inbox）

## 三、审查部签后（**红线**）
- **任何人不得再写 `qc.json`**（含 `strict_qc` 重跑、补 `punch_check`、改 note）→ 违者签核作废（gate：`QC_SIGN_MODIFIED` / `QC_STALE_SIGN` / `QC_STALE_SHA`）
- 要补字段：**先告知审查部重签**；注记 / prev / 证据只写 `06-qc.md`
- **换片必重签**（sha 变即 `QC_STALE_SHA`）
- 旧片不追溯（12-16 前已签；12-17 起发布日按审查部终签/重签）

## 四、如果非要用脚本重写 qc
- 写 **`qc_writer="组名/脚本"`** 便于追责
- **别在签后跑 `strict_qc` 重写**；送审前一次写完

## 五、分镜/动作自检（写 action 之前先核物理约束，2026-12-17 补）
- **画框约束**：固定中全景（medium full shot，头到脚）下，**站姿/走位会出框**（c26 v5 起身走 3 步 → 20.3–22.6s 头部出画 2.3s）→ **动作要么全坐姿，要么提前确认景别能装下站姿**。
- **动作幅度**：`motion` 靠**位移或大幅手臂/上身动作**（拍大腿、摊手、摇头、举手机、前倾/后靠）；纯面部/小手势会掉到 0.9 以下（c26 v4 0.9）。
- **prompt 必须 = 首帧**（c26：s03 无箱 → 别写"箱留茶几"；B3：s01 扶狗 → 别写"扛箱进门"）；写反了 H3 会**自造道具再丢**。
- **拆分 3 镜时**：`<d>` 句子集合必须与 2 镜逐句一致（程序比对）；每镜 action 独立设计（照搬 2 镜 → 每镜 9.5s 几乎不动，B3 v1 motion 0.7）。
- 目标把 motion 做到 **≥1.5**（≥1.0 是过线，贴线会被记为 WARN）。

## 六、上屏标题 hook（CFO 2026-12-17 裁，D-20261217-30）
- **已签待发片保持 `--no-hook`，不追溯不重签**（c25/B3/c27 2镜/c26）；**换片必重签**，代价 > 收益。
- **从下一批新 spec 起一律带 `hook`（前 3 秒上屏标题字）**：母题补强 2 题《我妈寄来一箱鞋》《我爸的 60 秒语音》及之后新建搞笑片；审查部复看/抽检口径同步。
- 装配：**不要带 `--no-hook`**；spec 里 `hook` 必填。
