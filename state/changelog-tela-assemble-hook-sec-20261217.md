# changelog · tela_assemble 支持 spec.hook_sec（前 3 秒标题字，D-20261217-31）

- 时间：2026-12-17 15:44（执行会话）
- 问题：`tela_assemble.py` 顶部标题字时长硬编码 `enable='lt(t,1.6)'`；新规 D-20261217-31「前 3 秒上屏标题字 ≤8 字」要求按 spec `hook_sec`（电热毯 = 3.0）。
- 改法：`enable='lt(t,{spec.get("hook_sec") or 1.6})'`（缺省 1.6 不变）。
- 回归：`python3 -c "import ast; ast.parse(...)"` 通过；下次电热毯装配时看 0–3.0s 标题字在（抽帧核）。
- 回滚：`git revert` 本提交。
