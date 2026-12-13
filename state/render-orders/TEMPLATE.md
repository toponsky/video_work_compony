# 渲染交接单（TEMPLATE · 复制这个填，不要改结构）

> 用法：复制本文件 → 改名 `state/render-orders/<YYYY-MM-DD>-<组名>-<slug>.md` → 填满 → 存盘即交付。
> 交给执行会话：`session-dc0f1373-4aa6-4f1e-b271-23b7f5c5e72b`（独占 GPU，串行跑）。
> 规则见同目录 `README.md`。

---

## 0. 头部（必填）

| 项 | 值 |
|---|---|
| 组名 | `<跳舞组 / 搞笑组 / MV组>` |
| 提出会话 | `session-xxxx` |
| slug | `<YYYYMMDD-系列-短名>`（必须和 `content/output/<slug>/` 一致） |
| 片名 | `<中文片名>` |
| spec 路径 | `content/<日期>/<slug>.json`，`check_spec.py` 结论：`PASS（YYYY-MM-DD）` |
| 优先级 | `P0 / P1 / P2` |
| 期望完成 | `YYYY-MM-DD HH:MM`（执行会话按这个排） |
| 引擎 | `tela` / `ComfyUI:h3_audio_drive` / `ComfyUI:SCAIL` / `ComfyUI:qwen_compose`（可多选，逐步骤写清） |
| 交付给谁签核 | `<组名>`（**执行会话不签核**） |

---

## 1. 这一版要什么（一句话）

```
<例：3 镜 × 5 秒，全身景 + slow dolly in，男主先出镜，无字幕>
```

**跟前一版的差别**（没有就写「首版」）：

```
<例：v2 是近景特写、机位不动 → v3 改全身+运镜>
```

---

## 2. 素材表（缺的写「要执行会话生成」，不要留空）

| 类型 | 路径 | 已有/待生成 |
|---|---|---|
| 场景图 | `assets/scenes/xxx.png` | 已有 |
| 人物卡（A） | `assets/characters/xxx.png` | 已有 |
| 人物卡（B） | `assets/characters/yyy.png` | 待生成：`h3_image.py --prompt "..."` |
| 首帧 / 尾帧 | `content/output/<slug>/stills/s0N.png`、`s0N_end.png` | 待合成：`qwen_compose.py --scene ... --char ...` |
| 驱动音频 | `content/output/<slug>/vo/sNN.wav` | 已有 / 待切（写明起止秒） |
| 母带 / 歌 | `content/output/<slug>/song.wav` | 已有 |
| BGM | 无 | 待生成：tags=`...`，seconds=`N`，bpm=`N` |
| 字幕 | `content/output/<slug>/subs.ass` | 已有 / 待生成 |
| 音效 | —— | 点位见 §4 |

---

## 3. 逐镜表（一镜一行，缺字段执行会话会退单）

| 镜 | 用哪张首帧 | 用哪张尾帧 | 时长(s) | 景别/机位 | 动作（一句话） | 台词（有就填，没有写「无」） | 引擎参数 |
|---|---|---|---|---|---|---|---|
| 1 | `stills/s01.png` | `stills/s01_end.png` | 5.0 | 全身/固定 | | | tela 25 步 |
| 2 | | | | | | | |
| 3 | | | | | | | |

> 若同一镜要「同一个人的不同景别」，**必须写明用哪张人物图**，不许执行会话自选。

---

## 4. 声音与画面

| 项 | 要求 |
|---|---|
| 口播 | H3 原生出声 / 无口播 / 用已切音频 |
| BGM | 有无、音量（默认 `-19dB` 垫底）、是否需要人声闪避（默认要） |
| 音效点位 | 秒:文件:增益，例 `0.4:assets/sfx/sfx-kit/sounds/interface/click-tap-soft.wav:0.5` |
| 字幕 | 有/无；有则「按 h3_prompt 时间锚逐句」或给 `.ass` 路径 |
| 角标 | 左下「AI 生成」：要 / 不要 |
| 片头钩子 | 要（几秒）/ 不要 |
| 响度 | 峰值 ≤ −1.0 dB，整体 −15 LUFS（默认） |

---

## 5. 交付判据（执行会话按这个自检，组按这个验收）

| 项 | 线 |
|---|---|
| 时长 | `X–Y s`（相对 spec 之和 ±0.6s） |
| 分辨率 | 1080×1920 |
| 峰值 / 响度 | ≤ −1.0 dB / ≥ −20 LUFS |
| motion | 每镜 ≥ `<N>`（动作档 4.0 / 对白档 1.0） |
| 口播 | whisper 逐句相似度 ≥ 0.45 |
| 人脸 | 同一个人跨镜不变 |
| 背景 | 同一场景、同一光位 |
| 道具 | 数量全程守恒 |

---

## 6. 禁止事项（写了就必须遵守，违反 = 退单）

```
<例：不要字幕；不要钩子；不许换人物参考；不许让 H3 说话；不许用 tela 做口型>
```

---

## 7. 执行会话的回执（固定格式，别自创）

出片后在 `content/output/<slug>/` 写：

1. `final.mp4`
2. `qc.json` —— `strict_qc.py` 输出；**不要写 `human_checked`**
3. `render-report.md` —— 用了什么参数、重渲几次、每镜 motion、总耗时
4. 队列 `content/queue/<日期>.json` 对应条目 → `status=ready`，note 写「已渲染，待 `<组名>` 签核」

回执报三行：
```
done: <slug> final.mp4 Xs / qc PASS|FAIL(原因) / 重渲 N 次 / 耗时 M 分钟
open: <没做到的部分，或「无」>
next: <交回哪个组签核>
```

---

## 8. 填单自检（发之前过一遍）

- [ ] slug 与 `content/output/<slug>/` 完全一致
- [ ] spec 已 PASS（贴了日期）
- [ ] 每个「待生成」素材都给了生成命令或参数
- [ ] 逐镜表没有空格子
- [ ] 禁止事项写了
- [ ] 期望完成时间填了（不填执行会话默认排最后）
- [ ] 没写「让执行会话自己看着办」这类话

## 9. 「远端死 run」判定规程（2026-12-13 值班经理要求，必须遵守）

**不要凭「本地没收到文件」就判死远端渲染。** 今天 `backlog-dance-v11b` 被执行会话 17:11 误判「远端死 run」，实际是正常跑完、本地客户端没来得及 scp。

**判定死 run 必须同时满足**：
1. **≥20 分钟无新 mp4**（不是「没 scp 回来」）
2. **先看远端输出目录**（`D:\tela\out`）里有没有新的 mp4 / 时间戳更新
3. **再 scp 回收**（回收是拷贝，**不是 taskkill**）
4. **只有「远端目录连续 ≥20 分钟无变化 + 进程已消失」才可按死 run 处理**，并记进 `_inbox`

**禁止**：拿「本地没文件」当判据；未回收先 taskkill。
