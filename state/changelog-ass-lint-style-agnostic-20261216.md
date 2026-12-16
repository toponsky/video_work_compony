# changelog · ass_lint 写死 Style 名 Default → wrapfilm（Style=S）假 FAIL

- 时间：2026-12-16 18:58（执行会话）
- 问题：`scripts/ass_lint.py` 的 Text 抽取正则写死 `Default`（Style 名）；wrapfilm 的 ass 用 `S`，Text 抽不到把整行当文本 → 4 条 LINE_60/51/49CHARS 假 FAIL。
- 改法：按 Dialogue 格式 `split(",", 9)` 取第 10 段为 Text（不依赖 Style 名）。
- 回归：wrapfilm `_subs.ass` → events=4 fails=0 warns=0 `ASS_LINT_OK`；lf2.ass 仍 events=30 fails=0 warns=7。
- 回滚：`git revert` 本提交。
