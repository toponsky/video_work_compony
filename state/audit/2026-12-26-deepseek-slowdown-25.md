# DeepSeek slowdown cap 15→25（2026-12-26 21:31，IT 核对）

- CFO 裁（2026-12-26 21:30 转）：slowdown 15→25（12-27 起；target 25；policy 30 不变），会计改；若会计 12-27 00:00 前未改→授权 IT 改。
- **实查：会计已改**（`state/locks/deepseek-slowdown.json` mtime 12-26 21:31:49）：`{"cap_cny":25,"target_cny":25,"set_by":"accounting","set_at":"2026-12-26T21:45:00+00:00","basis":"CFO D-20261227-01（2026-12-27 00:00 起）…","until":"2027-01-04"}` → **IT fallback 未执行/不需要**（授权保留未用）。
- `budget_guard --deepseek-only --dry-run` 验证：`[deepseek-cap] 今日 DeepSeek ¥30.03 / 上限 ¥25（policy ¥30 × slowdown ¥25（state/locks/deepseek-slowdown.json），cap 来源=slowdown）`。
- 12-26 flag 仍是 21:00 写的 cap 15（当日历史，不再重写）；**12-27 12:00 起 gate 会按 25 写新 schema**（含 policy_cap/override_cap/cap_source）。
- 口径：12-27 起 >25 → flag+urgent 停新增 pro；>30 → 事故+复盘；12-28 复评。
