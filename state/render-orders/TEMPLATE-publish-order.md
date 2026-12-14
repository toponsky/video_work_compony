# 补发单模板 · TEMPLATE-publish-order

> 依据：`D-20261214-11`（值班经理 2026-12-14 08:57 令，12-14 slot1 视频号双发事故后立）。
> 用途：**任何补发令**（08:30 批漏发、单平台失败重发、撤片重发）照本模板下令，避免"只说动作、没定 owner/前置检查"再次撞车。
> 使用方式：复制本文件 → `state/render-orders/<YYYY-MM-DD>-publish-order-<slug>-<平台>.md` → 填全 7 项 → 发令。

---

## 0. 头部（必填）

| 项 | 值 |
|---|---|
| 单号 | `<YYYY-MM-DD>-publish-order-<slug>-<平台>` |
| 下令时间 | `<YYYY-MM-DDTHH:MM:SS>` |
| 下令人 | `<值班经理 / CFO / 主管>` |
| **唯一 owner** | `<会话名 + session id>` —— **一次补发只有一个执行者** |
| 其它会话处置 | 收到同一补发令的其它会话**必须回「我不执行，由 X 执行」**并停手（不得"顺手也发一下"） |
| 依据 | `<事故记录 / 队列 note / 发布闸报错>` |
| 死线 | `<YYYY-MM-DDTHH:MM>`（超时未完成 → 回报 + 升值班） |

## 1. 目标（必填）

| 项 | 值 |
|---|---|
| day | `<YYYY-MM-DD>` |
| slot | `<N>` |
| slug | `<slug>` |
| **平台** | `<sph / douyin / xhs / 多平台>`（写明"只发 X，不要碰 Y"） |
| 文件 | `content/output/<slug>/final.mp4`（或实际路径） |
| 标题 | `<发布用 title>` |
| 描述 | `<发布用 desc>` |
| 短标题（仅 sph） | `<≤16 字、无「、」等表单不支持字符；不填则自动取前 16 字，风险自负>` |

## 2. 发前 ledger 检查（必填，写结果不写"已查"）

```bash
python3 - <<'EOF'
import json
d=json.load(open('state/publish-ledger.json')).get('items',{})
for p in ['channels','douyin','xhs']:
    k=f"{SLUG}|{DAY}|{p}"
    print(k, '=>', d.get(k,{}).get('status','<无记录>'))
EOF
```

- 结果：`<sph=无记录 / douyin=success 08:47:49 / xhs=success 08:48:13>`
- 判定：`同平台已 success → 拒发（D-20261214-11 ②）；确需重发必须 --force + 写理由`
- 中台当前 platforms：`<['sph','douyin','xhs'] 或 [...]>`
- 唯一性锁：`state/locks/publish-<slug>-<plat>.lock` —— **发前写、发后删**；锁存在 → 停手报 owner

## 3. 预期回填位置（必填）

| 位置 | 内容 |
|---|---|
| `state/publish-ledger.json` | `<slug>|<day>|<platform>` = success + 时间戳 |
| `state/publish-channels.log` | `<slug> <platform> success` + api/ui 标记 |
| 中台 `/api/publish` + 条目 `platforms` | 平台列 +1、`verify_platforms` 该 day ALL_OK |
| 队列 `content/queue/<day>.json` | slot `status=published` + `note` 补发时间戳 |
| **预期 clipKey / object_id 回填位置** | `<回报消息 + 队列 note + state/audit/<day>-<平台>-<slug>.md>` |

## 4. 完成回报格式（必填，缺项不退）

```
平台：sph｜时间戳：HH:MM:SS｜clipKey/object_id：<...>
中台 platforms：<[...]>｜verify_platforms：ALL_OK / 缺失项
视频号后台条数：本片 <N> 条（重复条？无/有→object_id）
其它平台未被触碰：是/否（否 → 说明）
执行者：<会话名>｜完成时间：<...>
```

## 5. 禁止（红线）

1. 同片重复发（D-20261214-11 ②③）；多会话并发补发（本模板 §0）
2. 未查 ledger 直接发；`--force` 不写理由
3. 替其它会话发/接力发（GIVE_UP 后由 owner 统一重试）
4. 发完不在队列 note / 审计文件留痕
5. 碰不该碰的平台（单平台补发时）

## 6. 失败处置

- 单平台 3 次失败 → **owner 统一回执 + 升级值班经理**，不得换人接力重试
- 视频号 UI 路径失败（`NOT_SUBMITTED`/`EXCEPTION`）→ 先查短标题非法字符 / 视频 >20MB 单分片问题，再决定走 API 分片
- 任何"后台条数 ≠ 中台条数" → 停发 + 报值班 + 写 `state/audit/`

```
done: 本模板（D-20261214-11 §⑥）
open: 下一次补发令按本模板签发
next: 下令人复制本文件 → state/render-orders/<日期>-publish-order-<slug>-<平台>.md → 填全 7 项
```
