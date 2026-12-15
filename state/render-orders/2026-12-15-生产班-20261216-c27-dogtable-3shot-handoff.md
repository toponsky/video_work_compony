# 交接单 · B3 `20261216-c27-dogtable-3shot`（生产班 23:30 交夜班/早班）

> 状态：**clips 齐（23:22:53）；装配/超分未完成（23:28:00 让卡停）；无 final/qc**。
> 原因：装配 3 镜超分实需 5–6.5min（B2 实测 21:44:03–21:50:32），23:23:14 起 → 23:28 只到 t01 超分中；按「23:28 未释卡不得抢 23:30 夜班新闻卡」让卡。

## 1. 已就绪（实核）
| 项 | 值 |
|---|---|
| spec | `content/2026-12-16/20261216-c27-dogtable-3shot.json`（22:58；3×9.5s=28.5s；seeds **88300051/51/52** = c27 2 镜 → 严格单变量；台词 3/2/3=41/33/35 字；锚 3/2/3；punchline_at **25.4 估** / freeze_start **28.04** / laugh.at **28.09**；punchline_text「她说你后吃，它年纪比你大」；`check_spec` PASS 3 预期 warn：s3 字速 3.9、freeze 28.04<28.50） |
| G0 / stills | 搞笑组 22:58:46；stills 7 张（复用 c27 静帧，0 新图） |
| clips（raw 704×1280） | `clips/t01.mp4` 23:08:43（412s / 6,408,758B / 221f / 9.417s）；`t02.mp4` 23:15:47（424s / 5,346,435B）；`t03.mp4` 23:22:53（430s / 5,434,066B）；渲染 23:02:03–23:22:53（20.8min） |
| bgm | `content/output/20261216-c27-dogtable-3shot/bgm-loop.wav`（已从 c27 2 镜拷入，2,685,095B） |
| 残件 | `clips/t01-hd_p0.mp4`（7,145,610B，超分残片，**不要用**）；t01–t03 无 -hd |
| 起渲 | 非生产班（tela_shot 43265 / tela_run 43274→44938；23:02:03 起） |

## 2. 待做（夜班 00:20 档 或 news 后；GPU 与新闻错开）
1. **超分 3 镜**：`tela_assemble.py` 会自动 upscale（`--no-upscale` 不可用，因无 -hd）。**注意：现 `clips/t01.mp4` 仍是 raw（未被覆盖）；直接 `tela_assemble` 会正常超分 t01–t03。** 若想先手动超分：`python3 scripts/upscale_video.py --in clips/t0N.mp4 --out clips/t0N-hd.mp4 --w 1080 --h 1920`（3 镜 ~5–6min）；之后可把 hd 覆盖 t0N 再 `--no-upscale` 重装（punch 校后二次重装只 CPU ~1.5min）。
2. **装配**：
   `python3 scripts/tela_assemble.py --spec content/2026-12-16/20261216-c27-dogtable-3shot.json --clips content/output/20261216-c27-dogtable-3shot/clips --bgm content/output/20261216-c27-dogtable-3shot/bgm-loop.wav --bgm-gain=-3dB --no-subs --no-hook --out content/output/20261216-c27-dogtable-3shot/final.mp4`
   （注意：先删/移走 `clips/t01-hd_p0.mp4` 残件避免干扰；B2/B1 同款。）
3. **成片 punch 实测校（必做；§十）**：`strict_qc` 同款 `whisper_words(final)` + `_find_phrase`（或 ctranslate2 快校：`~/.local/bin/whisper-ctranslate2 final.wav --model small --language zh --initial_prompt "以下是普通话的句子，请用简体中文输出。" --word_timestamps True --output_format json`）→ 得 phrase=[开口, 结束]。
   - **25.4 是估值**（c24 3shot 实差 0.2s；c26 3shot 24.4→25.44）：若 |punchline_at − phrase[0]| > 0.15 → **punchline_at = phrase[0]（±0.02）**，`--no-upscale` 重装 1 次。
   - **末句压定格风险（c26 3shot 教训）**：`eff_freeze = dur − round(freeze_sec*24)/24`；若 `phrase[1] > eff_freeze + 0.10` → **同步把 freeze_start 调到 phrase[1]+0.05~0.10、laugh.at 调到 freeze_start+0.05**（c26 实测：28.04→28.20 + laugh 28.09→28.25 → 余 0.147）→ 重装 1 次。
   - c27 2 镜：末句 ~25.8?（punch 25.8 / freeze 28.04 / laugh 28.09）——B3 末句可能 ~27.9–28.2，**务必实测**。
4. **strict_qc（单实例；别与新闻/其他 QC 并发 whisper）**：
   `rm -rf /tmp/_qc_asr; nohup python3 scripts/strict_qc.py --spec content/2026-12-16/20261216-c27-dogtable-3shot.json --video content/output/20261216-c27-dogtable-3shot/final.mp4 --out content/output/20261216-c27-dogtable-3shot/qc.json > /tmp/c27_3shot_qc.log 2>&1 &`
   → 核 fails=[] / punch_check（punch 差 ≤0.15；末句 ≤ eff+0.10；laugh ≥ 末句−0.15 且尾余 ≥0.60；phrase 覆盖）/ ASR 3 镜 / motion ≥1.0 / −20 ≤ LUFS / peak ≤ −1.0 / E4。
5. **补 `qc_assembly`（final sha/29.0s/size/mtime）+ `punch_measured`（BGM at / 末句 / freeze start→eff / laugh / E4 0）+ note**（strict_qc 会保留旧非机检字段，但**必须重写**防 STALE；参 c23/c24/c25/c26 3shot 口径）。
6. **E4 自测**：`ffmpeg -i final.mp4 -vf "select=gt(scene,0.20),metadata=print:file=-" -an -f null -` → 0 命中（同客厅三镜）。
7. **G4 → 报值班/搞笑组 → 搞笑组 G5（六项 + gate_align 行；subs=无字幕；签核时点 > qc）→ `gate_align --slug 20261216-c27-dogtable-3shot`（应 1 OK）→ `buffer_scan` → 12-17 备货 10 条**。
8. 留档：`final-v1-punch254.mp4`（25.4 版）、`clips/_raw/`、spec 备份。

## 3. 参考锚点
- **B1 c25-3shot**：final 8a635a28 / 29.0s；qc 20:08:38 fails=[]；G5 20:13:07；punch 26.2→26.55（phrase 26.56–27.92）→ 余 0.18。
- **B2 c26-3shot**：final 67ddbdf0 / 29.167s；qc 22:58:32 fails=[]；G5 22:59:44；punch 24.4→25.45 / freeze 28.04→28.20 / laugh 28.09→28.25（phrase 25.44–28.12）→ 余 0.147。
- **B3 渲染已达标**（20.8min）；**唯一教训：装配时长按 5–6.5min 排（3 镜超分），别按 3min 估**。

## 4. 时间/窗口
- B3 渲染 23:02:03–23:22:53（卡在用）；装配 23:23:14–23:28:00（与新闻 23:23:26 起并发 4.5min → 让卡）；之后卡=夜班新闻。
- 若 00:20 档接：超分+装 ~8min → 00:28 final；punch 校 ~2–4min → 00:32（如需重装 +2min）；strict_qc ~10–15min → **00:45–50 qc**；G4 → **搞笑组 G5 早班**（搞笑组 23:30 后可能离线）。
- **12-17 备货 8 条 + B2 = 9 条**；B3 成 → **10 条**。

*生产班 80e3cbce · 2026-12-15 23:30*
