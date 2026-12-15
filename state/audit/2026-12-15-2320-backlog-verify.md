# 独立核验：B3 c27-3shot 可上卡性 + 12-17 长口播/新闻就绪度 + 库存实况（只读）

- 核验人：backlog-verifier（只读；唯一写入=本文件）
- 核验时点：2026-12-15 23:19–23:24（设备本地时间；与日志 UTC 一致，Dublin 冬令时）
- 任务：共享任务板 task-1（D-20261214-42 要求 backlog 可上卡 ≥3；22:02/22:18 心跳报 0；22:58 B3 落盘、23:02:03 起渲；23:05/23:20 心跳报 1）
- 未改任何生产文件 / 未起渲 / 未杀进程 / 未抢锁 / 未写豁免 / 未发飞书；仅跑只读命令与 `scripts/check_spec.py`、`scripts/heartbeat.py::_pick_backlog()`（import，无副作用）

## 0. 一句话结论

1. **B3 `20261216-c27-dogtable-3shot` 确为「0 新图可上卡」**：6 张静帧=2 镜版 4 张静帧的复用（md5 逐张对上，0 张新图），spec PASS（3 warn，其中 2 条字速新 warn、1 条预期 freeze warn），G0 搞笑组 22:58:46 已签，不在 queue/buffer、无 final/qc。**但它 23:02:03 已起渲**，所以 23:18 时点它是 **in-flight，不是「待上卡」**。
2. **`_pick_backlog()` 23:18 真实口径 = 1 条（B3，in-flight 未排除，F4）**；**剔除 in-flight 后真实可上卡 = 0 条**（1 in-flight / 0 idle）。23:20 心跳仍报「可上卡 1 条」。
3. **B3 final 落盘后，`_pick_backlog()` 预计 = []（0 条）**：`_ready()` 有 `final.mp4` 排除；12-17 news 被日期过滤挡（短片须 ≤20261216），longform-03 虽在日期窗内但缺 stills/.feet-checked。
4. **12-17 longform-03**：12-16/ 与 12-17/ **各一份，12-17/ 权威**（12-16/ 是 23:02 的 2 镜 14s 残桩）；权威版 29 镜/150.71s(2.51min)/DH 18 段 72.8s；**check_spec PASS（30 warn，均模板级：无 reveal_line + 29 镜无 end_prompt）**；缺 output 目录/stills/cards/vo/G0 全部未产。**硬伤：`demand.signal` 错写成「AI写作」**（6,291/+10.2%/5,358 万），应为本片 L1「AI绘画」（21,832/+11.4%/1.48 亿）——脚本头写对了、spec 抄错行。
5. **12-17 新闻 `20261217-news-seniorcycle`**：spec 23:14 PASS（10 warn 模板级）；**vo 8/8、drv 8/8、charts 3 张、g0-preview 已出（23:06–23:14）**；**缺**：G0 签认（news 无 stills/.feet-checked 机制）、根 `sources.md`（spec 指根，实际只在 v1/）、5 段 DH 渲染、装配/QC/G5。**0 张付费新图（0 张 LinSeek；3 张图表+1 张 g0-preview 为本地 matplotlib/拼图，现金 $0）**。卡窗 23:45–00:35 → 00:35 出片 → 00:50 闸 → 01:00 G5 → **约 01:10 ready**。
6. **12-17 备货/池**：`content/queue/2026-12-17.json` **不存在**；buffer **20 正选 + 1 备**（fridge，backup-only）；12-17 五档里 **slot2 ricepot / slot3 c23-3shot / slot4 c24-3shot 均池内已签（池内来源 3/5）**，slot1 news、slot5 longform-03 靠今晚新产。**12-17 缺 next-plan P0 #3 要求的 CC 反转/故事型生活真相 1 条**（备货 9 条全为搞笑/长片）。
7. **12-16 22:30 再报（12-17 建队时）按现行 `_pick_backlog` 口径预计 0–1 条，不能 ≥3**（池内成品被 `done_slugs` 排除；news/longform-03 今夜出片后入队列/缓冲池被排除）。补货建议见 §6。

---

## 1. B3 `20261216-c27-dogtable-3shot` 就绪性核验

### 1.1 spec / check_spec
- spec：`content/2026-12-16/20261216-c27-dogtable-3shot.json`（9,075B，mtime 12-15 22:58）
- `python3 scripts/check_spec.py content/2026-12-16/20261216-c27-dogtable-3shot.json` → **PASS（3 镜，3 warn），EXIT=0**：
  ```
  警告：
    - s2: 字速 3.6 字/s（参考 4–8.5）
    - s3: 字速 3.9 字/s（参考 4–8.5）
    - punch.freeze_start=28.04 < 镜头总长 28.50 → 定格会压住末句尾；…
  PASS 20261216-c27-dogtable-3shot.json（3 镜，3 条警告）
  ```
- 对照 2 镜版 `20261216-c27-dogtable.json`：PASS（2 镜，**1 warn**：仅 freeze 24.58 < 25.0）。→ **B3 新增 2 条字速 warn**（9.5s 槽只放 2–3 句，s2/s3 低于 4 字/s 参考下限；s2/s3 存在空转/H3 补静默风险，待渲染后看 gate phrase）。freeze 28.04<28.50 为已知预期警告（spec note 写明「punch 25.4/28.04/28.09 待渲后按 gate phrase 校」）。

### 1.2 时长 / 台词 / seeds
| 项 | 2 镜版 | B3 3 镜版 | 结论 |
|---|---|---|---|
| 镜数 | 2 | 3 | 2→3 |
| 时长 | [13.0,12.0]=25.0s | [9.5,9.5,9.5]=28.5s | 3×9.5s ✓ |
| seeds | [88300051,88300052] | [88300051,88300051,88300052] | 对齐 88300051/51/52 ✓ |
| 台词（去空白） | 109 字 | 109 字 | **逐字一致 ✓**（仅镜间空格不同；8 句顺序一致） |
| `<d>` 锚句 | 8 句 | 8 句 | 逐句一致 ✓（40/32/35 字 = 3/2/3 分） |
- 逐字校验命令：`norm=re.sub(r'\s+','',line)` 后 `l3==l2` → True，len 均 109；8 句 token 列表相等；两侧 `h3_prompt` 的 `<d>[Chinese] …</d>` 8 句完全一致。
- punch：B3 `punchline_at 25.4 / freeze_start 28.04 / laugh.at 28.09`（均**估**，待渲后实测）；`punchline_text` 由「它年纪比你大」扩为「她说你后吃，它年纪比你大」（与 3 段分词对应）。

### 1.3 stills 6 张 md5 ↔ 2 镜 4 张（0 新图 ✓）
| B3 文件 | md5 | 对应 2 镜版 | 2 镜 md5 |
|---|---|---|---|
| s01.png | `939a81779e3717b94c9000f97572dbc1` | s01.png | 同 |
| s01_end.png | `ed448608b90794a9121f5fb928c91d9a` | s01_end.png | 同 |
| s02.png | `ed448608b90794a9121f5fb928c91d9a` | **= s01_end.png** | 同 |
| s02_end.png | `59b021811039821260c7020949fd8d42` | **= s02.png** | 同 |
| s03.png | `59b021811039821260c7020949fd8d42` | **= s02.png** | 同 |
| s03_end.png | `7dd23220867a7b7a3e34cd37763ffe0b` | s02_end.png | 同 |
- 6 张 = **4 个唯一 md5**，全部命中 2 镜版 4 张 → **0 新图 ✓**（`still_feet_sheet.png` 为重新拼版，md5 不同属预期）。
- 复用映射与 `.feet-checked` 自述一致：s01/s01_end←原 s01/s01_end；s02/s02_end←原 s01_end/s02；s03/s03_end←原 s02/s02_end。

### 1.4 G0 / queue / buffer / 产物 / 起渲
- `content/output/20261216-c27-dogtable-3shot/stills/.feet-checked`：`signed_by=搞笑组`、`signed_at=2026-12-15T22:58:46`、`sheet=still_feet_sheet.png`、`verdict=人工已看：c27 3 镜小样 G0（静帧全部复用 c27 现有 4 张，0 新图…）`。
- 不在队列：`content/queue/2026-12-16.json` 5 条 = news-sppi / insight-sweater / c19-deposit / c29-onebite / longform-02；`content/queue/2026-12-17.json` 不存在。→ B3 未进任何 queue ✓
- 不在缓冲池：`state/buffer.json`（scanned_at 23:20:16；20 正选+1 备）无 B3 ✓
- 产物状态（23:22 核）：`content/output/20261216-c27-dogtable-3shot/` 仅 `stills/`、`clips/`（p01–p03.txt、**t01.mp4 23:08、t02.mp4 23:15**，t03 未落）、`build_shot.log`、`bgm-loop.wav` 23:16；**无 final.mp4、无 qc.json、无 clips_hd** → 未完成。
- 起渲：`gpu.lock`={"engine":"tela","pid":46099,"started":"2026-12-15T23:15:59"}（t03 持锁）；进程 `tela_shot.py 43265` → `tela_run.py 46099` → `tela.exe`（ssh 192.168.178.104）跑 **s3（t03）**；`build_shot.log`：s1 done 412s、s2 done 424s、s3 221 帧/25 步/首尾帧（23:16 起，ETA ~23:23）→ 之后超分/装配 ~3–6min → **final 预计 ~23:27–23:30**（与 23:10 值班账「~23:27–28 释卡」一致；硬约束是不抢 23:30 夜班 12-17 新闻卡）。
- 附带观察：`build_shot.log` 里 t01/t02 各 412/424s，单镜 ≈7min（3×9.5s 小样总渲时 ~21min），与 c25-3shot（20.9min）/c26-3shot（20.3min）一致。

**1 结论：B3 是真实、干净的「0 新图」小样（同题/同台词/同 4 张静帧/同 seeds 88300051/51/52，只改 2→3 镜×9.5s，严格单变量第 4 例），检查 PASS、G0 已签、未入队未入池；唯一新增风险是 s2/s3 字速 3.6/3.9 偏低 + punch/freeze 三处时间点仍为估值，需渲后实测校。但 23:18 时它已在渲（in-flight），不是待上卡库存。**

---

## 2. `_pick_backlog()` 现口径 / 为何 B3 在渲仍被算「可上卡」/ final 后预计

### 2.1 现状实测（23:19:45）
```
$ python3 -c "import sys;sys.path.insert(0,'scripts');import heartbeat as hb;print(hb._pick_backlog())"
['20261216-c27-dogtable-3shot']
```
- 23:05:16 心跳 `backlog-stock: 可上卡 1 条（目标 ≥3）`（`state/heartbeat.log` 末段）；23:20:16 仍 `可上卡 1 条` + `DEDUP backlog-low`。
- 全量扫描（无日期过滤，`stills`+`.feet-checked`+无 final/qc+非 queue/buffer+有 demand）→ 也只有 `['20261216-c27-dogtable-3shot']` 这 1 条。

### 2.2 代码口径（`scripts/heartbeat.py`）
- `def _pick_backlog()`：L393；`q_slugs` 读全部 `content/queue/*.json` L405–410；`done_slugs` 读 `state/buffer.json` items L413–417。
- `_ready(slug)` L421–429：**只排除** ① 在 queue ② 在 buffer ③ 有 `final.mp4`/`qc.json` ④ 无 `stills/` 或无 `stills/.feet-checked`。**没有任何 in-flight 判据**（不查 `gpu.lock`、不查 `state/render-orders/`、不查 `tela_*` 进程、不查 `clips/`、不查 `content/output/<slug>/` 是否已有渲染中间产物）。
- 来源：先 README 声明（L433–445），否则扫 `content/*/*.json` 带 demand 的 spec（L447–455）。
- 日期过滤 L456–468：`d1=today+1`（短片）、`d2=today+2`（slug 含 longform/talkhead/long-01 的长口播）；今天（12-15）`d1=20261216`、`d2=20261217`；`out[:3]` L469。
- 播报：`check_backlog_stock` L616–631，仅 `22<=hour<=23` 运行，`n<3` 发 `backlog-low`（ttl 12h，22:18 已响、23:05/23:20 被 DEDUP）。

### 2.3 为何 B3 在渲仍被算「可上卡」（F4 实例）
- B3 22:58:39 spec / 22:58:46 `.feet-checked` 落盘 → 23:02:03 起渲（gpu.lock=tela）→ 23:05 心跳报 1、23:20 仍报 1。期间 B3：stills+`.feet-checked` 在、无 final/qc、不在 queue/buffer → `_ready()` 恒 True，**只要没 final/qc 就一直是「可上卡」**。
- 风险：`check_gpu_window` 的 auto-dispatch（L360 `cand=_pick_backlog()`，白天窗空转 ≥20min 时派单）会把正在渲/已渲完未 QC 的条目当候选再派；本晚 23:00 后的急报正是靠人核才没重复派。与 19:03 alarms 记录的 F4（c25-3shot in-flight 被返回）同源，**F4 未修**。
- 附带：`_gpu_busy` 是否含 `strict_qc` 等 CPU 重活属另一项（22:02 audit 交办），不在本次核验范围。

### 2.4 B3 final 落盘后预计返回
- `final.mp4` 一出现，`_ready()` L426 立即返回 False → B3 从列表消失。
- 其余候选：12-17 news slug `20261217-news-seniorcycle`（非长口播，今天须 ≤20261216）→ **被 L468 日期过滤挡掉**；`20261217-longform-03`（含 longform，≤20261217 通过日期窗）但 `content/output/20261217-longform-03/` 尚不存在、无 `stills/.feet-checked` → `_ready()` False；12-17 备货 2 镜/3 镜成品全在 buffer（`done_slugs` 排除）；12-17 slot2/3/4 池内成品也在 buffer → 排除。
- **结论：B3 final 落盘后 `_pick_backlog()` = []（0 条），直到有新的「G0 已签、未渲、未入池、日期窗内」spec 落盘。**

---

## 3. 12-17 长口播续集 `20261217-longform-03`

### 3.1 两份 spec 与权威性
| 路径 | 大小/mtime/md5 | 内容 | 判定 |
|---|---|---|---|
| `content/2026-12-16/20261217-longform-03.json` | 1,894B / 23:02:08 / `c255eda384052432aa30809c3c4bd6a5` | **残桩**：v1、2 镜（s0 8s + s9 6s）、14.0s、DH 0 段 0s、「总 14.00s = 0.23 分钟」 | 过期草稿，**非权威，应清理/归档** |
| `content/2026-12-17/20261217-longform-03.json` | 10,451B / 23:03:45 / `faeb2ad99025248702f1408446c4e51c` | **权威**：29 镜（card 2 + dh 18 + chart 9）、150.71s=2.51min、DH 18 段 72.8s(48.3%)/335 字、图表旁白 9 段、片头 8s+片尾 6s；`source_script=content/2026-12-17/longform-03-3min-script.md` | ✓ 与 23:10 值班账「23:03→content/2026-12-17/」一致 |
- 两份同 slug（`20261217-longform-03`），输出目录共用 `content/output/20261217-longform-03`。`build_make_spec_lf03.py` L4 `OUT='content/2026-12-17/20261217-longform-03.json'` → 12-17/ 是生成目标。**12-16/ 残桩是同 slug 重复，任何按 `content/*/*.json` 扫描/建队/装配的工具都可能先读到残桩（12-16 字典序在前）→ 建议立即删除或改名 `.bak`。**

### 3.2 check_spec
- 权威版：`check_spec.py content/2026-12-17/20261217-longform-03.json` → **PASS（29 镜，30 warn；EXIT=0）**：`没有 reveal_line` + 29 镜 `没有 end_prompt（尾帧）`。属长口播 card/chart+DH 结构的模板级警告（对照 longform-02：31 镜 35 warn 同型，已过闸上线）。
- 残桩：PASS（2 镜 3 warn）。

### 3.3 就绪度与缺口
- spec ✓、脚本 ✓（`longform-03-3min-script.md` 3,303B，23:03；717 字含脚注，正文 CJK 624 / 去标点 642 字；spec 台词 692 字符/624 CJK，符合 ≤720 字约束；DH 18 段 23–25 字/段，均 ≤24 字、≤5s ✓）。
- **output 目录不存在**：`content/output/20261217-longform-03/` MISSING → **stills/cards/vo/G0/G5/qc/final 全部为 0**。
- 卡片/静帧缺口（spec 引用 cards/）：`cards/s0-title.png`、`s9-end.png`、`c1-asr.png` 可复用 longform-02 的（存在于 `content/output/20261216-longform-02/stills/`）；但 **`s1-open.png`、`s2-face.png`、`s3-prop.png`、`s4-digit.png`、`s5-text.png`、`s6-license.png` 6 张在 `content/`、`assets/` 下均不存在**（`build_make_spec_lf03.py` L6–7 定义了 s1-open/s2-face/s3-prop 等，但 shots 实际只用了 s3-prop/s4-digit/s5-text/s6-license；s1-open/s2-face 在 shots 未引用，可忽略）→ **需要新做 4 张卡（s3-prop/s4-digit/s5-text/s6-license）+ 复用 3 张 + 合成 stills 目录与 `.feet-checked` G0**。
- vo：spec 引 27 个 `vo/dh01–18.wav` + `vo/ch01–09.wav`，**均不存在**（需 VoxCPM/TTS 生成 27 段 + 时长回填；spec 时长目前是 4.6 字/秒估算）。
- 图表：`charts`: `cards/c1-asr.png` 复用 longform-02；其余 `s4-digit/s5-text/s6-license` 等为 matplotlib 卡（0 新图；本地）。
- 需求证据（关键缺陷）：**`demand.signal="小红书「AI写作」搜索 6,291（30 日 +10.2%）、阅读 5,358 万（+77.4%）"`、evidence 指 `longform-topics.md #2`** —— 这是选题 #2《AI 写作》的数字；本片标题/脚本是选题 **#3《AI 绘画接不了单的 5 个原因》**，正确 L1 在 `research/market/longform-topics.md` L31–32：**「AI绘画」搜索 21,832（+11.4%）、阅读 1.48 亿（+34.5%）、笔记 37,272**（脚本头 L4 已写对）。**spec 的 demand 抄错行**（`build_make_spec_lf03.py` L65 硬编码 AI写作）；两份 spec 同错。→ 进队列/审稿前必须改，否则 L1 证据与题目不符（G2/证据闸风险）。另 spec `type="news"`（长口播沿用了 news 模板），slug 含 longform，`_is_long` 仍识别为长口播，日期窗无碍。

### 3.4 23:25 开卡前三样核（题+spec、spec+脚本、G0）还差什么 / ETA
- 口径来源：`demands/2026-12-15-tonight.md` §六「23:25 开卡前三样核：12-17 新闻（题+spec）、longform-03（spec+脚本）、c26-3shot（spec+G0）全齐」。
- 实核（23:22）：
  | 项 | 要求 | 现状 | 差 |
  |---|---|---|---|
  | 12-17 新闻 | 题+spec | 题/spec 23:14 已落（md5 `c34854b0…`，PASS） | **✓ 齐** |
  | longform-03 | spec+脚本 | spec 23:03:45（权威版）+ 脚本 23:03 已落 | **✓ 齐**（但存在 12-16/ 残桩 + demand 抄错，须改） |
  | c26-3shot | spec+G0 | 已 G5 进 buffer（22:59:44），final `67ddbdf0` | **✓ 齐**（已成品，不再占卡） |
- **三样核本身全绿**；但**距「能开渲」还差**：longform-03 需 cards 4 张 + 复用 3 张 → stills/.feet-checked G0 + 27 段 vo（含实测时长回填）+ 校 demand；news 需 G0 签认 + 5 段 DH 渲染 + 装配。
- ETA（按 `demands` 时间表 + news 渲染单）：
  - news 卡窗 **23:45–00:35**（`state/render-orders/2026-12-17-新闻组-20261217-news-seniorcycle.md` §四：VO/drv 23:14 已出 → 23:50–00:31 5 段 DH 654 帧 → 00:35 出片 → 00:50 闸 → 01:00 G5 → 01:10 报）。
  - longform-03：**00:50–03:10**（DH 18 段 ≈1.7h + 超分 20min + 装配/QC 30min）→ **~03:10–04:30 G4/G5 收尾**；**前提是 00:50 前 cards+G0+vo 齐**；若 00:50 卡窗未齐 → 按 22:40 值班口径「00:50 不硬开」；12-17 slot5 无池内备选 → 空 + `empty_slots:[5]` + 报备。
- 风险：longform-03 的 4 张卡 + 27 段 vo + G0 都压在 00:50 前，谁做/多久没有落单（`state/render-orders/` 下无 longform-03 渲染单）；动画/产品部排班需现在确认。

---

## 4. 12-17 新闻 `20261217-news-seniorcycle`

- spec：`content/2026-12-17/20261217-news-seniorcycle.json`（7,133B，23:14，md5 `c34854b015b0b11dc86ab97186d0fc25`）；title《爱尔兰高考改革放慢：数学、爱尔兰语、家政新考纲给更多时间，高阶数学加分要复审》；**9 镜 / 48.542s ≤60s**；publish `{date:2026-12-17, time:08:30, slot:1, platforms:[sph,xhs]}`；政策类 72h 例外（首次公开 2026-12-15 18:20 → 38.2h，值班 23:05 批，D-20261211-02）。
- check_spec：**PASS（9 镜，10 warn；EXIT=0）**（无 reveal_line + s1–s9 无 end_prompt，与 12-16 news-sppi 同型）。
- 就绪度：
  | 项 | 状态 |
  |---|---|
  | 题/spec | ✓ 23:14（title/short/event_date/hook_in_first_3s/caliber/sources_first_hand 全） |
  | vo | ✓ `v1/vo/` 8/8（hook,s2,s3,s4,p1,p2,p3,m2；23:08–23:13；VoxCPM2 实测，见 spec.vo_note） |
  | drv | ✓ `v1/drv/` 8/8（23:14:00–05） |
  | charts | ✓ 3 张 `v1/charts/c1-timeline.png / c2-reviews.png / c3-change.png`（23:06，matplotlib 本地） |
  | G0 | **`v1/evidence/g0-preview.png` 已出 23:06**；news 无 stills/.feet-checked 机制（按 12-16 news-sppi 先例 G0 = g0-preview，无正式签核戳）→ **待新闻组/值班签认**；check_spec 不检（`check_feet_gate` 只在有 stills 目录时生效，`scripts/check_spec.py` L91–94） |
  | sources | `v1/sources.md` ✓ 23:03；**根 `content/output/20261217-news-seniorcycle/sources.md` 缺**（spec `sources_md` 指根；12-16 news-sppi 曾遇同坑 16:26 补复制）→ 需补复制 |
  | subs | ✓ `subs-v2.ass` 23:14（v1 23:06 留档） |
  | 渲染/装配/QC/G5 | **0**：无 final/qc、无 dh-*.mp4、无 clips；output 下未起渲 |
- 新图：**0 张付费新图**（0 张 LinSeek；3 张 matplotlib 图表 + 1 张 g0-preview 拼图，本地 CPU，现金 $0）→ 落在「0–2 新图」预算内（实际 0 张）。
- 预计可上卡/出片（`state/render-orders/2026-12-17-新闻组-20261217-news-seniorcycle.md` §四）：卡窗 **23:45–00:35**（B3 释卡后 23:45–23:50 起，5 段 DH 654 帧）→ **00:35 出片** → 00:50 闸 → **01:00 G5** → **01:10 报/可判 ready**。12-17 队列 12-16 22:30 建队时先按 pending 写 slot1，01:10 G5 后回填 ready。
- 备注：渲染单是 23:14 写的，`申请：新闻组 2026-12-16 23:35`（设备时间写法，即本地 12-15 23:35）；23:20 前若 CSO RPPI 上线则改 RPPI（23:06 复查仍 404）。
- 风险：① G0 无签核戳（仅 preview 文件），谁签/何时签未落；② 根 sources.md 缺；③ 卡窗 23:45 起，若 B3 装配拖过 23:30 会挤压新闻；④ 5 段 DH 仅 45min 卡窗，无 buffer 备选（新闻无备选，失败即 slot1 空+报备）。

---

## 5. 12-17 备货 / 池 / 各档来源

### 5.1 队列与池
- `content/queue/2026-12-17.json`：**不存在**（12-16 queue 5 条已 ready；12-17 队列由 12-16 22:30 建队班写）。
- `state/buffer.json`（23:20:16 重扫）：`approved_total=65`、**buffer_items=20（正选）、backup_items=1（备=`20261210-insight-fridge`，backup-only 不计可用）**。20 正选：c23/c24/c25/c26/c27 2 镜（5）+ c23/c24/c25/c26 3 镜（4）+ c28-sweater、c29-onebite、c19-deposit（3）+ ricepot、egg、wrapfilm、washveg、toothpaste（5）+ dance v6b/v11/v12 + rabbit-mei-b3（4? 实际：b3、v6b、v11、v12）+ longform-01（1）→ 与 buffer 文件逐条一致；**c27-3shot 尚不在池**（渲中）。
- 12-16 已用 4 条池内（sppi、sweater、c19、c29）不在 buffer（`queued_slugs` 排除）；longform-02 亦不在 buffer（已进 12-16 queue slot5）。

### 5.2 12-17 各档来源（demands/2026-12-15-tonight.md §三）
| slot | 档 | slug | 来源 | 现状 |
|---|---|---|---|---|
| 1 | 新闻 08:30 | `20261217-news-seniorcycle` | 今晚新产 | spec+vo+drv+charts+g0-preview 齐；**待 G0 签认+渲+装配+QC+G5**；ETA 01:10 |
| 2 | 生活真相 08:30 | `20261212-insight-ricepot` | **池内** | ✓ buffer（16.25s，G5 生活真相组 12-12 16:17:19）；0 生产 0 新图 |
| 3 | 搞笑 12:30 | `20261216-c23-sausage-3shot` | **池内** | ✓ buffer（29.0s，G5 搞笑组 12-15 15:28:14）；0 新图 |
| 4 | 搞笑 18:00 | `20261216-c24-quilt-3shot` | **池内** | ✓ buffer（29.0s，G5 搞笑组 12-15 17:13:34）；**注意：`state/longform-03-verdict`/`longform-verdict.md` 记其 seeds 建错（88400011×2+12 vs 2 镜 88300021/22）→ 缺陷样本/旁证，只作「同形态不同 seed」，不可归因「镜数」** |
| 5 | 长口播 18:00 | `20261217-longform-03` | 今晚新产 | spec+脚本；**缺 cards/stills/vo/G0**；ETA 03:10–04:30；无池内备选 |
- 备选（池内已签，0 新图）：B1 `20261213-insight-wrapfilm`（buffer ✓）、B2 `20261216-c23-sausage` 2 镜（buffer ✓）、B3 `20261216-c24-quilt` 2 镜（buffer ✓）／备 c25-orange（buffer ✓）。
- 12-17 备货盘点：9 条 = c23/c24/c25/c26/c27 2 镜 + c23/c24/c25/c26 3 镜（均 buffer）；B3 c27-3shot 若 G5 过 → 第 10 条。
- **缺口（next-plan P0 #3）**：`state/next-plan.md` L263 要求「12-16 22:30 建队班在 12-17 队列排 **1 条反转/故事型生活真相**（spec 标 type=insight + story/reversal）」；但 12-17 备货 9 条全为搞笑/长片，唯一生活真相是 ricepot（说教型 FIFO）→ **CC 反转首验仍无候选**。这是 12-17 队列的硬缺口，且与 backlog 补货可合并解决（见 §6）。

---

## 6. 结论与补货建议

### 6.1 23:18 时刻「可上卡」真实口径
| 口径 | 条数 | 明细 |
|---|---|---|
| `_pick_backlog()` 现返回（in-flight **算**，F4） | **1** | `20261216-c27-dogtable-3shot`（23:02:03 起渲，t01 23:08 / t02 23:15，t03 23:16 起） |
| **真实可上卡（in-flight 排除）** | **0** | 无其他 G0 已签、未渲、未入池、日期窗内 spec |
| 12-17 可排期池内成品（buffer，非 backlog 口径） | **3 指定**（池总 20 正选+1 备） | ricepot / c23-3shot / c24-3shot（+备选 4 条） |
- 也就是说：**22:02/22:18 的 0 与 23:05/23:20 的 1 都是同一口径下的数字；「1」不是真库存，是已经在渲的 B3**。D-42「≥3」在今天从 22:30 到 23:24 从未真实满足（0 → 1 in-flight）。

### 6.2 12-16 22:30 再报时能否 ≥3
**按现行 `_pick_backlog()` 口径：不能（预计 0–1 条）。** 逐条推演（12-16 22:30 时 `d1=20261217` 短片、`d2=20261218` 长口播）：
- 12-17 news / longform-03：今晚 00:35 / 03:10–04:30 出 final → 入 12-17 队列（`q_slugs`）与 buffer（`done_slugs`）→ 排除（且 `final.mp4`/`qc.json` 也在排除项）。只有它们**今晚失败/未完成**时才会以 1–2 条出现，且那本身是要报的异常。
- c27-3shot：今晚 final ~23:28 → G4/G5 → 入 buffer → 排除。
- 12-17 备货 2 镜/3 镜（9 条）+ 池内 20 条：全在 buffer → **全部不算 backlog**（这是结构性错位：12-17 队列建队靠池内成品，却不在 D-42「可上卡」计数里）。
- 12-17 无第 4 条未渲 spec；c26-3shot 已 G5 进池。
→ **≥3 仅在两种情况下成立**：① 口径改（把 buffer 正选计入「可上卡/可排期」）；② 12-16 22:30 前新增 ≥3 条「0 新图、G0 已签、未渲、未入池」spec（并保持不渲）。

### 6.3 补货建议（可执行，按优先级）
1. **先正名口径（今晚就写进 D-42 修订）**：区分两个数——`backlog 待渲 spec 数`（现 `_pick_backlog`，今晚 1=in-flight、真实 0）与 `可排期库存`（buffer 20 正选+1 备，含 12-17 slot2/3/4）。建议 D-42 的「≥3」改为「可排期库存 ≥3」或「待渲 spec + 池内正选 ≥3」；否则在「池超目标 12（现 20+1）、每晚只产 2–3 条新片」的现实下，22:30 的 backlog-stock 会**结构性天天 <3**，`backlog-low` 变常态噪音（22:18 起已连响、ttl 12h 遮蔽）。
2. **修 F4（开发，12-16 例会）**：`_ready()`（`scripts/heartbeat.py` L421–429）增加 in-flight 排除：`gpu.lock` pid/owner 对应、`state/render-orders/` 未完成单、`content/output/<slug>/clips/t*.mp4` 或 `build_shot.log` 存在、`tela_shot/tela_run/strict_qc` 进程匹配即视为 in-flight。否则 auto-dispatch（L360）会重复派正在渲/待 QC 的条目；建议同时把「`_gpu_busy` 含 strict_qc」一起修（22:02 audit 交办）。
3. **要「待渲 spec ≥3」就定向备 3 条「0 新图、不渲、先签 G0」**（12-16 22:30 前）：
   - **12-17 CC 反转/故事型生活真相 1 条**（补 next-plan P0 #3）：用现有道具/场景静帧做 0 新图反转（先后果+人物动作、底牌后置），落 `type=insight` spec + G0，**不渲** → 同时补 P0 缺口 + 1 条 backlog；
   - **12-18 长口播-04**：从 `research/market/longform-topics.md` 选 1 条未用 L1 题（如选题 #1「AI 做短视频的账本」已用；#2 写作待用；#4 AI视频坑），12-16 白天落 spec+脚本+G0（长口播日期窗 ≤12-18 可进）→ 第 2 条；
   - **干净单变量 3 镜变体 1 条**：选 1 条 2 镜（c19/c29/c28 等，先核 2 镜 seed 与台词拆分），同 seeds 只改镜数 2→3×9.5s、0 新图，G0 后**不渲** → 第 3 条；注意 c24-3shot 的 seeds 错例不可再犯，且不拿 c25/c26/c27 3 镜重复计数（已在池）。
   - 纪律：这 3 条必须「G0 签了但不渲」才计入 backlog；一旦起渲又回到 in-flight，final 后即清零。
4. **12-17 缺口优先于凑数**：① 新闻根 `sources.md` 补复制 + G0 签认（否则 12-17 slot1 卡在签核）；② longform-03 的 **demand 改 AI绘画**（21,832/+11.4%/1.48 亿，evidence 指 #3）+ 删 12-16/ 残桩 + 00:50 前 cards/vo/G0 落单（谁做写进 render-order）；③ 12-17 slot4 用 c24-3shot 时按 longform-verdict 注明「缺陷样本/旁证」，不得写「3 镜稳」；④ next-plan P0 #3 的反转条若 12-16 22:30 前补不出，12-17 复盘要按 P0 写明「CC 首验未执行第 N 天」。

---

## 7. 23:23 补记（核验收尾时点，仅状态更新，不改结论）

- **23:23:18**：B3 `clips/t03.mp4` 已落（5,434,066B；`build_shot.log`：`[tela] s3 done 403s`、`[gpu] 释放锁（tela）`）；`state/gpu.lock` 已消失（tela 释卡）→ **3 镜 clips 齐（t01 23:08 / t02 23:15 / t03 23:23，412+424+403s）**，进入超分/装配/QC（CPU）。`final.mp4`/`qc.json` 截至 23:23 仍未落。
- 对结论影响：无。① `_pick_backlog()` 在 t03 落盘后、final 落盘前**仍返回 [B3]**（仍 in-flight，F4 继续）；② final 落盘后预计 `[]`；③ 23:28–23:30 是否释卡给 12-17 新闻卡窗（23:45 起）为下一步观察点；④ **23:20 心跳 `pool: 20 条可上档`、`backlog-stock: 可上卡 1 条`** 与本次实测一致。

## 附：本次核验命令与关键证据索引
- `python3 scripts/check_spec.py content/2026-12-16/20261216-c27-dogtable-3shot.json` → PASS 3 warn；同 2 镜版 PASS 1 warn
- `md5 -r content/output/20261216-c27-dogtable-3shot/stills/*.png` ↔ `content/output/20261216-c27-dogtable/stills/*.png`（见 §1.3 表）
- `cat content/output/20261216-c27-dogtable-3shot/stills/.feet-checked`（搞笑组 22:58:46）
- `python3 -c "…hb._pick_backlog()…"` → `['20261216-c27-dogtable-3shot']`；`state/heartbeat.log` 23:05:16 / 23:20:16 `backlog-stock: 可上卡 1 条`
- `scripts/heartbeat.py` L393–469（`_pick_backlog`/`_ready`/日期过滤）、L616–631（`check_backlog_stock`）
- `scripts/check_spec.py` L76–104、L399（G0 只在有 stills 目录时检查）
- `content/2026-12-16/20261217-longform-03.json`（1,894B, md5 `c255eda…`）vs `content/2026-12-17/20261217-longform-03.json`（10,451B, md5 `faeb2ad…`）；`content/2026-12-17/build_make_spec_lf03.py` L4/L6–7/L65
- `content/2026-12-17/longform-03-3min-script.md` L1–4（L1 引用 AI绘画 21,832/1.48 亿）；`research/market/longform-topics.md` L21–32
- `content/2026-12-17/20261217-news-seniorcycle.json`（md5 `c34854b0…`）；`content/output/20261217-news-seniorcycle/v1/{vo,drv,charts,evidence,sources.md,subs-v2.ass}`
- `state/render-orders/2026-12-17-新闻组-20261217-news-seniorcycle.md` §四（卡窗 23:45–00:35 / 00:35 出片 / 01:00 G5 / 01:10 报）
- `state/buffer.json`（23:20:16：20 正选+1 备）；`state/buffer-pool.md`；`state/longform-verdict.md`（c24-3shot 缺陷样本口径）
- `state/next-plan.md` L263（12-17 CC 反转 P0）；`demands/2026-12-15-tonight.md` §三/§六（12-17 五档 + 23:25 三样核 + 时段表）
- `state/12-16-handoff.md`（12-16 队列 5 ready；12-17 备货 9 条）
- 核验时点状态：23:22:14 B3 `clips/` = t01、t02（t03 在渲，gpu.lock tela 23:15:59，tela_run 46099）；B3 无 final/qc；`content/output/20261217-longform-03/` MISSING；`content/queue/2026-12-17.json` MISSING。
