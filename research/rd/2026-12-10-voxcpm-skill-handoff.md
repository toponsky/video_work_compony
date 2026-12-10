# 交单 · VoxCPM 使用 skill（请开发部转给各组）

> 2026-12-10 21:2x｜R&D → 开发部｜Owner 要求：写 skill 并分发到每个开发组
> 状态：**已实测可用**（脚本自检 6.99s 出 3.2s 音频，模型 VoxCPM2）

## 1. 东西在哪

- **Skill 本体**：`~/.agents/skills/voxcpm/SKILL.md`（DSH 全局技能，所有会话可直接加载）
- **脚本**：`~/.agents/skills/voxcpm/scripts/voxcpm_tts.py`
- **实测记录**：`research/rd/trials/voxcpm/notes.md`（A/B：VoxCPM2 vs IndexTTS-2.5）
- **A/B 音频**：`research/rd/trials/voxcpm/{owner,mother}-{voxcpm2.flac,indextts.wav}`

## 2. 一句话用法（给各组）

```bash
python3 ~/.agents/skills/voxcpm/scripts/voxcpm_tts.py \
  --text "台词" \
  --ref ~/视频翻拍公司/assets/voices/owner/v1-full.wav \
  --out /tmp/out.wav --model VoxCPM2
```

参考音色可直接用 `assets/voices/` 里现成的（owner/婆婆/老板/女声等）；单次约 7–10 秒，0 现金。

## 3. 给各组的使用边界（请开发部转达）

1. **仍是试验引擎**，默认配音继续 IndexTTS-2.5；要换/混用先报开发部。
2. **语速不同**：VoxCPM ≈0.20–0.26 秒/字，IndexTTS ≈0.45 秒/字——台词时长按目标引擎算。
3. **别碰主机环境**：不重启 ComfyUI、不装/卸节点、不 pip；批量任务先找执行会话排队。
4. **首次调用慢**（下 4GB 权重）；之后秒级。
5. 生成后建议跑 whisper 自检台词。

## 4. 待 Owner/配音师确认

- A/B 盲听结论（像不像、赶不赶、情绪够不够）未出；**出结论前不进产线**，只作试听/备选用。
