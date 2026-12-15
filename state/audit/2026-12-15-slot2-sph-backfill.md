# 2026-12-15 slot2 `20261215-insight-whiteshoes` 视频号补发跟进（session-2ad29909，08:39）

> 触发：08:34 告警邮件《【缺视频号】20261215-insight-whiteshoes 已降级发 dy+xhs》→ 本会话「视频号失效，需补发平台」。
> 关联：`state/audit/2026-12-15-0830-degrade-and-backfill.md`（dcc6e893 现场记录）、`state/locks/sph-login-owner.lock`、`state/sph-login-recover.log`。

## 事实（08:38–08:39 实查）
- 视频号登录：preflight 08:38:25 / 08:39:09 均 `ERROR 自检接口返回 300342`（仍失效）。
- slot2：`20261215-insight-whiteshoes` × 抖音 success 08:34:25、小红书 success 08:34:48（ledger 实核）；视频号缺；queue status=`published_partial`（08:37:48 dcc6e893 回填）。
- 队列现状：slot1 / slot2 均 `published_partial`；slot1 xhs 经 26e633ab 重试 08:37:58 success（dy+xhs 已齐，缺 sph）。
- 登录页：`sph-login-qr` id 996 保持打开；活码 08:36:30（sha 4e003625…，页面 t=1797323771192）；唯一看守 pid 72567（08:37:41 起，--deadline 09:00 --publish-start 08:30）；lock 08:38:30 takeover_by=dcc6e893。
- 本会话动作：08:38:50 `--snap --deliver` 现截**同码**（未重载、未废码）→ `~/.dsh/im/sph-qr-083850.png`（纯黑自检通过 + 图目视清晰），`dsh_im_return_file` 登记投递本 IM；未另起看守、未重开登录页、未手动 publish_all。

## 扫后补发口径（唯一 owner + 防双发）
1. 首选：唯一看守 pid 72567 检测登录恢复 → 自动 `publish_all --slot 1 --platforms sph`、`--slot 2 --platforms sph` + `finalize_pi`（GET-merge platforms）。
2. 本会话只读核验：`preflight_sph.py` OK → ledger `20261215-insight-whiteshoes|2026-12-15|channels` success → queue slot2 `published` → 中台 `platforms=[sph,douyin,xhs]` → `verify_platforms.py --day 2026-12-15` → `audit_backend_count.py --day 2026-12-15`（后台条数 = 应发数、无同片重复）。
3. 仅当看守退出/未自动补发且 ledger 无 success 时，由本会话执行 `publish_all --slot 2 --platforms sph`（先查 ledger/后台同标题；不重复发；补后 GET-merge 中台）。
4. 09:00 前未扫 → 看守退出；鸣总回「重发」时由本会话 `--snap --deliver` 出新码并接手补发。

## open
- 等鸣总扫码（QR 08:36:30 起有效；过期回「重发」）。
- 扫后按上述 2 逐项核验并回填本文件。

## 08:43 更新（活码刷新）
- 08:42:47 旧码（08:36:30/083850）过期糊化；dcc6e893 以 `--snap` 过期自愈重载登录页（t=1797324167394），08:43:07 出新活码 `content/sph-qr.png` = `~/.dsh/im/sph-qr-084307.png`（sha 96855e60…，纯黑自检通过、未过期）。
- 本会话 08:43 `dsh_im_return_file` 登记投递 **084307**；并注明此前登记的 083850 已作废，以 084307 为准。
- preflight 08:43:04 仍 `ERROR 300342`；唯一看守 pid 72567 存活（--deadline 09:00 --publish-start 08:30）；slot2 仍 `published_partial`（dy 08:34:25 / xhs 08:34:48 success；sph 缺）。
- 协同确认：登录页 owner=dcc6e893；看守=72567（d4b37e77 起）；slot2 补发跟进=本会话；aaa50d29 已修 daily_publish 两处根因（commit c667f4f），不参与发布；26e633ab 已补 slot1 xhs（08:37:58 success）。

## 09:00–09:06 交接（看守到点未扫；9e9cdf91 接续）
- 09:00:21 原看守 72567 到点未扫（WATCH_RESULT=still_auth_fail），lock expired；登录页保持打开。
- 09:02:59 session-9e9cdf91（09:00 告警轮「视频号登录失效需人工扫码」）接续：lock owner=9e9cdf91、expires 18:20；看守 pid 79681（09:03:25 起，09:07 续窗为 `--deadline 2026-12-15T18:15 --publish-start 08:30`）；09:03:00 过期自愈重载登录页（t=1797325380620）→ 09:03:21 新活码 `~/.dsh/im/sph-qr-090321.png`（sha 6d620f41…），09:04:26 已投飞书+IM；旧 085615 作废。
- 09:05:44 本会话实核：preflight 仍 `ERROR 300342`；唯一看守 79681 存活；slot1/slot2 仍 `published_partial`（dy+xhs success、sph 缺）；queue published_at 已由 dcc6e893 修正为 08:31:55 / 08:34:25。
- 09:06:09 本会话 `--snap --deliver` 现截**未重载**，与 090321 同码（sha 6d620f41…）→ `~/.dsh/im/sph-qr-090611.png`（纯黑自检+目视通过）。本 turn 由 session_send 唤醒、无 IM consumer，`dsh_im_return_file` 不可用（未登记）；同码已由 9e9cdf91 投递，本会话不重复投飞书。
- 分工：登录页/看守 owner=9e9cdf91；扫后看守自动 `publish_all --slot 1/2 --platforms sph` + finalize；本会话只读后核 slot2；鸣总在本会话回「重发」→ 我 `--snap --deliver` 并同步 9e9cdf91；在 9e9cdf91 会话回则其处理。
- 待办：等鸣总扫码（090321 约 09:08 过期；过期回「重发」）。

## 09:09 码更新（090321 → 090902）
- 09:08:42 090321 过期糊化；09:09:02 9e9cdf91 重载登录页（t=1797325722458）→ 新活码 **090902**（sha 56f0db95…，纯黑 0.2313 自检+目视）→ `~/.dsh/im/sph-qr-090902.png`，已飞书直投（图 om_x100b7d24755a4c90c364057092 / 文 om_x100b7d24757e6ca4c0863d3102）+ IM 登记。
- **090321 / 090611 / 090726 作废**（含本会话 09:06 现截的 090611）。
- 本会话 09:09:29 实核：`content/sph-qr.png` = `~/.dsh/im/sph-qr-090902.png`（sha 56f0db95…）、未过期；preflight 仍 300342；唯一看守 79681 存活；slot1/slot2 仍 `published_partial`（dy+xhs success、sph 缺）。
- 口径不变：扫后看守 79681 自动 `publish_all --slot 1/2 --platforms sph` + finalize；本会话只读后核 slot2；鸣总回「重发」→ 本会话 `--snap --deliver` 并同步 9e9cdf91。

## 09:14–09:20 码轮换（091436 → 091910）
- 09:14:15 090902 过期 → beaaae36（09:06 三平台未齐告警轮）自愈重载（t=1797326056945）→ 09:14:36 活码 091436（sha1 f0571038 / sha256 19777c1d；09:15 投飞书+IM）；09:15:26 owner 9e9cdf91 复核 LIVE 并写 lock。
- 09:18:50 091436 临近 5 分钟到期 → beaaae36 `--snap --fresh --deliver` 重载（t=1797326330596）→ 09:19:10 新活码 **091910**（sha256 9a613ac1…）→ `~/.dsh/im/sph-qr-091910.png`，09:20 飞书直投 + IM 投递 + 同步 owner 9e9cdf91；**091436 / 091835 作废**。
- 本会话 09:19:5x 实核：`content/sph-qr.png` = `~/.dsh/im/sph-qr-091910.png`（sha256 9a613ac1…）、未过期；preflight 09:19:17 仍 `ERROR 300342`；唯一看守 79681 存活；slot1/slot2 仍 `published_partial`（dy+xhs success、sph 缺；中台 id 88/89 platforms=[douyin,xhs]）。
- 09:10–09:19 本会话两次轮询（合计 ~6 分钟）均未扫到登录恢复；未重开页、未 --fresh、未发布。
- dcc6e893 09:05 交接确认：slot1 后核归 dcc6e893、slot2 后核归本会话；登录页/看守 owner=9e9cdf91；12:30/18:00 批由 12:15 复检+发布班负责。

## 09:25–09:33 码 092548 与轮询
- 09:25:28 091910 过期糊化 → owner 9e9cdf91 09:25:48 重载（t=1797326728828）→ 活码 **092548**（sha256 caec59ef3aca0d32…，纯黑 0.2241）→ `~/.dsh/im/sph-qr-092548.png`；已飞书直投 + present + lock 更新（qr_served_at=09:25:48）。091910/091835/091436/090902 及更早作废。
- 本会话 09:27:11–09:33:08 轮询（约 6 分钟，8 次 preflight）：持续 `ERROR 300342`，**未扫到登录恢复**；092548 在 09:33:08 qr_expired 仍判未过期（页面 t=1797326728828）。唯一看守 79681 存活；slot1/slot2 仍 `published_partial`（slot2 dy 08:34:25 / xhs 08:34:48 success，sph 缺；中台 id 89 platforms=[douyin,xhs]）。
- 本会话未重开/未 --fresh/未另起看守/未发布；待扫码（过期则回「重发」，本会话现截并同步 owner）。

## 09:33–09:58 码轮换与 slot2 补发就绪基线
- 09:33–09:58 期间活码轮换：092548 → 094332（09:43:32）→ 095024（09:50:24）→ **095647**（09:56:47，sha256 21b102ee…，纯黑 0.2283，t=1797328587829；09:55 保活告警轮 session-71b231ff 重载+飞书直投+IM 登记+同步 owner 9e9cdf91）。更早全部作废。
- 09:58:15 本会话实核：`content/sph-qr.png` = `~/.dsh/im/sph-qr-095647.png`（sha256 21b102ee…）、未过期；preflight 仍 `ERROR 300342`；唯一看守 79681 存活（53m，deadline 18:15）；lock owner=9e9cdf91 expires 18:20；queue：slot1/2 `published_partial`、slot3–5 `ready`；ledger：slot1/slot2 dy+xhs success、sph 缺。
- **slot2 补发就绪基线（只读，09:58:31）**：
  - `publish_all.py --slot 2 --platforms sph --check-only` → **GATE PASS**（成片存在、qc 签核、evidence 过；未开浏览器）。
  - `verify_platforms.py --day 2026-12-15 --no-email` → `PARTIAL 2 条`：`20261215-insight-whiteshoes 缺 视频号`、`20261215-news-gas 缺 视频号`；其余平台齐。
  - slot2 无 `short` 字段，`title=白鞋洗完别暴晒`（7 字，`title[:16]` 兜底相同）；不改队列、避免并发写。
- 结论：扫码恢复后只需补 sph，不会触发抖音/小红书重发；本会话待扫后按口径后核。
