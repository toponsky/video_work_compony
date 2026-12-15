# 变更记录 · whisper 锁全覆盖 + tela_assemble spec 路径校验（2026-12-15 05:45，执行会话，例会立项整改 2 项）

> 授权：2026-12-15 05:40 例会（值班经理）整改 2 项；值班 05:45 转达「你侧 12-15 白天」。

## ① whisper 调用统一走锁（并发=1）
- **问题**：`/tmp/whisper.lock` 只在 strict_qc/vo_qc 的 `sh()` 里；诊断/手工/其它脚本仍直接 `whisper …`
  → 02:21 出现两个 small 并发；我 03:30 的诊断也绕过锁 → ASR 互相拖慢（c28 一次 19 分钟）。
- **改法**：新增 `scripts/whisperq.py`（内部 `flock /tmp/whisper.lock`，原样转发参数）；
  `mv_lyric_qc.py` / `mv_subs.py` / `serial_assemble_native.py` / `mv_lyric_qc_chunked.py`
  的 whisper 调用改走 `whisperq.py`（strict_qc/vo_qc 已自带锁，未动）。
- **回归**：语法检查 5 个脚本通过；`whisperq.py --help` 语义等同上游；诊断统一写法
  `python3 scripts/whisperq.py <wav> --model medium …`（不再直接 `whisper …`）。
- **回滚**：`git revert` 本次 commit（或把 4 处改回 `["whisper", …]`），无数据影响。

## ② tela_assemble `--spec` 路径校验
- **问题**：`--spec /tmp/v14_spec.json` 曾被接受（v14 追认 A 时我自己用过一次）→ 装配脱离 spec 留痕。
- **改法**：`tela_assemble.py` 载入 spec 前校验 `abspath` 必须匹配
  `…/content/YYYY-MM-DD/<name>.json$`，否则 `sys.exit("拒绝装配：spec 不在 content/YYYY-MM-DD/ 下 …")`。
- **回归**：`--spec /tmp/v14_spec.json` → **拒绝**；`--spec content/2026-12-15/20261215-dance-rabbit-mei-v14.json` → 通过校验（后续因 clips 缺失正常报错）。
- **回滚**：删除该校验块即可（一行）。

## 未做（诚实记）
- 未对本夜已交付片重跑（不改历史 sha）；未 commit 其它会话正在改的文件。
