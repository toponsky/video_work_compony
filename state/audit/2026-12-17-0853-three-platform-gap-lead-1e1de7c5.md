# 2026-12-17 08:35「三平台未齐」告警处置 · 续篇（lead，本会话 session-1e1de7c5）

> 告警邮件：`Subject: 【视频翻拍公司】三平台未齐 2026-12-17`（08:35 入站）
> 条目：`20261213-insight-wrapfilm` 缺 视频号、`20261217-news-rppi` 缺 视频号（与 `state/audit/2026-12-17-0835-three-platform-gap.md`（session-480d3929）同一事件；本篇只补本会话独立核验与本轮活码续期，不重复其全文）。
> 本会话定位：**只读核验 + 留痕 + 现截活码交付**；未手动发布、未改队列/中台/ledger/看守/定时任务；未起新看守。

## 1. 本会话独立核验（08:46–08:53 实跑）

| 项 | 结果 |
|---|---|
| `python3 scripts/verify_platforms.py --day 2026-12-17 --no-email` | `PARTIAL 2 条`（wrapfilm / rppi）；`已发布 2 条，三平台未齐 2 条`；均 `缺 视频号`；**EXIT 2** —— 与邮件正文逐字一致 |
| `python3 scripts/preflight_sph.py`（08:49:46） | `ERROR 自检接口返回 300342` |
| `state/publish-ledger.json` | 12-17 仅 4 行 success：rppi douyin 08:31:22 / xhs 08:31:57；wrapfilm douyin 08:33:23 / xhs 08:33:59；**无 channels key → 视频号从未提交，补发属首发不是重复** |
| `GET /api/company` | id **97** `20261217-news-rppi`、id **98** `20261213-insight-wrapfilm`，均 `published_partial`、platforms `[douyin,xhs]` |
| `content/queue/2026-12-17.json` | slot1/slot2 均 `published_partial`；slot3 c23（12:30）、slot4 c24（18:00）ready；slot5 deferred |
| `publish_all.py --slot 1/2 --platforms sph --day 2026-12-17 --check-only`（08:46:51） | 两槽均 **GATE PASS OK**（补发就绪，未开浏览器） |
| 看守 / 锁 | pid **93944** 存活（06:55:45 起；deadline 09:00 / publish-start 08:30）；`state/locks/sph-login-owner.lock` owner=协调员 `bc3e0bf7`，expires 09:00 |

**结论**：告警属实且为预期告警——根因是同一场视频号登录失效 **300342**（12-16 19:17 起），08:15 硬线未恢复 → 08:30 批按降级 dy+xhs 发完；抖音/小红书已成功、视频号未提交；扫码恢复后补 sph 即可闭环，不重发 dy/xhs。

## 2. 本轮活码续期（本会话唯一写动作）

- 08:47:24 只读复核 084524（QR_SRC `051HcVuK2dDu1w33`，sha `33bd34f6…`）仍 LIVE（mask=none）。
- **08:51:53 只读复核**：同一 QR_SRC 已 mask=`block` 160×160（过期），且 `content/sph-qr.png` 仍为 08:44:40、08:44–08:51 无人续码 → 有效码断档。
- 08:52:14 重载登录页 → 08:52:23 新活码：**QR_SRC `connect/qrcode/031ZxlJq1wEmll2i`，`content/sph-qr.png` 71,019B，sha256 `6a6eda41b03f35afe8e4259a351f21229f35a18f99f6e23c76e8eabee51e327e`**；08:52:58 复核 mask=none LIVE；`read_image` 清晰。
- 交付：IM `~/.dsh/im/sph-qr-085223.png`（本回合 dsh_im_return_file 登记）；已写 `state/locks/sph-login-owner.lock`、`state/login-health.log`；并 `session_send` 通知 `1a8f18c9`（统一补 slot1+slot2）、`91f9b688`（slot1 补发）、`395cfdb1`（在盯轮）：**以 085223 为准，084524 及更早作废，请勿并发重载**。
- 有效期约 5 分钟（至 ~08:57:20）；过期回「重发」。

## 3. 扫后闭环（owner 链；详细清单见 08:35 篇 §5）

1. 看守 93944 应自动 `publish_all --slot 1/2 --platforms sph --day 2026-12-17` + finalize；若 09:00 前漏补，由 `1a8f18c9` / `91f9b688` 手动（先查 ledger / 中台防重，不重发 dy/xhs）。
2. 核 ledger 新增两条 `channels=success`（含 clipKey）；`GET /api/company` 两行 `published` + `platforms=['sph','douyin','xhs']`（merge 不覆盖）。
3. `verify_platforms --day 2026-12-17` 期望 `ALL_OK` / exit 0；`audit_backend_count --day 2026-12-17` 重跑（08:35 为 BACKEND_UNAVAILABLE）。
4. `state/sph-missing.md` 两行移入「已补」；queue slot1/2 → `published`。
5. 12:30 c23 / 18:00 c24：若届时未恢复，按同法降级 → 第 3/4 条 partial；12:40/18:40 `verify_platforms` 会再报。

## 4. 边界

- 本会话未手动发布、未改队列/中台/ledger/脚本/看守/定时任务；只跑只读核验、续出活码 1 次（当时有效码已断档）、写本文件 + lock/login-health 留痕、IM 交付与并发通知。
- 证据：`logs/preflight-2026-12-17-0815.log`、`logs/publish-20261217-0830-slots12.log`、`state/publish-ledger.json`、`state/audit/2026-12-17-0830-degrade-postcheck.md`、`state/incidents/2026-12-17-sph-outage-13h.md`、`state/sph-missing.md`。
