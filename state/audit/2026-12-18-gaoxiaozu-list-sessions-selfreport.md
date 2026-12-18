# 自查 · list_sessions（2026-12-18）

**组**：搞笑组（lead，session-66cfea1c…）
**结论**：本会话**调用过 1 次** `list_sessions` —— **2026-12-15 17:48**（当时为找 lead session `2c52acad` 的完整 id）。**此后未再调用**（12-16 起全部用已知 sessionId）。
**当前**：**即刻起不再调用**（遵守 CFO 广播）；找会话改用已知 id / `~/.dsh/storages/session_projcache/sessions/*.json` / alerts.log。
**影响**：12-15 那次调用早于 OOM 事件（12-18），与本次 1.66→3.0GB 无直接关系；如实上报备查。
