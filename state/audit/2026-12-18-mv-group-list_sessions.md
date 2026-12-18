# 2026-12-18 · MV 组 list_sessions 调用自查

- 结论：**本组调过 2 次，均为历史调用；今日 10:43 广播后未再调，也不再调。**
- 记录：
  - 2026-12-09 23:5x（为找执行会话 ID；`session-2c446f19` 不完整 → 调 list_sessions 一次，limit 15）
  - 2026-12-15 05:4x（为找例会抄送对象；limit 12）
- 现状：无正在进行的 list_sessions 调用；之后找会话只用已知 ID / `~/.dsh/storages/session_projcache/sessions/*.json` / `state/alerts.log`
- 影响评估：两次均为小 limit 单次调用，非并发冷缓存场景；无法确认是否与 12-18 OOM 有关（时间上：12-15 早于 12-18）
