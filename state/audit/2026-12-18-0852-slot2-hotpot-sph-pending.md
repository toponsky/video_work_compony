# 2026-12-18 08:52 slot2《缺视频号》告警处置（20261217-insight-cc-hotpot · 登录 300333 真失效 → 补 sph 待扫码）

> 告警邮件：`Subject: 【视频翻拍公司】【缺视频号】20261217-insight-cc-hotpot 已降级发布`（2026-12-18 08:33:32 入站）。
> 正文：`slot=2 20261217-insight-cc-hotpot`；称「视频号 300342 失效，已降级发小红书；抖音失败，队列标 published_partial；补 sph：`python3 scripts/publish_all.py --slot 2 --platforms sph`」。
> 本会话：lead `session-ac32c7ab`（slot=2 告警轮；08:52 首版，09:05 补 09:00 看守交接）。分工：slot1 由 `session-d9f5cae4`（slot=1 告警轮）；实际补 sph 由看守 25853 / 发布班（先查 ledger、只补 sph）；QR 单点=协调员 `bc3e0bf7` / 续码 `session-bc9c0c37`。

## 1. 结论（截至 08:52，仍未恢复）

1. **不是 300342，真因 300333 / LOGIN_REQUIRED（视频号登录态真失效，非 ego 误判）**：07:11:56 起扫码窗口；08:00 / 08:15 preflight 均 `LOGIN_REQUIRED`；`sph_api_precheck` 08:39 双路复检 `AUTH_FAIL 300333`；08:35:13 鸣总扫 08:30 码后页面曾跳 `platform/statistic/post`，但 preflight 08:35:20 / 08:35:28 仍 `rc=2`，页面随后退回 `login.html`（登录态未落住）；08:37:01 / 08:38:39 / 08:41:50 / 08:45:00 / 08:48:11 复检均 `LOGIN_REQUIRED`。
2. **dy+xhs 已齐，无需重发**：xhs **08:33:31** success；抖音首试 08:33:05 失败（**并发 `sph_api_precheck` 全量清场关掉在飞 `dy-pub-*` → `Task space does not exist`；非 ego 抖动/非登录**）→ 08:33:50 重试、**08:34:17** success（`DY_RESULT ok:true stage:verify`；dy 告警轮 `session-8732a625` 闭环，事故账 `state/incidents/2026-12-18-cc-hotpot-dy-task-space-closed.md`）。**无重复**：08:38:47 抖音后台只读实查 `作品(108)`，`热菜别等凉` 仅 **1 张**（08:34 发布），首试未落作品；SC `高考改革放慢` 1 张 08:31。
3. **队列 / 中台 / ledger 当前态**：
   - `content/queue/2026-12-18.json` slot2：`published_partial`，`published_at=2026-12-18T08:33:32.017103+00:00`；note 已更正实际码 300333（脚本降级文案硬写 300342，已报开发部），并写「waiting 扫后 `publish_all --slot 2 --platforms sph` 补 sph」。
   - 中台 `/api/company` 行 **id102**：`status=published_partial`、`platforms=['xhs','douyin']`、`published_at=2026-12-18T08:33:32.017103+00:00`、`updated_at=2026-12-18T08:34:17.298Z`、`video_id=null`、`video_path=content/output/pub/20261217-insight-cc-hotpot.mp4`；note 末句仍写 300342，补发后一并更正。
   - `state/publish-ledger.json` 12-18 共 **4 行 success**（slot1 SC dy 08:31:20 / xhs 08:31:59；slot2 CC xhs 08:33:31 / douyin 08:34:17）；**无 channels 行 → 视频号从未提交，补发属首发不是重复**。
   - `verify_platforms --day 2026-12-18 --no-email` = `PARTIAL 2 条`（`20261217-insight-cc-hotpot`、`20261217-news-seniorcycle`，均只缺视频号）；`audit_backend_count` 08:30 = `BACKEND_UNAVAILABLE`（NO_SESSION，登录页）→ 12-18 后台条数未核，恢复/补发后必须重跑。
4. **补 sph 现不可执行（也不该执行；当前甚至无活码）**：`publish_all.py --slot 2 --platforms sph` 在 300333 下会 API_FAIL → 回退浏览器 `sph_publish.js`（另开 space 仍 LOGIN_REQUIRED）→ 最多 3 次重试 + 失败告警；既补不上，又新增告警/占用 ego，且可能干扰唯一登录页。**本会话未运行实际补发**；按分工由看守/发布班在扫码恢复后补发。
5. **就绪性已预核**：`publish_all.py --slot 2 --platforms sph --day 2026-12-18 --check-only` → **GATE PASS OK**（`logs/publish-all-2026-12-18-slot2.log`；未开浏览器）。扫码恢复后同一条命令即可补发。
6. **缺档账**：已在 `state/sph-missing.md` 登 slot2 待补行（08:41，dy/xhs 时间、缺 sph、300333）；合计待补 **2 条**（slot1 行由 session-d9f5cae4 登账）。补上后 slot2 行移「已补」。

## 2. 扫码窗口 / 看守状态（08:52 实测）

| 项 | 实测 |
|---|---|
| 看守 | 旧看守 **25853** 于 **09:00:09** `WATCH_RESULT=still_auth_fail` 到点退出（`LOCK expired`）；**新看守 pid 52375** 09:03:13 起（`--deadline 2026-12-18T12:15 --publish-start 2026-12-18T08:30`，日志 `state/sph-watch-2026-12-18e.out`），09:03:21 首检仍 `LOGIN_REQUIRED` |
| 最近 preflight | 08:57:46 `#297 rc=2 LOGIN_REQUIRED`；09:03:21 新看守 `#1 rc=2 LOGIN_REQUIRED` |
| 当前活码 | **09:12:26 新活码** QR_SRC `001MO6RL09FNml2U`；`content/sph-qr.png` / `~/.dsh/im/sph-qr-091226.png` 71,887B / sha256 `183f6ad7…`（session-318bd757 09:11:57 重载抽出、09:13 飞书直投鸣总；~09:17 到期；过期回「重发」）。历史：09:05 021SPpF（~09:10 过期）→ 09:12 新码；以最新为准 |
| 历史码 | 08:30:35 0016npS（08:35 扫后未落住）→ 08:37 021CNWG → 08:44 011Myoyn → 08:49 031aN3j → 08:54 001YOBQ → 08:58:49 031Cj1x；以最新为准，旧码作废 |
| 锁 | `state/locks/sph-login-owner.lock` owner=协调员 `bc3e0bf7`，**expires 12:15**；12:00–12:15 再出码；**12:15 未恢复 → 12:30 `[B3 c27-3shot]` 降级 partial**；09:00:09 已发 urgent 告警《视频号仍未扫码登录》（待补 2 条）；**补发班 `session-87f7406b` 已接「补后核验（queue/ledger/中台/verify_platforms）+ 审计」及「看守漏补/到点后按 slot 锁+ledger 查重后补 sph」主责**（09:10:31 HANDOFF）；本会话 slot2 记录/复核 |
| 本会话边界 | **不重载登录页、不出码、不发布**；只读核验 + 登账 + 本审计 + 留痕 |

## 3. 扫后补发 / 复核步骤（slot2）

1. **补发（owner=看守/发布班）**：扫码后 `preflight_sph.py` = `OK 视频号已登录` → 看守 25853 自动 `publish_all --slot 1 --platforms sph --day 2026-12-18`、`--slot 2`（先查 ledger：`20261217-insight-cc-hotpot|2026-12-18|channels` 不存在才发；只补 sph；`publish_sph_api` 已改为 union platforms，不再覆盖 dy/xhs）→ `finalize_pi` 置 `published`、`['sph','douyin','xhs']`。若看守/发布班漏补：手动同命令（占 `state/locks/publish-2026-12-18-slot2.lock`）。
2. **slot2 记录/复核**：
   - ledger 新增 `20261217-insight-cc-hotpot|2026-12-18|channels` = success（含 clipKey）；`state/publish-channels.log` 出现 `api clipKey=… channels success`；无重复行。
   - `content/queue/2026-12-18.json` slot2 → `published`；note 追加「sph 补发 HH:MM:SS 成功（API 直发）；三平台齐；首发 xhs 08:33:31 / dy 08:34:17」。
   - **中台 id102 PATCH**：`published_at` 恢复为**首发 2026-12-18T08:33:32+00:00**（`publish_sph_api` 会把 published_at 改成补发时刻；若不恢复，20:35 12h 判点 `check_12h.py --recent 14` 时 age≈11.8h 会被漏选；恢复后 age≈12.0h 入选，12h 时点=**20:33**）；note 追加三平台时间线并更正「300342→实际 300333」。
   - `verify_platforms --day 2026-12-18 --no-email` → 期望 `ALL_OK`；`audit_backend_count --day 2026-12-18 --no-email` 重跑（08:30 为 BACKEND_UNAVAILABLE）；collect 补采视频号。
   - `state/sph-missing.md`：slot2 行移「已补」；合计 2→1（slot1 补后 1→0）。
3. **12:30 / 18:00**：12:30 `[B3 c27-3shot 703a37cb]`、18:00 `[c25 8a635a28 + v15 78ec6d1e8b]`；12:15 前未恢复 → 12:30 按同法降级 dy+xhs + partial + 报备；18:00 同法。

## 4. 本会话动作 / 边界

- **写**：`state/sph-missing.md`（slot2 待补行，08:41）；`logs/publish-all-2026-12-18-slot2.log`（check-only PLAN，未开浏览器）；本审计；`state/alerts.log` + `state/login-health.log` 留痕。
- **未做**：未实际运行 `publish_all --slot 2 --platforms sph`（300333 真失效，按分工由看守/发布班扫后补）；未重载登录页/未出码（QR 单点）；未改队列/中台/ledger/脚本/看守/定时任务；未重发 dy/xhs。
- **证据**：`logs/publish-20261218-0830-slots12.log`、`state/incidents/2026-12-18-cc-hotpot-dy-task-space-closed.md`（dy 首试失败根因+无重复复核）、`state/publish-channels.log`、`state/publish-ledger.json`、`state/audit/2026-12-18-0830-degrade-postcheck.md`、`state/sph-watch-2026-12-18.out`、`logs/publish-all-2026-12-18-slot2.log`、`/tmp/slot2/pislot2-before.json`。
- **协作**：已与 slot1 轮 `session-d9f5cae4` 对齐分工（slot1/slot2 各记各的；sph-missing 各写各行；扫后互报）；已告续码 `session-bc9c0c37`。
- **补后单写者（09:17 最终对齐）**：`session-87f7406b`（补发班）统一写 queue note 闭环、`state/sph-missing.md` 移行「已补」、verify/audit_backend_count/collect、总审计；**本会话只改 Pi id102**（`published_at` 恢复首发 `2026-12-18T08:33:32+00:00` + note 三平台时间线）**+ 本 slot2 审计**；`session-d9f5cae4` 只改 Pi id101。sph-missing slot2 待补行本会话 08:41 已登，移行留 87f7406b；queue 本会话未写（08:30 note 为发布班所写）。

done: 核 slot2 dy+xhs 齐（08:33:31 / 08:34:17）、sph 缺（真 300333）；登 `sph-missing` slot2 待补行；`check-only` GATE PASS；写本审计 + alerts/login-health 留痕。
open: **slot2 sph 待扫码补发**（当前活码 `031aN3jn13RUGa1y` / `content/sph-qr.png` 08:49，~08:54 到期；过期回「重发」）；补后需恢复 Pi id102 `published_at=08:33:32` + note、verify/audit 重跑、sph-missing 移「已补」、collect。
next: 鸣总扫最新码 → 看守/发布班 `publish_all --slot 2 --platforms sph` → 本会话/接续轮按 §3 复核；12:15 未恢复 → 12:30 B3 降级 partial。
