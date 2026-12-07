# 火山方舟 Doubao-Seedance-2.0 用法（已验证）

## 基本信息

| 项 | 值 |
|---|---|
| 接口 | `https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks` |
| 模型 | `doubao-seedance-2-0-260128` |
| 鉴权 | `Authorization: Bearer $ARK_API_KEY` |
| 时长上限 | **15 秒**（20/30 报 `InvalidParameter`） |
| 输出 | 720×1280（9:16）或按 ratio |
| 音频 | `generate_audio: true` 自带 |
| 参考 | 最多 10 图 + 5 视频 + 5 音频，需**公网 URL** |
| 价格 | **1 元/秒**（15 秒约 15 元；2026-12-02 账单实测 14.94 元） |
| 耗时 | 约 4 分钟/条 |

## 提交

```bash
curl -X POST .../tasks -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" -d '{
  "model":"doubao-seedance-2-0-260128",
  "content":[{"type":"text","text":"……分镜描述……"}],
  "generate_audio":true, "ratio":"9:16", "duration":15, "watermark":false
}'
```

返回 `{"id":"cgt-..."}`。

## 查询

```bash
curl .../tasks/<id> -H "Authorization: Bearer $KEY"
```

`status`: `running` → `succeeded`，成功后取 `content.video_url` 下载。

## 坑

| 现象 | 原因 | 解法 |
|---|---|---|
| `SetLimitExceeded` | 安心体验模式（50w 免费 token 用完） | 开通管理页 → 横幅开关关闭 |
| `InvalidEndpointOrModel.NotFound` | 模型未开通或名称写错 | 开通管理里开通该模型 |
| `InvalidParameter duration` | 超过 15 或非整数 | 用 4–15 |
| `InvalidAction.RunningTaskDeletion` | 任务运行中不能删 | 等它跑完 |

## 脚本

`scripts/volc_render.py --prompt-file p.txt --out x.mp4 --duration 15 --ratio 9:16`
