# 会话分工（2026-12-07 10:45 Owner 定）

**Owner 原话：「这个对话是公司层面的对话啊。生产不应该放在这里。」**

## 本会话（lead / CFO）= 公司层面

只做这五件事：

| 做 | 具体 |
|---|---|
| **公司级决策** | 改 `state/policy.yaml`、跑 `policy_apply`、广播 |
| **数据复盘** | 播放/完播/关注/粉丝趋势，日报、周报 |
| **预算** | 记账、报警、月度结算 |
| **机制与技能** | company-policy / video-project / 闸门审计 / 生产级口径 |
| **监控** | 发布是否成功、登录是否有效、队列是否断档 |

**不做**：渲染、拼接、出片、改队列、写 spec。

## 生产会话 = 出片

- 23:30 生产任务（独立会话）
- tela / ComfyUI 调度、MV 制作、搞笑/生活真相出片
- 各自按 `state/policy.yaml` + `state/production.yaml` 执行

## 交接方式

- 我做决定 → `state/inbox/开发部.md` 广播
- 生产报结果 → `content/queue/*.json`、`projects/*/qc-log.md`
- 我看结果 → 复盘时读这些文件

**互不越界。**
