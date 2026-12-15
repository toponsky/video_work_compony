# 2026-12-15 09:07–09:10 视频号登录恢复/补发链路只读核验

- 核验人：`verify-recovery`（lead 子会话，共享任务 `task-2`；owner 无冲突）
- 核验窗口：2026-12-15 09:07:42–09:13:05 UTC（都柏林本地时间同 UTC，冬令时）
- 工作区：`/Users/yimingliu/视频翻拍公司`
- 范围：①09:07–09:10 实况；②活码一致性/有效期；③`scripts/sph_login_recover.py` 与 `scripts/publish_all.py --platforms sph` 补发链路；④12:30 slot3、18:00 slot4/5 暴露面与降级策略；⑤09:06「三平台未齐」告警来源与转绿条件。
- **只读声明**：本核验未发布、未重载/刷新登录页、未取码、未运行 `--snap`、未另起看守、未写 lock、未改排程或生产脚本；除本文件外未写任何文件。读取 Pi `/api/company` 为只读 GET；读取 `~/.dsh/storages/schedule.json` 与 `~/.dsh/sessions/` 会话记录为只读旁证（子会话不能调用 `schedule_list` 工具，改读调度持久化文件并核对 live 投递记录）。
- 说明：核验期间现场发生了**活码轮换**（09:08:42 过期 → 09:09:02 重载出新码）与其他人/会话的只读现截，本报告按时间线如实记录。

---

## 0. 结论摘要（TL;DR）

1. **实况与 lead 描述基本一致，但在 09:08:42 之后已变**：owner=`session-9e9cdf91`、lock `expires=18:20`、唯一看守 `pid 79681`（`--deadline 2026-12-15T18:15 --publish-start 2026-12-15T08:30`）存活；preflight 09:08 仍 `ERROR 300342`；08:30 两条仍 `published_partial`（缺 sph，dy+xhs 已 success）。**lead 手里的 090321 / 090726（sha `6d620f41…`、t=`1797325380620`）在 09:08:42 被判过期并由 owner 重载作废；09:09:02 出 090902（sha `56f0db95…`、t=`1797325722458`），09:12:26 复核仍同图未过期，但 09:14:16 亦过期、09:14:36 再轮换为 091436（sha `19777c1d…`、t=`1797326056945`，live，由 lead 会话 beaaae36 重载并投递）**。若需给鸣总投码，**以现场最新码为准（09:15 时=091436；其 sha 记录有出入见 §2.3）**。
2. **扫码后自动补发路径**：看守 `check_loop` 检测到页面跳离登录页（或每 180s preflight）→ 恢复 → `republish()` 对队列中**所有 `status=="published_partial"` 的 slot** 逐条执行 `publish_all.py --slot N --platforms sph --day <day>`。当前队列只有 **slot1、slot2** 是 partial → **当前扫只会自动补 slot1/slot2 的 sph**；若 12:30/18:00 批未恢复而被降级，扫码时它们也会进入 partial 并被同一轮 `republish` 一并补上（直到看守 18:15 截止）。
3. **不会重复发 dy/xhs**：`publish_all --platforms sph` 只把 `sph` 放进平台循环（L272-276、L303-321），dy/xhs 不在本次平台列表；sph 自身还有 ledger `channels success` skip、后台同标题查重、slot 锁、API 优先+浏览器兜底重试等防重。**但幂等有 4 个已发现的缺口/边界**（见 §3.6，尤其 `sph_already` 的 ledger key 写错、slot1 后台同标题查重因 title/short 不一致失效、`publish_all` 自身不拿 slot 锁）。
4. **扫码成功后会自动更新**：queue（`publish_sph_api.py` 置 `published`+`published_at`）、ledger（`record_publish.py` 写 `channels=success`）、中台（`publish_sph_api` POST `platforms=["sph"]` → `record_publish`/`finalize_pi` GET-merge 追加，最终 `platforms=["sph","douyin","xhs"]`、`status=published`）；`finalize_pi` 只在 publish 成功分支被调用。
5. **补发失败会怎样**：`publish_all` 失败会发 urgent《发布失败…》并 exit 3；看守 `publish_sph` 再发 urgent《视频号补发 slot=N … 失败》，`republish` 记 `fail`；随后 main **仍然** `expire_lock()`、发 normal《视频号登录已恢复》正文带「补发结果：slotN=fail」并 **exit 0**。看守**一次性退出**，不及时重试；失败 slot 留在 `published_partial`，需人工 `publish_all.py --slot N --platforms sph`（或 `--publish-only`）再补；lock 已过期，登录页可能被随后的 :15 清扫回收。
6. **12:30 / 18:00 暴露面**：slot3 `20261214-c21-snow`、slot4 `20261214-c22-scale88`、slot5 `20261215-dance-rabbit-mei-v14` 当前均 `ready/gate=ready`。**12:15 前恢复即 12:30 正常三平台**；17:45 前恢复即 18:00 正常。未恢复则 `daily_publish` 走 `degrade_on_sph_fail` 自动降级 dy+xhs + `published_partial` + `ensure_company_partial` 建/合中台行 + 飞书告警；12:40/18:40 定时 `verify_platforms` 会报 PARTIAL/GAP 并发邮件。若在 12:30–18:15 之间扫码，看守的 `republish` 会把当时已降级的 slot3/4/5 一并补 sph；**若拖到 18:15 看守截止之后才扫，自动补发不再存在，必须人工补**。
7. **09:06「三平台未齐」告警来源**：`scripts/verify_platforms.py`（发邮件走 `scripts/notify_email.py`）。**09:06 这一封不是 08:40 定时任务，而是协调员会话 `session-3f5b4323` 在 09:06:21 手工复跑 `python3 scripts/verify_platforms.py --day 2026-12-15`（未加 `--no-email`）**，09:06:23 输出「已发邮件」→ 09:06:31 邮件入站（`email-42e51af8…`）生成 IM 告警会话 `session-beaaae36`（即本 lead 会话）。同一缺口在 **08:44:12** 已由 08:40 定时任务（`schedule-d2e42a8b`，session-4e02f6e8 于 08:40:11 运行 `verify_platforms.py`）发过一封（`email-36822531…`）。**09:06 是重复提醒，非新故障**。
8. **转绿条件**：中台 `/api/company?day=2026-12-15` 两条 `status∈(published,published_partial)` 且 `platforms` 同时含 `sph+douyin+xhs`（当前缺 `sph`）→ `verify_platforms` 由「PARTIAL 2 条 / GAP 2 条缺视频号 / exit 2」转「无 GAP / ALL_OK 三平台齐 / exit 0」；同时 queue→`published`、ledger→`channels` success、`finalize_pi` 令 `status=published` 后 PARTIAL 行也消失。**下一班定时 verify 在 12:40（当前仍会再发一封），12:40 前补齐即可止警。**

---

## 1. 09:07–09:10 实况

### 1.1 preflight（只读，实际运行）

- 命令：`python3 scripts/preflight_sph.py`（`scripts/preflight_sph.py` L1-54，只读调 `post_list` 探针，ego space 名 `sph-check-<ts>`，结束 `keep:false` 关闭）
- 运行时间：**09:08:23Z 起，09:08:30Z 结束**
- 输出：`ERROR 自检接口返回 300342`；**退出码 1**
- 说明/存疑点：脚本对 `300333/300334` 才映射 `LOGIN_REQUIRED` / exit 2（L49-50），**300342 落到末尾 `ERROR` / exit 1**（L51）。看守/`daily_publish` 均以 `rc==0` 为唯一成功判据（`sph_login_recover.py` L344/349、`preflight()` L159-166；`daily_publish.py` L638-642），故不影响判定；但 runbook/告警文案里「LOGIN_REQUIRED（exit 2）」对 300342 不成立，属诊断口径瑕疵。

### 1.2 lock / pid / 看守进程 / 日志

- `state/locks/sph-login-owner.lock`（read @09:08；09:09:15 被 owner 更新）关键字段：
  - `owner=session-9e9cdf91-bc25-4e62-a26c-dd12f302668f`
  - `since=2026-12-15T09:02:59+00:00`
  - `expires=2026-12-15T18:20:00+00:00` ✓（与 lead 描述一致）
  - `watch_pid=79681（09:03:25 起；09:07 续窗：--deadline 2026-12-15T18:15 --publish-start 2026-12-15T08:30…）`
  - `qr_served_at=2026-12-15T09:03:21+00:00`、`qr_served_file=~/.dsh/im/sph-qr-090321.png`、`qr_sha=6d620f4154c3`
  - `qr_delivered_at=2026-12-15T09:04:26+00:00`；飞书 img `om_x100b7d246825f4a4c3d95f0121` / text `om_x100b7d2469cdf4acc04b5711d6`
- `state/sph-login-recover.pid` = `79681`
- `ps -p 79681 -o pid,ppid,lstart,etime,state,command`（09:08:13 实查）：
  ```
  PID=79681  PPID=1  STARTED=Tue Dec 15 09:05:06 2026  ELAPSED=03:07  STAT=S
  /Library/Frameworks/Python.framework/Versions/3.11/Resources/Python.app/Contents/MacOS/Python scripts/sph_login_recover.py --deadline 2026-12-15T18:15 --publish-start 2026-12-15T08:30
  ```
  → 进程存活，参数与 lead 描述一致。
- `pgrep -fl sph_login_recover`（09:12:04）：唯一看守 `79681`；另见一条瞬态 `bash -c … s.snap(fresh=False)`（pid 82681，非看守、非本会话，09:11–09:12 只读现截复核，不改码）。**未发现第二个看守。**
- `state/sph-login-recover.log` 尾部（09:08–09:12 实况）：
  ```
  2026-12-15T09:03:00 SNAP 当前码已过期（糊化+刷新图标）→ 重载登录页重取，不投过期码
  2026-12-15T09:03:21 REOPEN 登录页已重开并出码 https://channels.weixin.qq.com/login.html?t=1797325380620
  2026-12-15T09:03:25 ===== recover watch start deadline=2026-12-15 12:15:00 =====
  2026-12-15T09:03:32 #1 preflight rc=1 ERROR 自检接口返回 300342 url=login
  2026-12-15T09:05:06 ===== recover watch start deadline=2026-12-15 18:15:00 =====
  2026-12-15T09:05:13 #1 preflight rc=1 ERROR 自检接口返回 300342 url=login
  2026-12-15T09:06:56 #6 看守中 url=login
  2026-12-15T09:08:24 #10 preflight rc=1 ERROR 自检接口返回 300342 url=login
  2026-12-15T09:08:42 SNAP 当前码已过期（糊化+刷新图标）→ 重载登录页重取，不投过期码
  2026-12-15T09:09:02 REOPEN 登录页已重开并出码 https://channels.weixin.qq.com/login.html?t=1797325722458
  2026-12-15T09:09:05 #12 看守中 url=login
  2026-12-15T09:11:08 #18 看守中 url=login
  2026-12-15T09:11:44 #19 preflight rc=1 ERROR 自检接口返回 300342 url=login
  ```
- `state/sph-login-recover.out` 尾部：`09:05:06 start deadline=18:15`、`09:05:13 #1 rc=1 300342`、`09:06:56 #6 看守中 url=login`。
- **时间戳不一致（低危，留痕）**：lock 文本写「watcher pid 79681 09:03:25 起 / 09:07 续窗」，但一手日志/进程/health 显示：**09:03:25 起的是 pid 79146**（deadline 12:15），**09:05:06 起才是 pid 79681**（deadline 18:15）；`state/login-health.log` 09:05:24 记「09:05 停 79146 → 起 79681」、`state/alerts.log` 09:05 条同、lock 在 09:08 读取时 mtime=09:05:09。→ **操作事实（79681 存活、参数、18:15/18:20）正确；lock 里「09:03:25 起 / 09:07 续窗」的叙述有误**，建议 owner 顺手校正（不阻塞）。

### 1.3 09:07–09:10 现场时间线（关键）

| 时间(UTC) | 事件 | 证据 |
|---|---|---|
| 09:03:21 | 登录页重载（t=`1797325380620`），出码 090321 | log、lock |
| 09:04:26 | 090321 飞书+IM 投递 | lock、login-health |
| 09:05:06 | 看守 79681 起（deadline 18:15） | ps、log、login-health 09:05:24 |
| 09:06:11 | 二会话现截同码 090611（sha 6d620f41） | `~/.dsh/im/sph-qr-090611.png`、audit slot2 |
| 09:07:26 | lead 现截同码 090726（sha 6d620f41）；`content/sph-qr.png` 同步更新 | 文件 sha/mtime；**与 lead 描述一致** |
| 09:08:23–30 | 本核验 preflight = `ERROR 300342` rc=1 | 本报告 §1.1 |
| 09:08:42 | **090321/090726 被判过期（糊化）** → owner 重载登录页 | log、lock |
| 09:09:02 | 新活码 **090902**（t=`1797325722458`，sha `56f0db95…`）→ `content/sph-qr.png` + `~/.dsh/im/sph-qr-090902.png` | log、文件、lock 09:09:15、audit slot2 09:09 |
| 09:12:26 | 他会话只读现截（fresh=False）同码 090902；`content/sph-qr.png` mtime 更新、sha 不变 | 文件 sha/mtime、pgrep 82681 |
| 09:12:43 | Pi 12-15 仍仅 id 88/89：`published_partial`、`platforms=[douyin,xhs]` | GET `/api/company?day=2026-12-15` |

---

## 2. 活码一致性 / 有效期

### 2.1 哈希与像素自检（只读）

| 文件 | size | mtime | sha256 | md5 | 纯黑像素占比(<20) | `qr_expired`(<0.05) |
|---|---|---|---|---|---|---|
| `content/sph-qr.png`（09:07 时） | 22734 | 09:07:26 | `6d620f4154c39c63…` | `88f21140…` | 0.2244 | False（有效） |
| `~/.dsh/im/sph-qr-090321.png` | 22734 | 09:03:21 | `6d620f4154c39c63…` | `88f21140…` | 0.2244 | False |
| `~/.dsh/im/sph-qr-090726.png` | 22734 | 09:07:26 | `6d620f4154c39c63…` | `88f21140…` | 0.2244 | False |
| `~/.dsh/im/sph-qr-090611.png`（参考） | 22734 | 09:06:11 | `6d620f4154c39c63…` | — | — | — |
| **`content/sph-qr.png`（09:09 后，现）** | **22686** | **09:09:02** | **`56f0db9565906754…`** | — | **0.2313** | **False** |
| **`~/.dsh/im/sph-qr-090902.png`** | **22686** | **09:09:02** | **`56f0db9565906754…`** | — | **0.2313** | **False** |

- 09:07 时三文件（`content/sph-qr.png`、090726、090321）**完全同图**，sha `6d620f41…`，与 lead 描述一致。
- 09:08:42 之后 `content/sph-qr.png` 与 090902 同图（sha `56f0db95…`）。
- `qr_expired()` 判据（`scripts/sph_login_recover.py` L140-154）：转灰度，纯黑（<20）像素占比 **<0.05 → 过期（微信糊化+中心刷新图标）**；实测有效码 0.22–0.23、过期糊化 ≈0。故 09:07:26 的 090726 在当时判为有效；但该判据只能识别「糊化过期」，**不能证明码未被扫/未失效**——最终 liveness 仍以扫码或页面跳离登录页为准。
- 页面 `t`：090321/090726 = **`1797325380620`**；090902 = **`1797325722458`**（均见 `REOPEN` 日志行）。
- 操作说明：本核验**未执行 `--snap`**（`--snap` 无 `--fresh` 时虽「不重载」，但会写 `content/sph-qr.png` 与 `/tmp/sph-qr-snap.png`，可能与 owner 并发写冲突；且当时不重载也会在过期时自动触发重载，属禁止动作）。只做了文件读取、哈希与像素比只读计算。

### 2.2 当前活码结论

- **09:03:21–约 09:08:42 的活码 = 090321/090611/090726（sha 6d620f41…）**，已过期作废。
- **09:09:02 起的活码 = 090902（sha 56f0db95…，t=1797325722458）**；09:12:26 复核仍同图、未糊化。参照本轮实测，微信码约 4–7 分钟会被糊化（085615→09:03:00 约 6m45s；090321→09:08:42 约 5m21s），**090902 已于 09:14:16 到期**（见 §2.3）。
- 给鸣总投码前请以现场最新码为准。

### 2.3 核验收尾时的现场更新（09:14–09:15，非本会话动作）

- 09:14:15 lead 会话 `session-beaaae36` 现截发现 090902 已过期 → 自愈重载：`09:14:16 SNAP 当前码已过期 → 重载`、`09:14:36 REOPEN t=1797326056945`；`~/.dsh/im/sph-qr-091436.png`（09:14:36，22723B）与 `content/sph-qr.png` 同图。
- **091436 实测**（本核验 09:14:58 只读复核）：sha256 = `19777c1dda8f6c4b08e2da8c6179416a5f5639fea5239675a8e1195e0a8545f0`；`qr_expired` 纯黑占比 0.2224 → **LIVE（09:14:36 截）**；09:15 飞书投递成功（图 `om_x100b7d241e5fa0a0dfc0d34990` / 文 `om_x100b7d241e65f4acc31b2da58f`）并登记 IM（见 `state/login-health.log` 09:15:00 条）。
- **存疑（待 lead 校正）**：`state/login-health.log` 09:15:00 条把 091436 写成 `sha f0571038…`，与实文件 `19777c1d…` 不一致（`content/sph-qr.png` 与 `~/.dsh/im/sph-qr-091436.png` 两者均为 `19777c1d…`）。可能为笔误/取错哈希；**以文件实算 `19777c1d…` 为准**（或再 `shasum` 复核后改日志）。另：lock 的 `qr_sha` 仍停在 `56f0db95…`（090902），owner 尚未把 091436 写入 lock（不影响扫码，但 lock/health 两处对不齐）。
- 看守运行未受影响：09:14:54 #28 preflight 仍 `ERROR 300342`；唯一看守 79681 存活；09:15 时 Pi id 88/89 仍 `published_partial`、`[douyin,xhs]`。

---

## 3. 补发链路精读

### 3.1 触发与主流程（`scripts/sph_login_recover.py`）

- 主入口 `main()` L359-418：
  - 看守模式（无 `--snap`/`--publish-only`）：解析 `--deadline`/`--publish-start`（L400-405）→ `check_loop`（L408）→ 成功则 `LOGIN_RECOVERED`、`time.sleep(3)`、`republish(start=publish_start)`、`expire_lock()`、`alert normal「视频号登录已恢复」`、`return 0`（L408-414）；到点未恢复 `WATCH_RESULT=still_auth_fail`、`expire_lock()`、alert urgent、`return 3`（L415-418）。
- `check_loop()` L325-356：
  - 每 20s（`POLL=20` L38）读登录页 URL（`page_url()` L71-78）；`NOSPACE` → `reopen_login()`；**URL 不再含 `login`** → `preflight()`，`rc==0` 即返回 True（L340-345）；
  - 每 180s（`PREFLIGHT_EVERY=180` L39）主动 `preflight()`，`rc==0` 返回 True（L346-352）；`n%6==0` 打「看守中」（L353-354）。
  - 因 `--publish-start=08:30`、当前已过 08:30，`republish(start=...)` 的「未到最早补发时间暂缓」（L309-311）不会触发。
- `expire_lock()` L288-296：向 lock 追加 `closed_at=now/expires=now` → 登录恢复后 lock 立即过期（后续 :15 `ego_sweep` 可回收登录页 space；此时页面已跳离登录页，不再需要）。

### 3.2 `republish()`（L299-320）——扫码后自动补哪些 slot

- `load_day()` L169-186：`SPH_RECOVER_DAY` 环境变量 > **最近一个含 `published_partial` 的队列文件**（按文件名倒序）；当前即 `2026-12-15`。
- `pending_slots(day)` L189-192：**只取 `status=="published_partial"` 且有 slug 的条目**。
  - **当前（09:07–09:10）队列**：slot1 `20261215-news-gas`、slot2 `20261215-insight-whiteshoes` 为 `published_partial`；slot3/4/5 为 `ready` → **现在扫码只会自动补 slot1、slot2 的 sph**。
  - 若 12:30/18:00 未恢复被 `daily_publish` 降级，则对应 slot 也会变 `published_partial`，扫码时 `pending_slots` 动态包含它们，一并补。
- 逐条：`sph_already()` L195-217 → 已在册则 `skip`（L304-308，**且不调用 `finalize_pi`**）；否则 `publish_sph()` L262-285；成功 → `finalize_pi(slug, day)` L229-259。
- 结果：`REPUBLISH_RESULT slot1=…,slot2=…`（L318-319）；`main` 的 normal 告警正文带该 summary。

### 3.3 `publish_sph()`（L262-285）

- 先对 `state/locks/publish-{day}-slot{slot}.lock` 做 `flock LOCK_EX|LOCK_NB`（L263-271）；与 `daily_publish.py` L459-468 使用**同一把 slot 锁** → 定时发布与看守补发互斥。
- 拿锁后执行：`python3 scripts/publish_all.py --slot N --platforms sph --day <day>`（L273-275，超时 1800s）。
- 记 `SLOT{N} PUBLISH rc=… :: <tail>`；rc==0 发 normal《视频号补发 slot=N slug 成功》，否则 urgent《…失败》（L276-280）。
- 若拿不到锁：`SLOT{N} LOCKED 另一发布进程占锁，放弃（不重复发布）`，返回 False（L268-271）。

### 3.4 `publish_all.py --platforms sph` 路径

- 入口 `main()` L235-387：读 `content/queue/<day>.json` 取 slot（L246-262）；`gate()` L64-84（成片存在/qc.json/fails 空/human_checked/qc 新于成片 `evidence_gate` L87-107）→ 不通过 alert urgent、exit 4（L266-270）。
- `plats=["sph"]`（`--platforms sph`）；只允许 `sph`（L272-276）。
- **发前后台查重**（L289-300）：`audit_backend_count.py --day <day> --no-email` → 读 `state/audits/<day>-backend-count.json` 的 `backend[].short_title||desc`，`_norm_title()`（仅 `isalnum()` 取前 10 字符，L113-114）建 `backend_titles`；若 `_norm_title(item.title)` 命中 → `SKIP_BACKEND_EXISTS 后台已有同标题`（L309-313）。**注：slot1 命中会失效，见 §3.6-②。**
- 平台循环 `for p in plats`（L303）：
  - `ledger_ok(slug, day, p)` L117-130：ledger key `PLAT_LEDGER["sph"]="channels"`，`<slug>|<day>|channels` 已 `success` → `SKIP_DUP`，不重发（L304-307）。
  - `p=="sph"`（L308-321）：`sph_api_publish()` L168-232 → 调 `scripts/publish_sph_api.py`（**API 优先**）；>5MB 先压 720p（L182-196）；传 `--short`（L205-214，来自 `queue.short`）；`judge()` L133-153 认结果 JSON `ok/found_in_manager`；成功即 `record_publish.py --platform sph` 落台账（L223-231）。API 失败则回退 `publish_platform.py sph` 浏览器路径（L321-329），带 **最多 2 次重试（共 3 次尝试）**，每次重试前 `ego_sweep.py` + 等 60s（L330-366）。
- 收尾：失败平台发 urgent《发布失败 slot=N slug》并写明「重跑…台账已成功的平台会自动 SKIP」（L371-376）；运行 `verify_platforms.py --day <day> --no-email` 写日志（L378-385）；`return 0`（全成）/`3`（部分失败）/`4`（前置校验/未知平台）/`5`（队列缺失或无 slot）（L255-261、270、387）。
- **只补 sph**：本次 `plats` 仅 `["sph"]`，dy/xhs 不进循环；`sph` 成功后 queue、ledger、中台由 `publish_sph_api`/`record_publish`/`finalize_pi` 回写（§3.5）。**不会重复发 dy/xhs。**

### 3.5 扫码补齐后各状态如何更新

| 状态面 | 更新者/位置 | 结果 |
|---|---|---|
| queue | `publish_sph_api.py` L327-337 | 对应 slug `status="published"`、`published_at=now`、清 `last_error`，写回 `content/queue/<day>.json` |
| 中台 `/api/company` | `publish_sph_api.py` L339-352 POST `platforms=["sph"]`、`status="published"`、`video_id`；`record_publish.py` L49-79 GET-merge 追加 `sph`；`finalize_pi()` L229-259 GET 当前行、补齐 `sph/douyin/xhs`、PATCH `platforms`+`status="published"` | 终态 `platforms=["sph","douyin","xhs"]`、`status="published"`（注意 POST 阶段可能短暂把行写成 `sph` only；`record_publish`/`finalize_pi` 会补回 dy/xhs） |
| ledger | `publish_sph_api.py` L370-378（以及 `publish_all.sph_api_publish` L223-231 的 `record_publish`，重复写会 `SKIP_DUP`） | `state/publish-ledger.json` 新增 `<slug>|2026-12-15|channels` = `success` |
| verify | `publish_all` L378-385 + 后续人工/12:40 定时 | 见 §5.2 |
| 中台行（降级新槽） | `daily_publish.ensure_company_partial` L136-232（降级时） | 12:30/18:00 若降级，无行则 POST `published_partial`、有行 GET-merge PATCH；扫后 `finalize_pi` 才有行可改（修复 968ff19） |

### 3.6 幂等性 / 失败行为 / 缺口

**防重手段（当前生效）**
1. `--platforms sph` 只动 sph，dy/xhs 不重复。
2. `publish_all` 发前 `ledger_ok`（`channels` success 跳过）+ 后台同标题查重（临时）+ `sph_api_publish` 成功后立即落 ledger。
3. 看守 `publish_sph` 用 `publish-{day}-slot{N}.lock` 与 `daily_publish` L459-468 互斥；与另一看守互斥（唯一看守纪律）。
4. 12:40/18:40 定时 `verify_platforms` + `audit_backend_count` 可发现重复条（DUP）。

**补发失败会发生什么**
- `publish_all`：失败 → urgent 告警 + exit 3；`publish_sph`：再发 urgent《视频号补发 slot=N … 失败》；`republish` 记 `fail`（L312-317）。
- `main` 随后仍 `expire_lock()` + 发 normal《视频号登录已恢复》正文「补发结果：slotN=fail」（L411-414），**exit 0**（不是失败码）。看守**一次性退出，不重试**。失败条目保持 `published_partial`；需人工重跑 `publish_all.py --slot N --platforms sph`（或 `sph_login_recover.py --publish-only`）；此时 lock 已 expired，登录页可能被 :15 清扫关掉（API 路径不依赖页面，但若回退浏览器路径需重开登录页/需注意）。
- **`sph_already` skip 分支不 finalize**（L304-308、L313-315）：若中台已有 `sph` 但 queue 仍 partial / status 非 published，`republish` 只记 `skip`、不 PATCH 中台 `status=published`、不改 queue → 可能残留 `published_partial`（`verify_platforms` 仍会打 PARTIAL 行，但若无 GAP 仍 exit 0）。
- **拿锁失败即放弃**（L268-271）：若扫码时恰逢 `daily_publish` 正在发同一 slot（持锁），看守记 `fail` 并最终退出；若该 `daily_publish` 同时因 300342 降级，则该 slot 可能留在 partial 而无人自动重补（窄竞态）。
- **`publish_all` 自身不拿 slot flock**（仅 `daily_publish` 与看守 `publish_sph` 拿）：若「发布班手工 `publish_all`」与「看守自动补发」并发，双方都不互斥（ledger/后台查重均在发前检查，存在双发窗口，类似 12-14 slot1 事故模式）。当前靠 lock 规则（其他会话勿手动发布，唯一看守/唯一 owner，D-20261214-11）约束，**非代码硬闸**。

**已发现的具体缺口（建议开发部修，均不阻塞本次恢复）**
1. **`sph_already()` 的 ledger key 写错**（`sph_login_recover.py` L210-215）：检查 `f"{slug}|{day}|sph"`，而 `record_publish.py` L49-50 实际写 `|channels` → 该分支**永不命中**（ledger 文件实查只有 `|channels`，无 `|sph`）。当前 `sph_already` 只靠 Pi `/api/company` 判 sph；若 Pi 回写失败而 ledger/后台已有，防重会退化到 `publish_all` 的 `ledger_ok` 与后台查重。
2. **slot1 后台同标题查重失效**（`publish_all.py` L296-297 vs L309-310）：`_norm_title(item.title)` 对 `20261215-news-gas` = `你家一年烧多少气中位`；后台 `short_title`=`你家一年烧多少气7438度` → `_norm_title` = `你家一年烧多少气74`，**不相等** → `SKIP_BACKEND_EXISTS` 对 slot1 不生效（slot2「白鞋洗完别暴晒」可正常命中）。若 slot1 sph 已发但 Pi/ledger 未落账，仍可能重复发；后核必须比后台条数。
3. **`audit_backend_count` 配对对 slot1 也有同源错位**（`audit_backend_count.py` L54 `norm()` 同样取前 10 字符；L154-165 用 `norm(c.title).startswith(key[:10])`）：news-gas 的 `short_title` 与 `title` 前 10 字不同 → 补发后预期输出「后台 2 / 中台 2 / 配对 1 / 重复 0」（`equal = backend_n==central_n and not dups` 仍为 true，不会发不一致告警，但 `matched` 只有 1、`unmatched_backend` 有 news-gas）。属已知口径瑕疵，需在看板/汇报中说明，不要误判漏登。
4. `check_loop` 检测「页面跳离登录页」依赖 URL；若扫码后页面未跳转，最迟 180s 的 preflight 也会发现（L346-352）。
5. 一次性看守：成功 → `expire_lock` 退出。若扫码发生在 12:30 之前，之后 18:00 再失效/降级就没有自动补发；属设计（一次恢复覆盖当前 partial + 登录约 24h 有效），但需知晓。

---

## 4. 12:30 slot3 与 18:00 slot4/5 暴露面

### 4.1 当前队列与排程

- `content/queue/2026-12-15.json`（实读）：
  - slot1 `20261215-news-gas`：`published_partial`（dy 08:31:55 / xhs 08:37:58 ✓，缺 sph）
  - slot2 `20261215-insight-whiteshoes`：`published_partial`（dy 08:34:25 / xhs 08:34:48 ✓，缺 sph）
  - slot3 `20261214-c21-snow`：`ready`，`gate=ready`（16.333s，G5 00:13:34，gate_align 1 OK/0 FAIL）
  - slot4 `20261214-c22-scale88`：`ready`，`gate=ready`（16.333s，G5 00:42:01）
  - slot5 `20261215-dance-rabbit-mei-v14`：`ready`，`gate=ready`（14.4167s，G5 02:32:38；**留档注：`qc_assembly` 仍指旧版 a2617c48，待补为 3f13539b**；`publish_all.gate` 不校验 qc_assembly，但 17:50 precheck/gate_align 需复核）
  - `schedule = {08:30:[1,2], 12:30:[3], 18:00:[4,5]}`；`profile=Profile 2`。
- `state/policy.yaml`：`publish.runs: [08:30, 12:30, 18:00]`；`degrade_on_sph_fail: true`（L49-55）。
- 调度（`~/.dsh/storages/schedule.json` 实读 + live lastDelivery）：
  - `48461f8f…` 每日发布-12:30（搞笑）`daily_publish.py --slot 3`，active，next 12:30
  - `4b124d61…` 每日发布-18:00 `daily_publish.py --slots 4,5`，active，next 18:00
  - `d2e42a8b…` 三平台齐发核对 08:40/12:40/18:40，active，last 08:40:01（→ session-4e02f6e8），next **12:40**
  - `d6052c62…` 队列预检 17:50（只读），`92dcb938…` ego 清扫 :15（8/10/12/14/16/18/20/22）
  - `dd9b1ae6…` 15:00 v14 判定线；`813efe2e…` 三平台保活每小时；`964b71c9…` 20:00 登录双检；`7ae57a73…` 21:40 双检
  - **未找到独立的 12:15 / 17:45 preflight 定时任务**：runbook L45/L151 明确 12:15/17:45 preflight 由**发布班执行、值班兜底**（手动 tee `logs/preflight-2026-12-15-1215.log` / `-1745.log`），不是调度任务。
- `company/08-daily-ops.md` §8（L116-137）**已过时**：仍写「四个定时任务 09:00/12:30/18:00/21:00、一个队列只放一个平台」；当前事实以 `state/policy.yaml`、`state/runbook-2026-12-15-morning.md`、队列与调度为准（08:30/12:30/18:00 三批，三平台齐发/降级）。本报告不引用 §8 做判据。
- `state/next-plan.md`「2026-12-15 计划」（L225-244）：12-15 验收关注 08:30±10min、无同片重复、preflight 留痕；今日 #1/#2 等与 sph 无直接冲突。`state/day-shift-2026-12-15.md` 硬约束同：`12:15 → 12:30 slot3；17:45 → 18:00 slot4+slot5`。

### 4.2 恢复窗口与降级策略（未恢复会怎样）

- **12:30 slot3**：
  - **12:15 前恢复（或至少在 12:30 `daily_publish` 的 preflight 时已 OK）** → 正常三平台（sph API 为主 + dy/xhs），slot3 `published`，12:40 verify ALL_OK。
  - **未恢复** → `daily_publish --slot 3`：preflight 失败 → `NO_LOGIN` urgent 告警（L643-657）→ `degrade_on_sph_fail`：`SPH_SKIPPED AUTH_FAIL` → `fanout_platforms` 发 dy+xhs → `item.status="published_partial"` + note「缺视频号(300342)，已降级发抖音+小红书，待扫码后补 sph」→ `ensure_company_partial` 建/合中台行（无行则 POST `published_partial`、`platforms=[douyin,xhs]`；已有行 GET-merge）→ `_sync_queue_item` + 写队列 → urgent《【缺视频号】…》告警（L659-693）。12:40 `verify_platforms` 读 `published_partial` → PARTIAL + GAP 缺视频号 + 邮件；`audit_backend_count` 若跑，后台/中台均不含 sph（central 只数含 sph 行）→ 暂不产生 sph 对账差异。
- **18:00 slot4/5**：同上；**17:45 前恢复** → 正常；未恢复 → 两条均降级 dy+xhs、`published_partial`、建中台行、告警；18:40 verify → PARTIAL 2 条 + GAP；21:30 汇报「缺视频号」清单。
- **扫码时机与自动补发**：
  - 12:30–18:15 之间扫码：看守仍在跑（deadline 18:15），`pending_slots` 会包含当时所有 `published_partial`（slot1/2 + 已降级的 slot3/4/5），逐条 `publish_all --slot N --platforms sph` + `finalize_pi` → 全部转绿。**注意 12:15 与 14:15/16:15/18:15 的 ego 清扫会 keep `sph-login-qr`（依赖未过期 lock，expires 18:20）。**
  - **18:15 之后**扫码：看守已到点退出/`expire_lock`，**无自动补发**；需人工 `publish_all --slot N --platforms sph`（先查 ledger；发布班唯一 owner）。
  - **12:30 附近窄竞态**：若扫码恰逢 `daily_publish --slot 3` 持锁，看守 `publish_sph` 会 `LOCKED` 放弃并退出；若该 `daily_publish` 已被 preflight 判失败并降级，slot3 可能留下 partial 无人自动补（见 §3.6）。
- 其他相关：05:00 视频号采集因 300342 失败（未覆盖旧数据）；登录恢复后 12:00/15:30/21:50 的 channels 采集/补采可刷新中台数据（属数据侧，不阻塞发布）。

---

## 5. 09:06「三平台未齐」告警来源与转绿条件

### 5.1 告警来源（一手证据）

- 告警脚本：`scripts/verify_platforms.py`（L70-77 调 `scripts/notify_email.py --subject "【视频翻拍公司】三平台未齐 <day>"`；`--no-email` 时不发邮件；退出码：全齐 0 / 有 GAP 2 / API 失败 3）。
- 定时任务：`schedule-d2e42a8b-aa31-420d-a47f-9a03697726b7`「三平台齐发核对（08:40 / 12:40 / 18:40）」，active，`lastDelivery=2026-12-15T08:40:01.983Z` → `session-4e02f6e8`；该会话 08:40:11 执行 `python3 scripts/verify_platforms.py`；**08:44:12** DSH 收到邮件 `email-36822531-5901-4557-83c7-caf2fc41c662`（同主题）→ 生成 08:44 告警会话 `session-6c3a2ee5`（alerts.log 08:48 条已记录并核验属实）。
- **09:06 这一封**：
  - 09:06:21 协调员/白班协调会话 **`session-3f5b4323`** 在 08:30 批复核里执行 `python3 scripts/verify_platforms.py --day 2026-12-15`（**未加 `--no-email`**，见其 bash 调用）；
  - 09:06:23 该命令输出：`2026-12-15 已发布 2 条，三平台未齐 2 条 / GAP 20261215-insight-whiteshoes: 缺 视频号 / GAP 20261215-news-gas: 缺 视频号 / 已发邮件`；
  - 09:06:30 邮件入站 `email-42e51af8-b248-441b-81fb-260d5fbbf669`，正文「Subject: 【视频翻拍公司】三平台未齐 2026-12-15 … whiteshoes: 缺 视频号 / news-gas: 缺 视频号」→ 09:06:30 新会话 `session-beaaae36-87a5-4a1f-b5f7-a1677cdb1497`（标题「三平台未齐视频条目提醒」，即本 lead 会话）。
- 结论：**09:06 告警 = verify_platforms.py 手工复跑（协调员 3f5b4323）触发的重复邮件**，同一缺口（300342 降级）在 08:44 已由 08:40 定时任务告过一次；**非新故障**。**下一个定时告警点是 12:40**（若 12:40 前未补齐，会再发一封）。
- 旁注：`state/alerts.log` 最后一条停在 09:05；`verify_platforms` 走 `notify_email.py` 发信，不写 `alerts.log`，所以 `alerts.log` 里没有 09:06 条目属正常。

### 5.2 扫码补齐后哪些条件转绿

`verify_platforms.py` 判据（L25-78）：
- 读 `GET http://192.168.178.132:8080/api/company`；取 `day==2026-12-15` 且 `status∈("published","published_partial")` 的 rows（L30-33）；`status=="published_partial"` 先打 `PARTIAL …` 提示（L34-36），**但仍逐行核对**。
- 每行 `missing = [p for p in ("sph","douyin","xhs") if p not in platforms]`（L38-45）；`gaps` 为空 → `ALL_OK 三平台齐`、exit 0（L64-69）；否则逐条 `GAP <slug>: 缺 …`、发邮件（非 `--no-email`）、exit 2（L65-78）。
- 另有重复发布检测（L46-62）：`object_id/object_ids` >1 或 `post_count/publish_count` >1 → `DUP_PUBLISH` 提示（不影响 exit 判定，但需人工看）。

**转绿链（扫码 → 补齐 → 全绿）**
1. 扫码成功 → 看守 `check_loop` 返回 True（URL 跳离登录页或 preflight rc=0）。
2. `republish` 对 slot1、slot2（以及当时已降级的 slot3/4/5）执行 `publish_all --platforms sph`。
3. `publish_sph_api` 成功 → queue `published`；POST 中台 `platforms=["sph"], status="published"`；`record_publish` 追加 `sph` + ledger `channels=success`。
4. `finalize_pi` GET-merge → `platforms=["sph","douyin","xhs"]`、`status="published"`。
5. 此时 `verify_platforms --day 2026-12-15`：无 GAP、无 PARTIAL 行 → **`ALL_OK 三平台齐`、exit 0、不再发邮件**（`publish_all` 收尾也会跑一次 `--no-email` 留日志）。
6. 其他应同步转绿/核对项：
   - `state/publish-ledger.json`：`<slug>|2026-12-15|channels=success`（两条）；
   - queue slot1/slot2 `status=published`；
   - 中台 id 88/89 `status=published`、`platforms=[sph,douyin,xhs]`（当前 `published_partial`、`[douyin,xhs]`、`video_id=None`）；
   - `audit_backend_count.py --day 2026-12-15` 重新跑：期望「后台 2 / 中台 2 / 重复 0 / equal=true」；**注意配对预计 `matched=1`（news-gas title/short 错位见 §3.6-③），不会告警但需人工确认两条都在后台、各 1 条**；
   - `publish_all` 发前会跑一次 `audit_backend_count --no-email` 并覆盖 `state/audits/2026-12-15-backend-count.json`（**那是发前快照**，此时 central 只数含 sph 的行 → 0/0）；**补发后必须再跑一次**才能作为「后台条数=应发数」的终局证据（21:55 例行核也会覆盖，但 21:30 汇报要读当天文件，建议 18:00 发完+登录 OK 后先跑）。
   - 08:30 批的 dy/xhs 不再动；复核 ledger 仅新增 `channels` 行，`douyin/xhs` 时间戳不变（08:31:55/08:37:58、08:34:25/08:34:48）。
   - 后台无同片重复：`post/list` 12-15 应为 2 条（news-gas、whiteshoes），`create_time` 为补发时刻；`audit_backend_count` 的 DUP 检查应无输出。

---

## 6. 风险 / 存疑点清单（按优先级）

1. **【高·时效】码已多次轮换**：09:03 的 090321/090726 → 09:09 的 090902 → **09:14:36 的 091436（sha `19777c1d…`、t=`1797326056945`，09:14:58 复核 LIVE）**；090321/090611/090726/090902 均已过期作废。给鸣总投码前必须现场 `--snap` 复核（码约 5 分钟糊化）。另 `login-health` 09:15 条把 091436 的 sha 记为 `f0571038…`，与实文件 `19777c1d…` 不符，见 §2.3。
2. **【高·并发】手工 `publish_all` 与看守补发无共同 flock**：`publish_all.py` 自身不拿 `publish-{day}-slot{N}.lock`（仅 `daily_publish` 与看守 `publish_sph` 拿），若发布班与看守同时补同一 slot，ledger/后台查重都在发前 → 存在双发窗口（类似 12-14 slot1 事故）。当前靠「唯一 owner/唯一看守、其他会话只做只读后核」纪律（D-20261214-11、lock rule）约束；**扫后不要并行手工补发**。
3. **【中·幂等】`sph_already` 的 ledger key bug**：查 `|sph` 实际写 `|channels`，该防线失效，只剩 Pi `/api/company` 判断；若 Pi 写失败/读失败，可能重复补。
4. **【中·幂等】slot1 后台同标题查重失效**：`_norm_title(title)` 与后台 `short_title` 前 10 字不一致（news-gas）；slot2 正常。补发后必须核对后台 2 条、每条 1 条、无重复。
5. **【中·路径】看守拿不到 slot 锁即放弃且退出**：若扫码恰逢 12:30 `daily_publish` 持锁运行，可能留下降级后的 slot3 部分未补；需后核发现后人工补。
6. **【中·路径】`sph_already` skip 不 finalize**：若中台已有 sph 但队列/状态未落，`republish` 只 skip，可能残留 partial 状态。
7. **【中·一次性】看守成功即 `expire_lock`+退出**：若 12:30 前扫码，18:00 再失效/降级时无自动补发（需新看守/人工）；若 18:15 后才扫码，自动补发不存在。
8. **【低·文档】lock 时间戳叙述有误**：`watch_pid=79681（09:03:25 起；09:07 续窗）` 与实际（79146 09:03:25 起→79681 09:05:06 起、09:05 续窗）不符；操作事实正确。建议 owner 校正，避免后续审计误读。
9. **【低·诊断】preflight 300342 返回 exit 1 而非 2**：脚本仅映射 300333/300334 为 LOGIN_REQUIRED；看守用 rc==0 判 OK 不受影响，但按 runbook「exit 2」核对会误判。
10. **【低·口径】`audit_backend_count` / `publish_all` 的 title-vs-short 前 10 字配对**：news-gas 补发后 `matched` 预计 1/2、`unmatched_backend` 有 news-gas；因 `equal` 只比条数（2=2）不会告警，但不能凭 matched=1 判漏登；需人工确认。
11. **【低·口径】`finalize_pi` 无条件补齐三平台**：当前两条已有 dy/xhs，等价于只补 sph；若未来某行只成功部分平台，`finalize_pi` 会把三平台都写上（可能掩盖缺口）。属语义风险，不在本次路径触发。
12. **【低·文档】§8 过时**：`company/08-daily-ops.md` §8 仍是旧四档/单平台口径，不能据此判 12:15/18:00；以 policy/runbook/队列/调度为准。
13. **【低·计划】12:15/17:45 preflight 无独立定时任务**：依赖发布班/值班手动执行与 tee（runbook L45/L151）；若漏跑，12:40/18:40 的 verify 仍会告警，但会晚 10 分钟、且 12:30/18:00 已降级。建议发布班按时留痕。
14. **【低·观察】slot5 的 `qc_assembly` 仍指旧版**（`a2617c48` vs `3f13539b`）：`publish_all.gate` 不校验该字段，但 17:50 precheck / gate_align 需确认，避免 18:00 被 gate 拦。
15. **【信息】09:06 邮件是重复提醒**：08:44 已由 08:40 定时任务告过；12:40 若仍未补齐会再发。若想减少噪音，可让 12:40 任务在仍有 300342 时按已知缺口处理（但不应静默，当前保持响亮提醒符合 D-20261213-16）。

---

## 7. 扫后后核清单（给发布班/后核会话）

1. `python3 scripts/preflight_sph.py` → `OK 视频号已登录（明天无云）`、rc=0。
2. 看守日志：`state/sph-login-recover.log` 出现 `LOGIN_RECOVERED 进入补发`、`REPUBLISH 检查 2026-12-15`、`SLOT1 PUBLISH rc=0 …`、`SLOT2 PUBLISH rc=0 …`、`FINALIZE <slug> platforms=['sph','douyin','xhs'] status=published ok=True`、`REPUBLISH_RESULT slot1=ok,slot2=ok`、`LOCK expired`（或失败时 `slotN=fail`，转人工补）。
3. queue：`content/queue/2026-12-15.json` slot1/slot2 `status=published`、`published_at` 为补发时刻；slot3–5 保持 `ready`（若已降级则 `published_partial` 且补后 `published`）。
4. ledger：`state/publish-ledger.json` 两条 `|channels` success；dy/xhs 原时间戳未变。
5. 中台：`GET /api/company?day=2026-12-15` id 88/89 → `status=published`、`platforms=["sph","douyin","xhs"]`。
6. `python3 scripts/verify_platforms.py --day 2026-12-15 --no-email` → `ALL_OK 三平台齐`、exit 0（无 PARTIAL/GAP/DUP）。
7. `python3 scripts/audit_backend_count.py --day 2026-12-15` → 后台 2 / 中台 2 / 重复 0 / equal=true（配对按 §6-10 看 matched；并确认后台各 1 条、无 news-gas 重复）。
8. 中台 `/api/publish` 与后台 `post/list` 交叉确认：12-15 视频号 2 条、无同片重复。
9. 若扫码时 12:30/18:00 已降级：同样核对 slot3/4/5 的 ledger `channels`、中台 platforms、verify 与后台条数=应发数。

---

## 8. 只读边界与留痕

- 本会话写文件：**仅本文件** `state/audit/2026-12-15-0907-recovery-verification.md`。
- 未运行：`sph_login_recover.py`（含 `--snap`/`--fresh`/`--publish-only`）、`publish_all.py`、`publish_sph_api.py`、`daily_publish.py`、`relogin_sph.py`；未改 lock/pid/queue/ledger/中台/排程/生产脚本。
- 实际执行：`python3 scripts/preflight_sph.py`（用户明确要求，只读探针）；`shasum -a 256`/`md5`/`stat`/PIL 只读像素比；只读读文件/GET Pi；`ps`/`pgrep`；只读解析 `~/.dsh/storages/schedule.json` 与相关会话 `.jsonl.zstd`（只读解压）。
- 观察到他人动作（非本会话）：09:11–09:12 pgrep 见瞬态 `bash -c … s.snap(fresh=False)`（pid 82681）对 `content/sph-qr.png` 做同码现截（sha 未变，仍 56f0db95）；09:09:02 的重载出码由 owner `session-9e9cdf91` 执行。
- 完成定义：本文件（结论+证据+行号+时间戳+风险）；下一步=发布班/协调员按 §7 在扫码后后核，12:15/17:45 前若未恢复按 §4.2 降级并知悉 12:40/18:40 会再告警。
