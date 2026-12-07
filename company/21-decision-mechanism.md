# 21 · 公司级决策机制（2026-12-06 定）

> 事故背景：Owner 两次说「MV 改成每天一条」，决策写进 `decisions.md`，
> 但 `state/mv-stop.flag` 还立着，发布脚本照样拒发。**说了三遍才生效。**

## 一、问题的本质

**决策写在文档里，执行藏在代码里，两边没有联动。**

## 二、机制：一个状态文件 + 一个生成器 + 一个审计

```
state/policy.yaml     ← 唯一真相：现在是什么（只写"当前状态"，不写历史）
        │
        ▼  python3 scripts/policy_apply.py
state/*.flag + state/gates.json   ← 硬闸，自动生成，不许手改
        │
        ▼  python3 scripts/gate_audit.py
冲突检查：policy ↔ 实际闸 ↔ 最近决策
```

| 文件 | 角色 | 谁写 |
|---|---|---|
| `state/policy.yaml` | **当前口径**（产线/MV频率/预算/禁用词/provider） | **只有 CFO** |
| `state/decisions.md` | 历史流水（谁在什么时候决定了什么） | 可追加 |
| `state/*.flag` | 硬闸，**由 policy 生成**，不许手写 | `policy_apply.py` |
| `state/gates.json` | 给脚本读的结构化闸门 | `policy_apply.py` |

## 三、一次决策的标准流程（5 步）

1. **Owner 说一句**（比如「MV 每天一条」）
2. **CFO 改 `state/policy.yaml`**（改一行，version 加时间戳）
3. **跑 `policy_apply.py`** → 硬闸自动增删
4. **跑 `gate_audit.py`** → 确认没有残留冲突
5. **回报三行**：改了什么口径 / 增删了哪些闸 / 生效时间

**任何一步没做，决策等于没做。**

## 四、为什么这样能防住重复交代

- 决策不再散落在 `decisions.md` 的文字里，**而是落在可执行的文件里**
- 闸**不是手写的**，是 policy 生成的——**改口径必然改闸**
- 每天 09:05 自动审计一次，冲突会被报出来

## 五、边界

| 谁 | 能做什么 |
|---|---|
| Owner | 定方向、改目标、放行/禁止产线 |
| CFO | 写 policy.yaml、跑 apply、审计、汇报 |
| 其他会话 | **只读** `state/gates.json` 和 `policy.yaml`，不许改 |

## 六、当前口径（policy.yaml 摘要）

- 启用：**搞笑（主）/ MV（每天 1 条）/ 生活真相（辅助）**
- 删除：60 秒连载 / 婆媳
- 停用：火山（1 元/秒）
- MiniMax：仅周二/周五
- 预算：**1000 元/月**（不含电费网费；以 `state/policy.yaml` 的 `budget.monthly_cap_cny` 为准，D-20261207-13）
