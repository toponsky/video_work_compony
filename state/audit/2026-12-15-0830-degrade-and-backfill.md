# 2026-12-15 08:30 批降级与补发现场记录（session-dcc6e893，08:38）

> 触发：08:33:08 告警邮件《【缺视频号】20261215-news-gas 已降级发 dy+xhs》→ 本会话「补发视频号内容的发布提醒」。
> 关联：`state/runbook-2026-12-15-morning.md` §P0-A、`state/locks/sph-login-owner.lock`、`state/sph-login-recover.log`。

## 事实（实查，非转述）
- **视频号 300342**：preflight 08:37 仍 `ERROR 自检接口返回 300342`；08:30 批两条 sph 均 AUTH_FAIL。
- **slot1 `20261215-news-gas`**：douyin success 08:31:55；xhs **失败** 08:33:00 `PUBLISH_CLICK_FAILED`（告警邮件写「已发抖音+小红书」时与事实不符）→ 8ae86b4b 重试：08:36 原题失败（08:37:15）→ 08:37:35 换短标题「你家一年烧多少气？中位数7,438度」→ 08:37:58 success（26e633ab 仅做根因实测/publisher 防复发，未发任何笔记）；sph 缺。
- **slot2 `20261215-insight-whiteshoes`**：douyin success 08:34:25；xhs success 08:34:48；sph 缺。
- **队列**：08:34:48 批跑完后 slot1/slot2 仍 `status=ready`（未落 `published_partial`），与告警邮件/runbook 口径不符。
- **登录页/看守**：原看守 pid 57008 于 08:34:37 重开登录页时崩溃（ego 截图失败 `Target closed`）；`sph-login-qr` space 丢失；无看守。登录页在 08:32:08 / 08:33:10 / 08:34:37 三次被关。

## 根因（两处，均未改代码，已同步 8ae86b4b/开发部）
1. `scripts/daily_publish.py` L492：>5MB 条目 `item = {**item, "file": ...}` 产生浅拷贝；后续 `status/noted/published_at` 写到副本，`json.dump(q)` 落盘仍是原 `ready`。
2. `scripts/daily_publish.py` L107 `fanout_platforms` 每平台后调用 `ego_spaces.py --close`（无 `--keep`），登录恢复窗口把 `sph-login-qr` 关掉 → 废码、看守重开崩溃。

## 本会话处置
- 08:36:30 `--snap --fresh --deliver` 重开登录页（space=sph-login-qr id 996）出新活码 `content/sph-qr.png`（567×567，纯黑占比自检 + 目视），复制 `~/.dsh/im/sph-qr-083630.png`；飞书直投（图片 `om_x100b7d3b8f692cacde847d872b` / 文本 `om_x100b7d3b8f71353cc0e61540b4`）+ `dsh_im_return_file` 登记。
- 08:37:41 看守重启：pid 72567，`--deadline 2026-12-15T09:00 --publish-start 2026-12-15T08:30`；`state/sph-login-recover.pid` 记 72567（另一会话同时起了 72635，已杀，保留 72567 唯一看守）。
- 08:37:48 回填 queue：slot1/slot2 `status=published_partial` + `published_at` + note（以实际情况为准；slot1 note 记 xhs 曾失败后补发成功）。
- 08:38:20 `publish_all.py --slot 1 --platforms sph --check-only`：GATE PASS。
- 08:38:30 更新 `state/login-health.log`（QR_SERVED）与 `state/locks/sph-login-owner.lock`（接管/看守/勿重复发）。

## 待办 / open
- **等鸣总扫码**（码 08:36:30 起约 2 分钟有效；过期回「重发」→ 现截，过期自愈重载）；扫码后看守自动 `publish_all --slot 1/2 --platforms sph` + `finalize_pi`。
- 扫后核：`preflight_sph.py` OK → ledger `channels` success → `verify_platforms.py --day 2026-12-15` → `audit_backend_count.py --day 2026-12-15`（后台条数 = 应发数、无同片重复）。
- 根因修复归 8ae86b4b / 开发部 9bed8730（item 拷贝、fanout cleanup --keep sph-login-qr）。

## 08:39 分工确认（会话间消息实核）
- 登录页/看守唯一 owner：**dcc6e893**（本会话）；唯一看守 **pid 72567**（d4b37e77 08:37:41 起，存活）。d4b37e77 只读核验+在其会话回码，不重开/不 --fresh/不手动发。
- slot1 补发跟进：**dcc6e893**；slot2 补发跟进：**2ad29909**（只读核验；仅当看守未补且 ledger 无 success 时按口径兜底）。
- 根因修复：**aaa50d29** 仅改 `scripts/daily_publish.py`（L492 浅拷贝回写原 item；L107 fanout 清理加 `--keep sph-login-qr`），py_compile+单测+只 commit 该文件，待回结果。
- 扫后核验口径（dcc6e893）：preflight OK → ledger channels success → queue published → 中台 platforms 三平台 → verify_platforms → audit_backend_count（后台条数=应发数、无同片重复）。

## 08:41 根因修复落地（session-aaa50d29，slot2 AUTH 告警线程）
- commit **c667f4f**（仅 `scripts/daily_publish.py`，+41/-8）：
  1) `_sync_queue_item(q, item)`：AUTO_SHRINK 浅拷贝后、回写 queue 前，把 `status/published_at/note/last_error` 同步回 `q["items"]` 原条目；**不覆盖 `file`**（队列保留原 final，QC 新旧校验/补发不受影响）。
  2) `fanout_platforms` 清理：`ego_spaces.py --close --keep sph-login-qr`（登录恢复窗口不再关登录页；`platform_keepalive --prefix ka-` 与 `publish_all` 的 `ego_sweep`（锁内自动 keep）本就不碰它）。
  3) 降级 note/告警/PARTIAL 文案按实际 fanout 结果写（slot1 xhs 失败不再写成「已发抖音+小红书」）。
- 验证：`py_compile` OK；E2E 回归 `/tmp/test_dp_fix.py`（临时 ROOT + stub 外部命令，不真发、不碰生产 queue/ledger）：6MB 成片 → AUTO_SHRINK → API fail → preflight 300342 → fanout(dy ok / xhs fail) → 队列落 `published_partial` + `published_at` + note「已降级发抖音；小红书失败，待扫码后补 sph」+ `file` 仍为原 `content/output/.../final.mp4`；ego_spaces 调用含 `--keep sph-login-qr`；降级告警 body 同步实际结果。E2E_OK。
- 范围：未动 queue/ledger/lock/watch/QR；未真发任何平台。12:30/18:00 批起生效（若仍 300342：降级状态将正常落盘、登录页不再被 fanout 关掉）。

## 08:41 补充（8ae86b4b 对账 + xhs 根因）
- 8ae86b4b 08:38:31 整文件写回 queue：slot1/slot2=published_partial；slot1 published_at=08:31:55、note 记 xhs 已成功、中台 id=88；slot2 published_at=08:34:25、中台 id=89；中台两行 platforms=[douyin,xhs]。
- **xhs slot1 根因**（26e633ab）：短标题 22 字 > 小红书 20 字上限 → 改「你家一年烧多少气？中位数7,438度」后 08:37:58 成功（08:37:15 曾再失败一次）。
- 08:41:09 复截：活码仍 sha 4e003625（083630=083714=083850=084015=084110 同码，页 t=1797323771192），preflight 仍 300342，看守 72567 存活（#10 08:40:59 preflight rc=1）。

## 08:43 更正与验收
- **xhs 归因更正**（26e633ab/8ae86b4b 实核）：26e633ab 未重发；slot1 xhs 重试由 **8ae86b4b** 的 publish_platform 进程完成（08:36 原题失败 08:37:15 → 08:37:35 短标题 → 08:37:58 success）。26e633ab 负责根因实测 + publisher 标题适配防复发（xhs_title.py / publish_platform.py / vendor/xhs_publish.js）。
- **xhs 根因**：原标题 22 字 > 小红书 20 字上限（中文 1 / ASCII 0.5 / 向上取整）→ 点发布只弹「标题最多输入20字哦~」不提交，旧脚本误报 `PUBLISH_CLICK_FAILED`；manager 实查仅 1 条短题笔记（审核中），08:31/08:36 失败点击无笔记 → 无重复。
- **中台**：8ae86b4b 已建 12-15 两行 id 88（news-gas）/ 89（whiteshoes），status=published_partial、platforms=[douyin,xhs]、video_path=pub 版 → 看守 `finalize_pi` 有行可 PATCH（待办项闭环）。
- **修复验收（dcc6e893 复核）**：commit **c667f4f** 仅 `scripts/daily_publish.py`（+41/-8）；`_sync_queue_item` 回写原 item（status/published_at/note/last_error，不覆盖 file）；fanout 清理 `--keep sph-login-qr`；降级文案按实际 fanout 结果；`py_compile` OK；作者 E2E（临时 ROOT/stub、不真发）6 例通过。**c667f4f + 968ff19 均已提交**（均仅 `scripts/daily_publish.py`）：c667f4f（+41/-8，浅拷贝回写+`--keep sph-login-qr`+降级文案）；968ff19（+67，`ensure_company_partial` 降级确保中台行：无行 POST upsert / 有行 GET-merge PATCH / 已齐 no-op）。验收：aaa50d29 E2E 三场景、8ae86b4b diff 复核、dcc6e893 复核 py_compile/diff；`scripts/daily_publish.py` 工作区 clean。另 9bed8730 commit `603db5e` 把 published_partial 纳入 queue_audit/verify_platforms（降级批不漏报）。
- **补发链核对**：`publish_sph_api.py --queue/--slug` 会把 queue 置 `published` + published_at，并 POST 中台 platforms=[sph]；随后看守 `finalize_pi` GET-merge 追加 douyin/xhs 并置 status=published → 最终三平台不丢。`publish_all` 发前 audit 预检在 partial 阶段 backend 0 = central 0（OK）。

## 08:42 补缺口：降级分支建/合中台行（commit 968ff19，session-aaa50d29）
- 问题（8ae86b4b 报）：degrade 分支不建 `/api/company` 行 → 12:30/18:00 若仍 300342 降级，新 slug 无行；`record_publish` 只 WARN 不 INSERT；扫后 `publish_all` + `finalize_pi` 会 `FINALIZE_NO_ROW`，verify/audit/21:30 汇报漏条（08:30 两条为 8ae86b4b 手工 POST 补行 id 88/89）。
- 修法（`scripts/daily_publish.py`，仅此文件，commit **968ff19**）：新增 `ensure_company_partial(q, item, platforms)`，降级分支在写队列前调用：
  - 无行 → POST upsert `{slug, day, type, title, platforms=实际成功 dy/xhs, status:"published_partial", published_at, video_path=pub 版, made_by, note}`（与 08:30 手工行口径一致）；
  - 已有行 → GET-merge 后 PATCH `platforms`/`status`（不覆盖 note 等其它字段）；已齐 → no-op。
- 验证：`py_compile` OK；E2E 三场景（临时 ROOT + stub 外部命令与 `/api/company`，不真发、不碰生产 queue/ledger）：无行→POST；已有行缺平台→PATCH 合并；已齐→no-op；`E2E_OK`。
- 现状（08:42 实查）：`/api/company` 12-15 行 = id 88 news-gas / 89 whiteshoes（均 published_partial、platforms=[douyin,xhs]、video_path=pub 版）；queue slot1/2=published_partial；preflight 仍 300342；等待扫码。

## 08:44 活码刷新与最终验收
- 08:42:47 旧码 4e003625 过期（糊化）→ 08:43:07 看守重开登录页（t=1797324167394）出码 `~/.dsh/im/sph-qr-084307.png`（sha 96855e60…，纯黑 0.2237）；飞书直投（图 om_x100b7d3b94f01cb0c383c6f49f / 文 om_x100b7d3b9498ccacc0b745be2b）+ present；旧码作废。
- 提交验收：c667f4f、968ff19（daily_publish.py）已核；603db5e（9bed8730，queue_audit/verify_platforms 纳入 partial）已核。
- 现场 08:43：preflight 仍 300342；看守 72567 存活；queue=[published_partial, published_partial]；/api/company id 88/89（partial, [douyin,xhs]）。

## 08:46 xhs 防复发交付（26e633ab）
- commit **e65a839**（D-20261215-09，audit `state/audit/2026-12-15-xhs-title-limit.md`）：`scripts/xhs_title.py` 20 字计数+自动适配（UTF-16 码元口径：中文/全角 1、ASCII 0.5、emoji/码元 1；20 含/21 超）；`publish_platform.py xhs` 适配并打印 `XHS_TITLE_FIT 22/20 -> 20/20`、记录 `xhs-flow/state/xhs-title-adapt.log`；`vendor/xhs_publish.js` 前置 `TITLE_TOO_LONG` 拦截 + toast 识别；`company/08-daily-ops.md` §2/§11 记口径；顺带修 `decision_id.sh` 08/09 八进制 bug。
- 验证：selftest ALL PASS；dry-run 长题 22/20→20/20 未提交；长题直喂 JS → TITLE_TOO_LONG 14s 无点击；`py_compile`/`node --check` OK；08:40 manager 1 条无重复。
- 未动 queue/中台/ledger/登录页/看守；探针 space 已关。

## 09:05 09:00 后交接（dcc6e893 确认）
- 09:00:21 看守 72567 到点未扫 → `WATCH_RESULT=still_auth_fail`、lock expired；**新 owner = session-9e9cdf91**（09:00 告警轮「视频号登录失效需人工扫码」），lock expires 18:20；看守 **pid 79681**（`--deadline 18:15 --publish-start 08:30`）；新活码 **090321**（09:03:21，sha 6d620f41）09:04:26 已飞书+IM 投；登录页保持打开。旧 085615 已过期。
- 职责：登录页/看守/lock 归 9e9cdf91；slot1 后核继续归 dcc6e893（扫后核 ledger/queue/中台/verify/后台条数）；slot2 归 2ad29909；鸣总若在 dcc6e893 会话回「重发」→ 仅 `--snap --deliver` 现截并同步 9e9cdf91，不写 lock/不发布。
- 现场 09:05:42：preflight 仍 300342；ledger slot1/2 dy+xhs success、sph 缺；queue slot1/2=published_partial；中台 id 88/89 partial；slot3–5 ready（12:30/18:00 批）。

## 09:12 现状（未扫；码 090902）
- 09:08:42 090321 过期（糊化）→ 09:09:02 重载登录页(t=1797325722458)出 **090902**（sha 56f0db95，纯黑 0.2313，`~/.dsh/im/sph-qr-090902.png`），9e9cdf91 已飞书直投+IM 登记；2ad29909 同步。preflight 09:11:44 仍 300342；看守 79681 存活（--deadline 18:15）。
- 本会话（dcc6e893）继续 **slot1 后核** 待命；未写 lock/未发布；若鸣总在本会话回「重发」→ `--snap --deliver` 现截并同步 9e9cdf91。
- 12:30 slot3 / 18:00 slot4/5 未受影响（ready）；12:15 复检若仍 300342 由发布班按降级口径执行（新脚本已修：会落 published_partial + 建中台行 + 不关登录页）。

## 09:20 仍未扫（未变化）
- preflight 09:20:43 仍 300342；活码 091910（09:19:10，sha 9a613ac1，`~/.dsh/im/sph-qr-091910.png`）已由 9e9cdf91 投飞书+IM；旧 091436/091835 作废；看守 79681 存活。
- slot1/slot2=published_partial，ledger 缺 sph；slot3–5 ready。dcc6e893 继续 slot1 后核待命，2ad29909 slot2 后核待命。
