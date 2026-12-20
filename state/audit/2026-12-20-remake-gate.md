# check_spec remake 分支（CFO/审查部 2026-12-20 裁，IT，03:10 落）

## 改动（scripts/check_spec.py）
1. **碎片镜闸**：`type in ("news","remake")` **或带 `remake` 块** → 不套碎片镜闸（news 保持原样）。
2. **不套 comedy hook**：`_ask_genre` 加 remake；`reveal_line/end_hook/last_shot_type` 的 news 例外同样加 remake（首镜 hook/反转三件套不套翻拍线）。
3. **不认 type=news 绕过**：`type=news` 且带 `remake` 块 → 阻塞「翻拍内容不得用 type=news 绕过：必须 type=remake」。
4. **remake 块必填**：`source_id/source`、`source_url`、`source_reversal`、`our_reversal`、`rewritten_lines`、`fictional_note/fictional`、`bgm/music`、`our_shots`、`our_duration_s`；`hook_sec` 0–3.0s。
5. **remake 通用校**：our_shots==实际镜数、our_duration_s≈Σdur（±0.5）、our_mean_shot_s≈均值（±0.05）、切点密度 ≥原×0.7、cut_map_note/对位表；**start/end 连续无重叠 0→总长**（±0.03/0.3）、end-start=dur（±0.05）、首镜 start=0。
6. **h3_prompt 按镜长分档**（审查部 02:58）：**1–2s ≥300（<300 只 warn，不 FAIL；≥300 不 warn）/ 2–4s ≥450（<450 硬 FAIL，<675 warn）/ ≥4s ≥600（<600 硬 FAIL，<950 warn）**；`<d>` 锚规则不变。
7. 其它全部通用校不动。

## 自测（scripts/tests/test_check_spec_remake.py，10/10）
- A 翻拍条1 `content/2026-12-22/20261222-0122-remake-01.json` → **PASS**（30 镜，83 条警告，无阻塞；原为 1 项阻塞=碎片镜）
- B type=remake 无 remake 块 → FAIL（remake 块缺失）
- C news 旧 spec（20261211-news-naturalisation）→ 仍 PASS
- D comedy 30×1.42（无 remake）→ 仍被碎片镜拦
- E 边界 25s/8s：25s 均 8.33 不拦；25s 均 6.25 拦
- F 短镜 300 字不 FAIL/不 warn；<300 只 warn
- G 2–4s <450 硬 FAIL
- H news+remake → FAIL（不认 news 绕过）
- 全量回归：276 个 content spec → **仅 remake 1 个 1→0**，其余 0 变化（news/comedy 等未破）。

## 备注
- 翻拍条1 spec 于 02:02 由产品部改写（remake 块补 source_reversal/our_reversal/bgm/rewritten_lines 等 + h3_prompt 376–475 字）；新分档下 1.42s 镜 ≥300 → 不 FAIL；83 条警告仍含 `<d> 锚 1 条 < 句数一半`、字速 1.4 字/s 等（不阻塞，供产品/审查参考）。
