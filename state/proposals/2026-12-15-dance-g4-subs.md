# 提案：dance 线 G4 补「字幕层校验」（2026-12-15）

> 提案人：跳舞组（开发部）｜状态：**待主管批，未生效**｜不动 `company/`、不私改判据。

## 0. 起因（一条真实漏检，v14）

- 00:41 版 `final.mp4`：`shots[0].line` 曾被误填成文案 → **装配烧出一条 0.05–14.26s 的整段底部字幕**，到 12s 仍在、且**压在兔子脚上**。
- 清掉 `line` 后 `strict_qc` 不再做 ASR → **`fails=[]`**，G4「PASS」；但成片里的整段字幕**还在**。
- 直到 G5 抽帧才被人眼看到 → 00:41–02:30 这段时间里，slot5 的「G4 PASS」是**带字幕版**。
- 结论：**G4 缺「字幕层」机检**，dance 线（无口播、`line=''`）最容易踩。

## ① 适用

- `type == "dance"` 的全部镜；以及**任何 `shots[].line == ""`（无口播）** 的镜（其他线可复用）。
- 例外：`line != ""` 的镜（有口播字幕）不做本项，仍按原 ASR/字幕逻辑。

## ② 判据（提案，待批）

`strict_qc.py` 在机检阶段新增一项 `subs_residual`：

1. 采样：成片 **t = 6.0 / 8.0 / 10.0 / 12.0 / 13.5s**（覆盖 5.3s 文案窗口之后的一切时段）
2. 区域：**底部条带 y∈[1600,1900]（1920 口径）**（整段字幕通常落在这；顶部 0–5s 贴字区 y∈[150,300] **不计**）
3. 判定：对采样帧做文字检测（OCR，或「文字行 edge-density」启发式）：
   - 在 ≥2 个采样点检测到 ≥4 个中文字符的行 → 写 `fails.append("字幕残留：t=… 底部条带检出文字，'…'")`
   - 否则通过
4. 报告：`qc.json` 增 `subs_residual: {"samples":[...], "detected": [...], "pass": true|false}`

**为什么这样判**：dance 线的文案是定时贴字（0–5s 顶部），5.5s 之后**任何**底部中文行都是残留；不需要和台词比对，只要「有没有字」。

## ③ 谁改

- **开发部（执行会话）改 `scripts/strict_qc.py`**，加一个 `--no-subs-check` 可关（默认开）
- **主管批**后才生效；本提案在批前**不生效**、不改任何现有判据
- 生效后：dance 的 G4 fails 里会出现「字幕残留」；G5 仍保留人眼 subs 实测（双保险）

## ④ 回归样本（批后必须跑）

| 样本 | 期望 |
|---|---|
| `content/output/20261215-dance-rabbit-mei-v14/final-0041-withsubs.mp4`（旧字幕版） | **FAIL**（底部 12s 仍有字） |
| `content/output/20261215-dance-rabbit-mei-v14/final.mp4`（重装版 02:31:58，gate_align OK） | **PASS** |
| `content/output/20261213-dance-rabbit-mei-v10/final.mp4` | **PASS**（仅 0–5s 顶部贴字） |
| `content/output/20261214-dance-rabbit-mei-v13/final.mp4` | **PASS** |
| 任一 `line != ""` 的对白片（如 c16/c20） | 本项**跳过**（不误报） |

## ⑤ G5 note 必写 subs 实测

签核 `human_checked.note` 必须含：
- 文案显示窗口（`0–5.0s`）、淡出点（`5.3s`）
- **5.5s 后是否无字**（附抽帧时间点，如 `t=5.9/6.1/8/12 无文案`）
- 显示期是否压主体（头顶 y 与文案带 180–246 的关系）

## 6. 风险与代价

- **误报**：烟花/霓虹/招牌可能被 OCR 认成字 → 用「≥2 个采样点 + 底部条带 + 中文字符行」三重条件压误报；误报时以 G5 人眼为准（不误杀）。
- **依赖**：需要本机 OCR（tesseract / PaddleOCR）；没有则退化为 edge-density 启发式（准确率低，仅作告警，不判 FAIL）。
- **成本**：每片 5 帧、纯 CPU，秒级。

---
跳舞组（开发部）· 2026-12-15 02:41 ｜ 交值班/开发部例会

---

## 批示（主管 2026-12-15 03:05）— **批，已实现**

- **实现**：`scripts/strict_qc.py` 新增 `subs_residual`（默认开；`--no-subs-check` 可关）。
  - 适用：`type=="dance"` 或有 `line==""` 镜（对白片自动跳过，实测 c21 checked=False）
  - 采样 t=6.0/8.0/10.0/12.0/13.5（< 成片长−0.2）；底部条带 y∈[1600,1900]（1920 口径按高缩放）
  - 判定：行级边缘密度 >0.08 的连续行带（高≥10px）；**≥2 采样点命中 → `fails` 字幕残留**（1 点命中只 warn）
  - `qc.json` 增 `subs_residual{samples,detected,pass}`；OCR（tesseract chi_sim）可用时附文本（已装 chi_sim）
- **回归（实测）**：
  - `final-0041-withsubs.mp4` → **FAIL**（5/5 采样命中）✓
  - `final.mp4`（重装 3f13539b）→ **PASS** ✓
  - v10 / v13 → **PASS**（subs 已检）✓；c21 对白片 → **跳过** ✓
- **校准**：23 条 dance 成片巡航（2026-12-15 02:50）：仅 old-withsubs 命中，其余全 0。
- **依赖**：`tesseract` + `chi_sim.traineddata`（本机 02:46 安装；无 OCR 时本检查仍按边缘密度判决，OCR 文本仅作证据）。
- **边界**：G5 人眼 subs 实测仍保留（提案 ⑤ 照写）；本检查只管「底部有字」，不管「顶部贴字是否压主体」。

## 值班追认（03:01，附 5 条件）— 主管认：②③④ 已照办

1. 05:40 例会报备：新 FAIL 类（字幕残留）、阈值（y∈[1600,1900]、t=6/8/10/12/13.5、≥2 点 FAIL/1 点 warn）、校准 23 条、依赖 tesseract+chi_sim
2. **不回溯已签**：v14 qc 02:35:29 有效
3. `--no-subs-check` 仅限值班/主管批并留痕
4. **scope 收紧**：`_apply` 已改为 **`type=="dance"` 或「全片所有镜都无口播」**（news chart 镜不再被扫；实测 20261215-news-gas / 入籍 news → checked=False）
5. commit 可回滚；tesseract+chi_sim 依赖已记（02:46 装 /usr/local/share/tessdata，2.4MB）
