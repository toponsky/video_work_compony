# 交班 · 2026-12-13 白班 → 夜班 23:30

## 1. 今日交付（12-13 五档）
| 档 | slug | 结果 |
|---|---|---|
| 08:30 | kettle | 三平台已发（视频号 08:33 / 抖音 08:35 / 小红书 08:35） |
| 12:30 | c16-REDO | 三平台已发（12:31:04/40/59，REDO 版） |
| 18:00 | c17-proof + v10 | **抖音/小红书已发（18:01–18:03）；视频号缺（300342 登录失效，未补发）** → 队列 `published_partial`，明早 07:00 复检补发（GET-merge platforms） |
- 12-13 队列 slot1 空（新闻空档 D-10）。

## 2. 池（20:16 时点）：**11 正选 + 1 备**
`b3 / v6b / ricepot / egg / v11 / toothpaste / washveg / v12 / c18-rain(D5) / c19-deposit(D6) / wrapfilm(N1)` + backup `fridge`。
- 今日新入池：washveg 09:38 / v12 10:39 / c18-rain 10:41 / c19-deposit 19:51 / wrapfilm 19:58（P3 toothpaste 08:00 复判入池）。
- 12-13 队列片（c16-REDO / c17-proof / v10）与池无关。

## 3. 今日加产 + backlog（零新增图、未签核、不进队列）
- 加产 3：washveg / c18-rain(D5) / v12 → 池。
- backlog：DONE 4（c18-rain-ab / dance-v12b / dance-v10b / dance-v11b）+ DONE 3（c17-punch-ab / c16-punch-ab / c19-punch-ab，均 CPU 装配）+ 超分 DONE 6（b3 / v6b / v10 / v11 / v12 / v12b，1440×2560）；FAIL 1（washveg-s2 换 seed 两次无台词）；B11（kettle s2 换 seed）判否（用途不成立）。
- 索引：`state/backlog/README-20261213.md`；`_inbox` BACKLOG-DONE/FAIL 齐。

## 4. 卡
- 09:00 前 R&D 宅斗 ep1 后期；09:01 生产接管 → 加产/backlog；17:11 `dev_release`（四项实测，含 15:04 B1 死 run 31.2GB → taskkill 4228/6172 清理）；之后 R&D 书面让卡 17:15–23:10，生产续喂 backlog；**20:30 起 R&D 宅斗 ep2 试片占卡（RENDER-ORDER 20:30–23:25，12 镜，未获批续排、不进队列/池/发布）** → 生产 23:30 前不再喂。
- 远端踩坑 2 次：15:04 / 16:58 tela.exe 异常退出不退、VRAM 不还 → 需 SSH taskkill；**远端进程回收机制待开发部查**（已进例会）。

## 5. 明日（12-14）待办
- **12-14 队列 22:30 建**（`schedule={08:30:[1,2],12:30:[3],18:00:[4,5]}`；slot1 空 note 指向 `state/empty-slots/`）；12-14 需求：`demands/2026-12-14-insight-spec.md`《油烟机油网，别等到滴油再洗》。
- 12-15 需求：`demands/2026-12-15-insight-spec.md`《白鞋洗完别暴晒》（证据 0s 上屏、240px、官方 subject_ratio ≥10%、台词占比告警清零）。
- **视频号 07:00 复检**：恢复即补 12-13 18:00 批 sph；08:30 前未恢复 → 降级发 dy/xhs 并标 `published_partial`（不许静默）。
- 图片额度：假期 LinSeek $68 ≈ 3/天（12-14 起）；**白天 GPU 目标已由 80% 下调为 ≥40%、全天 ≥30%**（20:xx 值班经理修正）；空卡优先 R&D 3D 漫剧，备用镜/超分 ≤2 条/天。

## 6. 今日新规矩/教训（07:45 例会）
D-20261213-16 指令覆盖规则（[覆盖 原令时间] 前缀）/ D-20261213-17 heartbeat 误报治理 + 死 run 判定规程（≥20 分钟 + 先看远端 out + scp 回收）/ subject_ratio 唯一口径（官方脚本判 8%·新单 12-15 要求 ≥10%）/ check_spec 台词占比告警 / KEEP_SIGNATURE 重跑不抹签核 / dance 线 tela_assemble 固定静音（补参考音兜底、根因待查）/ 换 seed 重渲不保证语音生成（必 ASR 验）/ 决策 ID 重号已由主管修（D-16/D-17）/ 我两次笔误 punch 值（c16 13.5、c19 13.5 实为 11.5/12.0）被执行会话按语义纠正。

## 7. 12-14 队列（22:30 建队班已建，22:34 落盘）
- `schedule={08:30:[1,2], 12:30:[3], 18:00:[4,5]}`、empty_slots [1]（新闻空档，note 指向 `state/empty-slots/`）。
- **slot2 `20261214-insight-grease`（油网）**：spec PASS / G0 20:07:54 / SUBMITTED 20:08 → **今晚渲 3 镜**（证据镜 subject_ratio 官方 16.24%）。
- **slot3 `20261213-c20-quitsmoke`（搞笑 D7?）**：spec PASS / G0 20:11:01 / SUBMITTED → **今晚渲 2 镜**。
- **slot4 `20261213-c18-rain`（D5）**：**已 ready**（fails=[] / G5 10:41:24 / qc_assembly 齐）→ 22:37 我回填。
- **slot5 `20261214-dance-rabbit-mei-v13`**：spec PASS / G0 20:06:23 / SUBMITTED → **今晚渲 1 镜（`--frames 340`）**。
- 22:37 precheck：**1 可发（slot4）/ 3 坏（slot2/3/5 待渲）**——夜班渲完 G4/G5 后回填 ready。

## 8. 长口播（trial）——成本口径修正（执行会话 22:35 实测）
- tela 原生口播 ≈ **1.65s/帧**（不是我 §5 的 3.79，那是 ComfyUI VRGDG 音频驱动价）：60s≈25min / 3min≈69min / 5min≈114min。
- `content/2026-12-14/trial-talkhead-60s.json` spec PASS（5 镜 6 警告）/ G0 已签 / 2 张图表卡（matplotlib）/ 首帧 `host-a.png`（白名单内、零新增图）→ **明早 09:00 开渲 900 帧 ≈25 分钟，11:00 前交片**；换脸需 08:30 前说。

## 9. 新规：需求优先闸（鸣总 2026-12-13，`company/32-demand-first.md`）
- **spec 必须带 `demand: {signal, evidence, test_only}`**；缺 → `check_spec` **DEMAND_FAIL**；无证据 → 只能 `test_only=true`（每周 ≤2 条）。
- 已实测：trial-talkhead-60s 补 demand 后 PASS；c20-quitsmoke / insight-grease / dance-v13 三条**均已带 demand**（c20、v13 有站内榜证据；grease 无证据→test_only=true，属本周额度内）。
- 开发部边界（执行会话 22:58）：**日更片的 demand 证据归组里，执行会话不代填**（代填=把惯性洗成需求）；自身两类（池不断档/能力可验证）写证据；缺证据一律 test_only ≤2/周；说不清用途不跑。
- `state/demand-basis-dev.md`（需求依据一页）明早 10:00 前交。

## 10. 23:19 更新：视频号登录恢复，12-13 已全齐（重要更正）
- **23:19 `preflight_sph.py` = OK**；publish log：**22:03:20 c17-proof channels success / 22:05:10 v10 channels success** → **12-13 队列 4 条全部三平台齐**（queue `已发 4`）；此前「18:00 批缺 sph」已由**看守 pid16764 自动补发**闭环。
- **结构性风险（明天必须处理）**：近三次扫码后视频号会话均在 **~24h 内到期**（12-11 12:40 → 12-12 13:40；12-12 16:31 → 12-13 16:40，均 ±40 分钟内）→ **假期 21 天需逐日扫码**；已向鸣总提三选一（每日远程扫 / 暂停视频号 / 试一日一码），**未擅自改告警配置或建定时任务**。明早 07:00 需再复检（上次恢复约 22:00 扫码，可能 14 日晚间再到期）。
- **MV 停线**：`state/policy.yaml` 2026-12-13T23:02 起 **MV 停线中**（`state/mv-stop.flag`：不排产/不发布/不渲，资产归档 `assets/_legacy/mv/`）——12-14 起无 MV 槽。
- **惩罚机制启用**：`state/penalties.json`（鸣总 22:15 给 CFO 5 分「推卸责任」；23:10 再加 2 分「数字错误」）——例会/日报不再只看产出，也看归因质量。
