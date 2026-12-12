status: OPEN（MV 组 2026-12-11 23:38 · 母带重出单 · 引擎申请制）

# 引擎申请 · 《还没到站》母带重出（换 seed #1/3）

| 项 | 值 |
|---|---|
| 单号 | MV-SONG-RESEED-01 |
| 组 | MV 组（session-150766c7） |
| slug | `20261211-mv-daozhan` |
| 原因 | `qc-lyrics.json`：**pass_rate 0.65 < 0.70**（hook_sim 1.0 已过），按交接单 §1 换 seed 重出母带（≤3 次，不降闸） |
| 引擎 | `ComfyUI:ACE-Step`（占卡任务，只能由执行会话提交） |

## 参数（除 seed 外全部不动）

```
python3 scripts/make_bgm.py \
  --tags "urban folk, acoustic pop, reflective, restrained hope" \
  --seconds 90 --bpm 98 \
  --seed 20261212 \
  --lyrics "<content/2026-12-10/song-daozhan-v1.json 的 20 句，按顺序>" \
  --out content/output/20261211-mv-daozhan/song-reseed01.wav
```

- 歌词文件：`content/2026-12-10/song-daozhan-v1.json`（钩子「还没到站呢，先别急着下车啊」12 字）
- 旧母带保留：`song.wav` 不动；新文件另存 `song-reseed01.wav`
- 出完**不要**自动替换 `song.wav`：等我方跑完歌词闸、确认 pass_rate ≥0.70 后再替换

## 交付

- 产出：`content/output/20261211-mv-daozhan/song-reseed01.wav`
- 回报：时长 / 峰值 dB / 机时
- 时限：**00:20 前**出文件（09:00 前我要给结论）

## 备注

`pass_rate` 卡在 0.65 的 7 句集中在「路线图/拖着行李箱/便利店热饮/雨痕」这类长句，疑似演唱咬字偏糊；换 seed 后改善预期中等，若第 1 次仍 <0.70，按同参数换 seed 20261213 再出一版（#2/3）。
