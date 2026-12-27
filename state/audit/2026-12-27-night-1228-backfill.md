# 12-26 夜班（23:30 班 · session-23d32f6f）· 12-28 s2/s3 回填与四查记录

- 时间：2026-12-27 00:10（s2 回填）/ 00:22（s3 回填）
- 依据：`demands/2026-12-26-tonight.md`（必做：集6 → 12-28 s2；集7 → 12-28 s3；0 新图）；`state/qc-remake-checklist.md`（M1–M7 + A–F）；`company/23-quality-gate.md`
- 回填脚本：`state/audit/2026-12-27-night-fill-1228-s2s3.py`（支持 `--only s2|s3 --dry`；断言：human_checked.by、签 sha = final sha、qc_sha12 未变、fails=[]、qc_assembly.final = 根 final、06-qc 存在）
- 备份：`/tmp/queue-2026-12-28.before-s2s3-fill.json`（任何回填前）、`/tmp/queue-2026-12-28.before-night-fill.json`（s2 回填前）

## 一、结果（两条 ready，12-28 s2/s3）

| 条 | slug | 时长 | G4 | G5 | 去向 |
|---|---|---|---|---|---|
| 集6 回家 15s | `20261228-remake-vs-ep2` | 15.0s / 360 帧 | **fails=[]**（E4 hits=[] 4 边界；ASR s1 0.875/s2 1.0/s3 0.941/s4 1.0/s5 1.0；I −15.45 / TP −1.9；motion 1.8；静音 0；7 cue 单行；标题「回家的路」4 字 0–3.0s；角标 30/30） | **审查部 2026-12-27T00:03:57 签**（过·条件注记；sha256_12 `daabdab77dcb`；qc_sha12 `cf9325ccb9ea`；06-qc） | **12-28 s2 ready**（回填 00:10） |
| 集7 猫Ⅱ 15s | `20261228-remake-cat15-2` | 15.0s / 360 帧 | **fails=[]**（E4 hits=[] 4 边界；ASR s1 1.0/s2 0.667/s3 1.0/**s4 1.0**/s5 1.0；I −14.08 / TP −2.5；motion 3.5；静音 0；5 cue 单行；标题「上班还是创业」6 字 0–3.0s；角标 30/30） | **审查部 2026-12-27T00:17:35 签**（过·条件注记；sha256_12 `c5c3ce92591f`；qc_sha12 `6cc53490c155`；06-qc） | **12-28 s3 ready**（回填 00:22） |

## 二、四查（逐条实算）

- 集6：qc.json 存在；fails=[]；human_checked=审查部（six items: same_person, background, props, joke, subs, badge）；签 sha256_12 = 实算 final sha `daabdab77dcb068ad36032740926853eba6e2852ff544af36a0280414039ab80`；qc_sha12 `cf9325ccb9ea` = 实算（去 human_checked）；qc mtime（00:02）> final（00:01:20）；`_qc_writer.at` = `human_checked.at` = 2026-12-27T00:03:57（签后未改 qc）；`06-qc.md` 在；ffprobe 1080×1920 / 24fps CFR / 360 帧 / 15.000s；qc_assembly.final 对齐根 final。
- 集7：qc.json 存在；fails=[]；human_checked=审查部（six items）；签 sha = 实算 final sha `c5c3ce92591fd43dde0ada0d53a4ae32db12599fb1417dcefaae1b704b7b8d42`；qc_sha12 `6cc53490c155` = 实算；qc mtime（00:17）> final（00:12:32）；`_qc_writer.at` = `human_checked.at` = 2026-12-27T00:17:35；`06-qc.md` 在；ffprobe 1080×1920 / 24fps CFR / 360 帧 / 15.000s；qc_assembly.final 对齐根 final。
- 队列：`gate_align --queue content/queue/2026-12-28.json` → **GATE_ALIGN_OK ×3；SUMMARY 3 OK / 0 FAIL**；`daily_publish.py --precheck` → **PRECHECK 3 条可发 / 0 条坏 / PRECHECK_OK**（slot2/slot3/slot4）。
- 12-27 queue **未动**（mtime 12-26 22:36；34176B；gate 3 OK/0 FAIL；precheck 3 可发/0 坏）。

## 三、回填前后

- 回填前：12-28 = s4 季可 ready + empty[1,2,3,5]（signed 1）。
- 回填后：12-28 = **s2 集6 `daabdab77dcb`（签 00:03:57） + s3 集7 `c5c3ce92591f`（签 00:17:35） + s4 季可 集1 `d0e3d9ce08a2`（签 04:50:55，未动） + empty[1,5]**；schedule `{08:30:[1,2], 12:30:[3], 18:00:[4,5]}`；signed_ready_now 3。
- 回填脚本落字段：items（slot/slug/title/short/status/platform/line/gate/type/spec/qc/sources/event_date/file/sha256/duration/desc/note/qcheck）、empty_slots、schedule、schedule_note、empty_slots_note、gate_state、note、top_updated_by/at。
- note 清理：17db9628 00:10 预写的合并句（当时仅 s2 签）已改为更正句（s2 00:10 / s3 00:22）；含「[1,5]」的预写残留已删。
- **未动 s4 item 既有字段**（含 sha 占位串 `d0e3d9ce08a2b1c2…` 与旧 note）：按 12-26 22:30 建队审计，12-28 队 stale 元数据（s4 占位 sha / 旧 note / weekday 文案）由 **12-27 22:30 建队** 清；本班只改 schedule_note/empty_slots_note 使其与实况一致（周一；s2/s3 ready；empty [1,5]）。

## 四、两条的返工链与留档

- 集6（`20261228-remake-vs-ep2`）：
  - 首版 burn `b329785bc5a1`（`_mixed` 数字静音 → ASR skipped / fail 2）→ 不用；改 **VO lane（粉噪 −40dB + limiter）** 重烧 → 根 `final.mp4` 9,196,372B（00:01:20）。
  - 口型方案 ④（每镜只 1 人说）：s1 男「妈，我回来啦。刚下班。」/ s2 妈「工资多少？够花吗？」/ s3 妈「隔壁谁谁家都二胎了。」/ s4 男「那……你呢？」/ s5 男「我这次回来，是接你走的。」；双人首帧 m01–m05 保留（12-26 20:11–13 LinSeek 新出 5 张 $0.222；G0 值班 20:21 签）。
  - 审查部口型核：s1/s4/s5 男嘴张+妈闭；s2/s3 妈嘴张+男低头闭（我抽查 c01–c05 帧一致）。
  - 06-qc 补注（12-27 00:20）：来源留痕（love-vs 半彩 AI 0:38 + 6b167c9f 2:33；换题「回家」/台词自创/反转原创/0 原片）；台词复检 vs 6 原片 ASR 最长公共 2 字 → 0 处 ≥8。
- 集7（`20261228-remake-cat15-2`）：
  - v1（`final-v1.mp4` / `qc-v1.json` 留档，sha 35d7a314dca7）G4 FAIL：s4「想。」→ whisper small+medium 均误识「香」sim 0.00。
  - 修：s4 台词「想。」→「**当然想。**」（≥3 字；spec 同步 `check_spec` PASS；VO 重出 1.28s；drive/vo04 重建 23:38；c04-v2 重渲 00:05:12）→ 换 t04 → 重装（8% 推镜；字幕 s4 改「当然想。」，5 cue）→ 根 `final.mp4` 18,628,672B（00:12:32）→ strict_qc PASS。
  - 审查部 06-qc：s4 嘴强张 0.1–0.7s 覆盖 3 字；s2 0.667（选上班→选上吧 同音）收注；E4 12.0 软切 1 注；0 新图 R5–R9 复用。
- 两条 source 留痕 / 台词复检 / 合规 见各自 `06-qc.md`。

## 五、图片成本与异常

- 本班（12-27 00:00–收工）LinSeek：**0 张 / $0**；无新图。
- 12-26 日账（钱包差）：**$0.3556**（53.312563 → 52.957003；其中 集6 首帧 5 张 $0.222 + 其它 $0.1332）；余额 **$52.957**（≥$3 阈值；≤$2.0/天软上限）。
- TTS（VoxCPM 本地）/ 渲染 / ASR（5090 本地）现金 $0。
- 异常/留痕：① 4 个 `cat >> state/night-watch.md <<'EOF'` 的 bash 进程挂起（4121/9315/98886/99916，ppid 86870；本班未 kill；收工条改走「临时文件 + cat 追加」避开 heredoc）；② 17db9628 与值班 00:10 预写 s2/s3 合并句 → 已更正（见 §三）；③ 集7 v1 留档（final-v1.mp4/qc-v1.json）；集6 首 burn 留档说明见 06-qc；④ 12-28 s4 占位 sha / 旧 note 留 12-27 22:30 建队清；⑤ 本班未动 12-27 queue、未发布、未改 company/、未动已签 qc。

## 六、签后更正 / 补注（2026-12-27 00:30）

- **集7 sha 笔误更正**：17db9628 在 night-watch 00:22 条写「集7 v2 final fd0ed02d707a0c39」→ 盘上无该 sha 文件；**实际签/回填落盘 = `c5c3ce92591f`**（final `c5c3ce92591fd43dde0ada0d53a4ae32db12599fb1417dcefaae1b704b7b8d42`，00:12:32）。留档：final-v1 `35d7a314dca7`（00:12:09）/ final_tmp `e8d2cfe4087d`（23:27:33）/ final2_tmp `2136ac945de0`（00:09:09）。其余核数（fails=[] / ASR / E4 / motion 3.5 / I −14.08 / TP −2.5 / 静音 0）为实测、有效。
- **d8dffbeb 00:23 独立复核确认**：12-28 s2 `daabdab77dcb` / s3 `c5c3ce92591f` / s4 `d0e3d9ce08a2` ready；empty[1,5]；signed 3；gate_align 3 OK/0 FAIL；precheck 3 可发/0 坏/PRECHECK_OK；集7 签核完整性（final 00:12:32 < qc 00:17:35 < 06-qc 00:18:24；qc_sha12 `6cc53490c155` 重算一致；qc_assembly.final 对齐；fails=[]）；spec s4 已「当然想。」；12-27 gate 3 OK/0 FAIL 未变。
- **00:20 条误投**：值班「回夜班 23d32f6f」条误落 d8dffbeb（12-23 夜班）会话 → 已转达；d8dffbeb 未写 12-28 queue。
- **判点口径**：cat15 12h = 未核（sph 过期 / UNVERIFIED_SPH_DOWN；播放 0 = 无新数非真 0）→ 注「未核 + 缺 sph 主平台」，sph 恢复补核；02:09 跳 48h / 06:00 gudou 12h / 08:30 蛋 48h / 18:00 growup 48h 同口径。
- 该补注同时追加在 `state/night-watch.md`（00:30 条）；已报 开发部 9bed8730。
