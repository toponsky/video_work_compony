# 事故：签后 qc 被 cp 覆盖（2026-12-22 17:07）

- 17:02:59 审查部签 12-23 首期（sha 73bae4cecb96；qc_sha12 a52aa476211b）→ 写根 `content/output/20261223-news-inbound-tourism/qc.json`
- 17:07 执行把 `v1/qc.json`（16:52，human=None）cp → 根 qc（**签后写 qc**，违「签后禁写 qc」）→ human_checked 丢失，gate 变 QC_UNSIGNED
- 17:12:59 审查部对当前根 qc **重签**（human_checked by=审查部；qc_sha12 `923a02d97d22`；sha256_12 73bae4cecb96）→ gate 4 OK / precheck OK
- 处置：① 执行/值班/组：**签后禁 cp、禁写 qc**；只读/`cat`/hash 对比；同步只读 ② 队列 s1 已回填（`3e87b03`，note 已更新重签信息）③ 06-qc 有（17:03:50）
- 教训：「补字段/同步 qc」必须在签前；签后任何 cp 覆盖 = 丢签，需重签
