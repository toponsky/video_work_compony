# 试跑记录 · Kling 动作迁移（RunningHub `kling-v2.6-std/motion-control`）

> 日期：2026-12-09 20:20–20:38｜发起：R&D（session-ff065aa9）｜授权：CFO 预算 B（$1–2/天），Owner 已确认 key 有货
> 假设：把「真人舞蹈视频」的动作搬到 `assets/characters/dance-rabbit.png` 上，能否让跳舞线 motion≥4.0 不再靠 prompt 赌？

## 1. 输入与参数（三次提交，同一张角色图）

| # | 参考视频 | 时长 | 结果 |
|---|---|---|---|
| 1 | `projects/20261203-mv-animal-gate/clips/panda-dance.mp4`（熊猫跳舞） | 5.875s | **FAIL**：`[1525] Input video does not show a complete upper body`（非人动物视频被拒） |
| 2 | `research/rd/trials/artifacts/ref-dance-8s.mp4`（Mixkit 现代舞 39904，真人） | 8.0s | 成功：motion **2.2**（参考视频自身 2.6） |
| 3 | `research/rd/trials/artifacts/ref-dance-fast-8s.mp4`（Mixkit 嘻哈舞 51305，真人） | 8.0s | 成功：motion **5.3**（参考视频自身 5.1） |

固定参数：`--endpoint kling-v2.6-std/motion-control --param characterOrientation=image --param keepOriginalSound=no --image assets/characters/dance-rabbit.png`，账号 cn（企业级-共享，SHARED）。

## 2. 结果（实测数字）

| 项 | 值 | 对照（本线现有最好 v6b） |
|---|---|---|
| 输出分辨率 | 816×1120（跟随角色图比例 0.73，非 9:16） | 1080×1920 |
| 时长 | 7.73s（输入 8s） | 14.38s |
| 帧率 | 30fps | 30fps |
| motion（`scripts/motion_check.py`） | **5.3**（试跑 3）／2.2（试跑 2） | **5.5** |
| 角色一致性 | 同一只白兔（毛质、粉耳、腮红、黑豆眼都保住），脸没有漂 | — |
| 构图 | 全身入镜，耳朵没被画面裁（v6b 的耳被裁问题没有出现） | v6b 耳顶被上沿切断 |
| 音轨 | 无（`keepOriginalSound=no`；这条线本来就另配 DJ 曲） | 有 BGM |

产物：`research/rd/trials/artifacts/kling-mc-rabbit-human8s-2023.mp4`（试跑 2）、`kling-mc-rabbit-fast8s-2032.mp4`（试跑 3）。

## 3. 成本（对账到余额，不是报价）

- CN 账号余额：`13.0326` → `7.4326` CNY，**实扣 ¥5.60**（2 条成功 × ¥2.80）；失败的熊猫那条**没扣钱**。
- 计价：¥0.35/秒（v2.6-std）。一条 15s ≈ **¥5.25**；14s ≈ ¥4.9。pro 档（v3.0-pro）¥1.08/秒，14s ≈ ¥15.1，超当日预算，这次没试。
- 今日研究花费：**¥5.60 ≈ $0.78 / 上限 $2**。

## 4. 结论（能不能上产线）

**技术上可行，但要开发部/ Owner 拍板，因为它撞了一条现成裁定。**

- 动作迁移能把 motion 变成「给定值」：换一条快舞参考，输出 motion 从 2.2 升到 5.3，和本线最好成绩持平；角色一致性与构图反而比 v6b 更稳。
- 限制：① 参考视频必须是**真人、上半身完整可见**（我们现有的动物参考直接 1525 拒）；② 输出比例跟角色图（需先做 9:16 角色图或后期裁切/超分）；③ 单条 15s 要拍 2–3 段再拼。
- **制度冲突**：`company/24-dance-animal.md` 记录 Owner 2026-12-08 裁定「SCAIL 动作迁移不做，以 H3 单镜 + 运镜为准」。这次不是 SCAIL，是 Kling 云端新工具，但属于同一类「动作迁移」路线 → **R&D 只出证据，不自行推进**；要不要重开由开发部报 Owner。

## 5. 下一步

1. 交开发部（session-9bed8730）judge：值不值得为跳舞线重开动作迁移，若值得，由它写进生产 spec 草案（R&D 不出生产改成）。
2. 若批：R&D 再补 2 条对照（v3.0-pro 同参考；9:16 角色图版本），预算 ¥10.4，需 CFO 批当日上限。
3. 产品侧风险：Kling 是云端服务，角色图与参考视频会上传第三方——`assets/characters/` 是我们自产资产，无真人肖像，风险低但要记一笔。
