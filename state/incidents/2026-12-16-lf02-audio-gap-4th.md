# 事故 · lf02 16:52 重烧把音频截成 100.52s（第 4 次 AAC 同族）

**事实**（2026-12-16 18:21 复核）
- `content/output/20261216-longform-02/final.mp4`（16:52 重烧，sha 19262ca7，容器 185.09s）
  → `audio_gap_check` **FAIL container 185.09 / decoded 100.52 / gap 84.58s**
- 见 `build/assemble.log`：`Number of scalefactor bands in group (51) exceeds limit (49)` + `Error submitting packet to decoder: Invalid data found`
- **好版 b894fdbc 被我 16:52 重烧覆盖且未留档**（只有 final-v1-lufs1699 / final-v2-badaudio 等旧版留着）

## 根因（两层，两层都在 assemble.sh）
1. **`concat -c copy` 直通 clip 的 AAC** → 某段 AAC 解码报错（scalefactor bands）→ 音频只解出 **100.5s**
   → 复测：`-c:v copy -c:a aac` 重编也救不回（源 AAC 已坏）→ **必须从 WAV 源重混**
2. **`loudnorm` 单跑（单遍）把音频截短 ~3s**（实测 185.0 → 182.06）→ 即使源好，gap 也 2.98s
   → 改用 `alimiter=limit=0.79:level=false` 控峰（实测 −16.4 LUFS / TP −2.0 / gap 0.01 → PASS）

## 修（已落 `build/assemble.sh`）
```
音频 = build/audio_mix2.m4a（WAV 源混出的 185.0s 完整混音）→ 不走 raw 的 AAC
滤镜 = [1:a]alimiter=limit=0.79:level=false     （不用 loudnorm）
留档 = 重出前 cp final.mp4 final-<sha12>.mp4
收尾 = 重出后必跑 audio_gap_check + vo_qc（已写进脚本）
```
**实测（18:30–18:38）**：`/tmp/lf02_fix6.mp4` → **AUDIO_GAP OK（185.0/184.99/gap 0.01）｜VO_QC PASS（−16.4 / TP −2.0）**；
候选存 `content/output/20261216-longform-02/final-v4-audfix-19262ca7.mp4`；坏版改名 `final-v3-audiogap.mp4`（留证）。
**口播 52/100+ 未改 → lf02 仍按 D-20261217-03 延期**（12-17 白天改 dh03/dh15 再重渲 → 12-18）。

## 教训（入 SOP）
- **第 4 次同族**（ep1/lf03/lf02 v2/lf02 16:52）：**AAC 重封/拼接 = 音频静默截断**；一律 **WAV 源重混**，禁 AAC 直通
- **loudnorm 单遍会截时长**（不只是音量）→ 用 alimiter；重出必跑 audio_gap
- **重出前先留档 final-<sha12>**（好版被覆盖 = 判读和复签都失去基准）
- **重烧只改字幕 ≠ 只改字幕**：混流/重封装会继发音频问题（这次就是）
