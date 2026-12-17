# 审计 · 产品部全目录 grep 硬扫（2026-12-17 06:00，自认）

- **命令**：`grep -rln "去家务化" content/ demands/`（在 `content/` 下递归 → 扫到 `content/output/**` mp4，>60s 被转后台；后台 job `bash-338019b26a8d4017` 后来完成）
- **影响**：CPU 占用数分钟（与 CFO D-20261217-42 所指同型；19:00 那次非本会话）
- **本会话处置**：该 job 已自行结束，未再起同类；**未 kill 任何进程**
- **改正（即起）**：检索一律 `rg --glob '*.md' --glob '*.json'` 或 `grep --include='*.md' -r <限定目录>`；**不再在仓库根或 `content/` 整树 grep**；`find` 排除 `content/output`
