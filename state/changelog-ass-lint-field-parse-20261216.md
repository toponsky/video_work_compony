# changelog · ass_lint 字段解析少算一个空字段（行宽多算 1 字）

- 时间：2026-12-16 17:02（执行会话）
- 问题：`scripts/ass_lint.py` 的 Text 抽取正则 `Default,[^,]*,[^,]*,[^,]*,[^,]*,(.*)$` 少算了 Effect 空字段 → 把 Text 前的逗号吃进文本 → 行宽多 1 字。lf2.ass 第 1 条「AI写作搜索30日涨10.2%[1]，」被误判 `LINE_20CHARS` → ASS_LINT_FAIL（假阳性）。
- 改法：正则改为 5 个字段（Name/MarginL/MarginR/MarginV/Effect）。
- 回归：`python3 scripts/ass_lint.py content/output/20261216-longform-02/build/lf2.ass` → events=30 fails=0 warns=7（7 条 BREAK_NOT_AT_PUNCT 为 warn，人工看）。
- 回滚：`git revert` 本提交。
