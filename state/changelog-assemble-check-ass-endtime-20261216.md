# changelog · assemble_check.py ASS_OFFSET 取 end 而不是 start

- 时间：2026-12-16 02:19（执行会话）
- 问题：`assemble_check.py --ass` 用「Dialogue 第一条时间戳（=start）」与「最后有台词镜的 end」比 → 只要最后一句时长 >1.5s 就必报 `ASS_OFFSET` 假阳性。今晚 lf03 最后一句 ch10 8.96s → 误报 FAIL（ass 实际对齐 180.56 = spec 180.555，差 0.005s）。
- 改法：`scripts/assemble_check.py` 用 `re.findall` 取一行内两个时间戳，取第二个（end）参与比较；单时间戳时退回第一个。
- 回归：`assemble_check --video content/output/20261217-longform-03/final.mp4 --spec content/2026-12-17/20261217-longform-03.json --ass content/output/20261217-longform-03/build/lf3.ass` → `ASSEMBLE_CHECK OK`（NOTE ass last dialogue end=180.56 vs expect 180.56）；news（4dcedb8b）复跑仍 OK。
- 回滚：`git revert` 本提交即可（纯解析修复，无状态/无产物改动）。
