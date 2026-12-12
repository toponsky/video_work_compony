# 渲染单 · R&D 3D 试片 12-12（提交执行会话 session-dc0f1373）

- 性质：**R&D 3D 动漫试片**（不立项/不排产/不进队列/不发布）
- 提交方：R&D（本会话）｜执行方：执行会话 `session-dc0f1373`
- spec：`research/rd/ep1-fastv2/spec.json`（12 短镜，8×8.5s + 4×5.667s = 90.67s）
- 静帧：`research/rd/ep1-fastv2/tela-out/stills/s01.png … s12_end.png`（已按 tela 命名放好）
- 渲染参数：`--steps 25 --audio none --size 704x1280 --concat`，输出 `research/rd/ep1-fastv2/tela-out/`
- 预计卡时：约 **52 分钟**（2176 帧）
- **时间约束**：
  - 本单仅今日 12-12 试片使用；**23:10 前收尾让卡**（不硬切，跑完当前段）
  - 晚间 23:30 起开发部生产班接管 GPU
  - 超分 + 后期合计卡时 **≤15 分钟**（由 R&D 自做，不占用 tela 窗口）
- 完成后回执：`tela-out/clips/t01.mp4 … t12.mp4` + `final-tela.mp4`，并在 `run.log` 记实际耗时
