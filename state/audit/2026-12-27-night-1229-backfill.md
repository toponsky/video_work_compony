# 12-29 回填审计 · 2026-12-27 夜班（e8f56624，23:30 班）

> 角色：开发部夜间生产协调员（23:30 班）｜范围：**只回填 12-29 队列 s2/s3**（审查部 G5 签后）+ 备料留档；不出片/不渲染/不发布/不改 company/不改 12-28/12-30/12-31 队列/不改任何已签 qc
> 依据：`demands/2026-12-27-tonight.md`（23:30 → 12-29 s2/s3 集9/集10；最低交付=两条 ready）、`company/23-quality-gate.md`
> 回填脚本：`state/audit/2026-12-27-night-fill-1229-s2s3.py`（`--only s2|s3`，先备份；只填已签条，未签 SKIP）
> 备份：`/tmp/queue-2026-12-29.before-night-fill.json`（回填前原态：s4 相亲 ready + empty[1,2,3,5] + signed 1）

## 1. 回填两条（实核）

| 项 | s2 集9 | s3 集10 |
|---|---|---|
| slug | `20261229-remake-lovevs15-newyear` | `20261229-remake-cat15-3` |
| 标题 / short | 以前的过年 vs 现在的过年（15s）/ 过年以前现在 | 猫 15s·第三弹（打工 vs 创业 Ⅲ）/ 创业还是上班 |
| 成片 | `content/output/20261229-remake-lovevs15-newyear/final.mp4` | `content/output/20261229-remake-cat15-3/final.mp4` |
| final sha256_12 | **`b7cb29e26781`** | **`851fa4749cb4`** |
| final 体积 / 帧 / 时长 | 7,878,327B / 360 帧 / 15.0s / 24 CFR / 1080×1920（00:41:32） | 18,063,533B / 360 帧 / 15.0s / 24 CFR / 1080×1920（23:59:32） |
| G5 签核 | **审查部 2026-12-28T00:43:48**（items 六项齐） | **审查部 2026-12-28T00:00:42**（items 六项齐） |
| qc_sha12（重算一致） | **`0763409621df`** | **`e5edcd20503a`** |
| 签后 qc 未改 | ✓（重算 = 签时值；final mtime < 签时） | ✓（重算 = 签时值；final mtime < 签时） |
| fails | **[]** | **[]** |
| E4 | hits=[]（边界 3/6/9/12；6.0 软切收注 1） | hits=[]（边界 3/6/9/12；12.0 软切收注 1） |
| ASR 逐句 sim | 1.0 / 0.778 / 0.667 / 0.875 / 1.0（文本全对；标点/句读收注） | 1.0 / 1.0 / 1.0 / 1.0 / 1.0 |
| 响度 / 峰值 / motion | I −15.32 / TP −1.9 / motion 2.9 | I −14.57 / TP −1.9 / motion 3.2 |
| 字幕 / 标题字 / 角标 | 9 cue 单行；「过年以前现在」6 字 0–3.0s；角标 30/30 | 5 cue 单行；「创业还是上班」6 字 0–3.0s；角标 30/30 |
| qc_assembly.final | 对齐（sha `b7cb29e26781…` / size 7,878,327 / mtime 00:41:32） | 对齐（sha `851fa4749cb4…` / size 18,063,533 / mtime 23:59:32） |
| audio_gap | ok（gap 0.0） | ok（gap 0.0） |
| 06-qc | ✓ `content/output/20261229-remake-lovevs15-newyear/06-qc.md`（00:43） | ✓ `content/output/20261229-remake-cat15-3/06-qc.md`（00:00） |
| 图 | 0 新图（抽帧 love-vs t01/t03/t04；同集4 同源） | 0 新图（R5–R9 复用） |

- 集9 返工：v1 `a627a15fc7f8`（8,127,511B；E4 镜内硬切 8.25）留档 `final-v1-e4.mp4` + `qc-v1-e4.json` 不送；修法 = **p03c 场景文本对齐 m03 首帧**（原 p01–p05 写「night / fruit and candy / warm lamp」与 m03 白天大窗房不符 → H3 漂移）→ m03-v6（seed 88550017）E4 scene=[]；重装 → final `b7cb29e26781`。
- 集10：一次过（无返工）；R5–R9 复用；5 镜口型（s1 双猫橘说/狸闭；s2–s5 单猫）。
- 集9 注记（06-qc）：① 跨镜背景差异收注（m01–m03 城市窗房 / m04–m05 白框窗房；同集4 同法）；② m03 根因修法 + 6 版变量在案；③ 镜5 无红包/手机动作（仅台词+定格）；④ E4 6.0 软切；⑤ ASR 标点/句读；⑥ 8% 缓推；⑦ 人耳/分发/12h 未核。

## 2. 12-29 队列终态

| slot | 档 | slug | 片 | 时长 | sha12 | G5 签 | status |
|---|---|---|---|---|---|---|---|
| 2 | 08:30 | `20261229-remake-lovevs15-newyear` | 集9 过年 15s（5 镜） | 15.0s | `b7cb29e26781` | 审查部 2026-12-28T00:43:48 | ready |
| 3 | 12:30 | `20261229-remake-cat15-3` | 集10 猫Ⅲ 15s（5 镜） | 15.0s | `851fa4749cb4` | 审查部 2026-12-28T00:00:42 | ready |
| 4 | 18:00 | `20261229-remake-xiangqin` | 相亲 A 缩版（8 镜） | 45.625s | `4dda52b70880` | 审查部 2026-12-24T19:48:48 | ready（未动） |

- `empty_slots = [1, 5]`（s1 周二无新闻；s5 跳舞线 B 停排）；`schedule = {08:30:[2], 12:30:[3], 18:00:[4,5]}`；`signed_ready_now = 3`；`pending_now = 0`。
- 改动范围：`content/queue/2026-12-29.json` 仅此一个队列（items +1/+1、empty [1,2,3,5]→[1,5]、gate_state、schedule_note、empty_slots_note、note、top_updated_*）；**12-28（22:37）/ 12-30（12-23）/ 12-31（12-24）/ 12-27（18:01）零改动**。
- 验证：`python3 scripts/gate_align.py --queue content/queue/2026-12-29.json` → **GATE_ALIGN_OK ×3；SUMMARY 3 OK / 0 FAIL**；`python3 scripts/daily_publish.py --precheck --queue content/queue/2026-12-29.json` → **PRECHECK 3 条可发 / 0 条坏 / PRECHECK_OK**（s2 7.5MB / s3 17.2MB / s4 27.3MB；到期检查 OK）；`qc_sha12` 重算一致；签后未改 qc；未发布。

## 3. 备料（12-30 s4）：季可 集2《出门》

- spec `content/2026-12-30/20261230-remake-jike-ep2.json`（8 镜 40.0s；check_spec PASS；4+4=8 遍沿用集1 审查部裁）；首帧 8（`content/output/20261230-remake-jike-ep2/firstframes/s01–s08.png`；复用集1 6 + 新出 2：s01 `48014f57` / s04 `197391a4`；refs 复用集1 4）。
- G0：值班 23:47 签（`firstframes/.feet-checked`）；裁：s7/s8 4+4、s03 复用 m03、12-30 s4 收。**审计小点**：`.feet-checked` 写「审查部 04:50 复看 过」（= 集1 签时，qc-audit 未见集2 行）→ 已请审查部 12-28 补一行确认；G0 值班已签，不阻塞。
- 图账：LinSeek 2 张 **$0.0889**（23:35:48 / 23:36:25；wallet 52.957003 → 52.868113；余额 $52.87）；`state/linseek-cost.json` 逐笔；12-27 本班合计 2 张 $0.0889（≤$0.35/天；发布线 $2.0/天）；渲染/TTS/ASR 本地 $0；集9/集10 = 0 新图。
- 详：`state/audit/2026-12-27-night-jike-ep2-prep.md`；`content/output/20261230-remake-jike-ep2/README-jike-ep2.md`。

## 4. 池子 / 范围

- `state/buffer.json`（00:31 扫）：buffer_items **17**（未变；集9/集10 进队列不进池；无多余产物 → 未追加 `state/buffer-pool.md`）；approved_total 102→103。
- 未动：12-28 队列（3 ready + [1,5]）；12-30（s1 新闻 pending + empty[2,3,4,5]）；12-31（空）；`company/`；任何已签 qc；未发布；未抢卡/未 kill 他人进程（m03 迭代由执行会话串行做）。

## 5. 缺口 / 交接（12-28）

- **sph**：23:38 仍 LOGIN_REQUIRED；23:00 重扫新码 `2077971e` 投鸣总成功 + 看守 16786（deadline 12-28 09:00）；**12-28 08:30 集6 需扫成**，未 → 降级 dy/xhs + partial + 报备；12-27 三条 partial 待补 sph。
- **12-28 12h**：集6 20:30 / 集7 00:30（12-29）/ 季可 06:00（12-29）；12-27 12h：集8 00:30 / 猫 06:00（缺 sph → 未核注）。
- **12-29**：s2 集9 / s3 集10 / s4 相亲 ready；s1/s5 空槽报备；12h 判点 20:30 后（集9/集10 翻拍条单列：12h 播放 vs 同线 + 完播 ≥35%；首例不设必爆；48h 复判）。
- **12-30**：s1 新闻 B#2（12-29 16:30 定题；无题空报备）；s2/s3 系列脚本待产品部 12-28 12:00；s4 季可 集2 待 12-28 夜/12-29 产（VO 8 + h3_audio_drive 8 镜 + push-in）→ 签后回填 `20261230-remake-jike-ep2`；季可 集2 首帧审查部复看补记。
- **DeepSeek**：12-27 cap 25（今日 13.67 截至 20:00；余额 ¥44.39 ≈1.7 天 → 紧急报鸣总充值）。
