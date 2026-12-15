# 开发部主管 · 夜班交班（2026-12-15 23:35 → 12-16 早班）

## 今晚在做什么（夜班 23:30–06:30）
| 项 | 状态 | owner | 时线 |
|---|---|---|---|
| 12-17 新闻 Senior Cycle | spec PASS 48.542s / L2-weak / policy_72h | 新闻组→执行会话 | 23:50 起渲 → 00:31 齐 → 00:35 出片 → **01:00 G5** |
| 12-17 longform-03 | spec 169.66s(2.83min) / DH 17 段 87.8s≈2.22h | 产品部→执行会话 | cards/TTS/G0 00:35 → **00:40–00:50 起渲** → 02:50–03:10 完 → G4/G5 早班 |
| 12-17 队列（槽 2/3/4 池内 0 生产） | c23-3shot / c24-3shot / ricepot | 建队班 | 12-17 22:30 建（今晚 23:25 三样核） |
| ep1 YouTube 修复版 8938412a | audio_gap 0.02 / 产品部 23:12:52 重签 / gate 1 OK | **Owner/CFO 重传** | 今晚或明早；重传后写 publish-notes（URL/上线时刻/新 48h） |
| B3 c27-dogtable-3shot | 23:02 起渲 → 装/QC | 生产班 | G4/G5 → 12-17 第 10 条 |

## 12-16 已定稿（**夜班别碰**）
5/5 ready（gate_align --queue 5 OK / precheck 5 可发 / empty_slots []）
slot1 SPPI 6d059ebd（short 会计费一年涨13.8%）｜slot2 毛衣 51d91ab3（毛衣别挂着晾）｜slot3 c19 7a59cb96（先交押金）｜slot4 c29 a4522807（就尝一只）｜slot5 longform-02 b894fdbc（AI写作能替人写吗）
发次：08:30 [1,2] / 12:30 [3] / 18:00 [4,5]

## 12-15 终局
- 发布：**5/5 三平台齐（ALL_OK）**；sph 20.5h 中断（12-14 22:40→12-15 19:00）→ 19:01–19:07 补发 5 条
- 长口播 ep1 8.5min：G5 13:14:39 → 20:17 上 YouTube（Public）→ **22:10 发现音频空洞（18 段 DH 无声）→ 22:29 CFO 改 Unlisted → 修复 8938412a → 待重传**
- GPU 09–23：已发生 51.5%（含空 45.3% / 上限 57.2%）→ **80% 不可达**，如实报
- 事故：19:16:40 重启（Owner 发起 + shutdown stall；无 jetsam/无 panic → **原因未明**）；丢 dh05 + B1 qc，已补

## 今天新增/修的机制（12-16 例会要点）
1. **AUDIO_GAPS 硬闸**（strict_qc 978aea3 + `audio_gap_check.py` fcfa56f）：解码音频 < 容器−0.5s → FAIL；**QC 的 ASR 必须从成片音轨**
2. **gate_align 签核绑定**（f9fe120）：human.sha256_12=final sha + human.at≥final mtime（堵「签 v1 换 v2」）；**回填 55 个**；`--sign-only`（a8fccd5/c523edc）
3. **strict_qc >120s 拒起**（07c576b）；`/tmp` pid 隔离 + 同 slug 拒起（ae0f9ec）
4. `_gpu_busy` 假忙修（43a0341：只认可执行/脚本名）；gpu_gate 死 pid 自动清锁（e029fb4）
5. heartbeat：check_machine（machine-load.json）/ alert 超时 45s+pending 重试 / login 告警前实时 preflight / backlog<3 告警
6. SOP：§八 DH≤5s+采样口径+**DH dur 写引擎实长**(8c99291)｜§九 先冻结再签核｜§十 punch 须成片测｜§十一 YouTube 上传留记录
7. 其他：precheck 认 partial（21afd93）｜成本幂等键（f42d38b）｜长口播 verdict AVD 口径（0bdf80d）

## 12-16 早班待办（我 06:20 备站会）
- 08:00 preflight｜08:30 发 [1,2]｜12:30 [3]｜18:00 [4,5]
- 12-17：news G5（01:00 若未过 → 早班）｜longform-03 前置/G5｜12-17 队列（c23/c24 3shot + ricepot + longform-03 + news）
- ep1 重传跟进（Owner/CFO）｜补核 12-14｜news-gas 中台 BACKEND_ONLY PATCH
- 例会：重启原因未明（非 OOM）/ 监控已上 / Docker VM 待查 / 4 次陈旧快照 / 替身 QC 风波 / 交接窗口
