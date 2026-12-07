# 外部参考与采纳记录

> 记录「看过的外部方法」和「到底用了没用」，避免以后重复评估。

| 来源 | 是什么 | 采纳 | 不采纳 |
|---|---|---|---|
| [opc-agent-team](https://github.com/fandral2008/opc-agent-team) | 33 个一人公司岗位角色卡（SaaS/小程序方向） | ① 角色卡「八节」结构：使命/什么时候派/开工先读/步骤/必查清单/不做/交付/交接 ② `roles/_shared.md` 共用边界 ③ 报告 P0–P3 分级 ④ 共用边界优先于角色卡 | 33 个岗位本身（与视频业务不匹配）；只读默认（我们是生产型，需要写入） |
| [one-person-ai-company-guides](https://github.com/psorii/one-person-ai-company-guides) | 20 篇一人公司 AI 运营指南（含中文） | ① 完成 = 文件 + 检查 + 下一步 ② `done/open/next` 三行状态 ③ 7 个审批节点 ④ 每周三数字（交付/重工率/每任务 token） ⑤ 请示格式 APPROVAL NEEDED | 模板包付费内容；EU 电商/Shopify 类（与本业务无关） |

## 落到了哪里

| 采纳项 | 落地文件 |
|---|---|
| 共用边界、完成定义、状态格式、请示格式 | `roles/_shared.md` |
| P0–P3 报告结构 | `templates/report.md` |
| 完成定义与三行状态 | `AGENTS.md` §5.1 |
| 每周三数字 | `company/02-kpi.md` §5 |
| 采纳决定 | `state/decisions.md` D-20261123-05 |

## 一个关键分歧

opc-agent-team 默认「只读、不发布、人点发布」。我们的 IT 部在**周计划已批准**的前提下可以按排期发布，否则一人公司跑不动。
边界是：**计划内发布 = 已授权；计划外/新账号/新平台 = 必须 Owner 批**。这条写进了 `roles/_shared.md` §2。
