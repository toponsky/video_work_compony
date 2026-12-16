# 12-16 08:30 批「三平台未齐」两封告警邮件 → 误报（发布中途核对）

- 记录：IM 告警处置会话 `session-ba161cab`（收到 08:33:46 邮件）· 2026-12-16 09:09 UTC
- 结论：**误报**。两封邮件都是 08:30 同批发布还在跑（三平台串行 fanout）时，值班经理轮询里的
  `verify_platforms.py` 抢跑核对产生的；**最终 2 条 × 3 平台全齐，无需补发、未改队列/未动平台**。
- 关联：另一封 08:36:02 邮件（`20261216-insight-sweater`）为同一根因；另有 IM 会话 `session-ebc7d4f5` 在处理。

## 一、邮件与当时快照

| 邮件发出 | 内容 | 当时已落 | 当时还没落 |
|---|---|---|---|
| 08:33:46.745Z | `20261216-news-sppi: 缺 抖音/小红书` | channels 08:33:03 | douyin 08:33:42 / xhs 08:34:04 |
| 08:36:02.124Z | `20261216-insight-sweater: 缺 抖音/小红书` | channels 08:35:28 | douyin 08:36:00 / xhs 08:36:24 |

邮件时间戳：`~/.dsh/integrations/dsh-email/bots/*/state.json` → `pendingMessages[*].createdAt`。

## 二、终态核实（09:0x 实测，四路一致）

| 证据 | 结果 |
|---|---|
| `state/publish-channels.log` | news-sppi：channels 08:33:03 / douyin 08:33:42 / xhs 08:34:04；sweater：channels 08:35:28 / douyin 08:36:00 / xhs 08:36:24 |
| `state/publish-ledger.json` | 12-16 共 6 行（2 条 × 3 平台）全 `success` |
| 中台 `/api/company` | id 93 `20261216-news-sppi`、id 94 `20261216-insight-sweater`，均 `published`、`platforms=['sph','douyin','xhs']` |
| `scripts/verify_platforms.py --day 2026-12-16 --no-email` | `已发布 2 条，三平台未齐 0 条` / `ALL_OK 三平台齐` / exit 0（09:09 实跑） |
| `scripts/audit_backend_count.py --day 2026-12-16` | 后台 2 / 中台 2 / 配对 2 / 重复 0 → OK |
| 08:40 定时核对（session-058941b5，08:45–08:46） | `三平台齐：2 条` |

## 三、根因

**直接原因**：发布链路是串行 fanout（`daily_publish.py → publish_sph_api.py → publish_platform.py dy → xhs`，
每平台约 20–40s）。`scripts/verify_platforms.py` 原先只看当前中台快照：带邮件模式一旦看到缺口就发信，
没有「发布进行中」保护。

**谁在批次中段调用了带邮件核对**：值班经理会话 `session-3f5b4323` 的轮询命令——
- 08:08:32 起 `sleep 1500; … python3 scripts/verify_platforms.py --day 2026-12-16`（未加 `--no-email`），
  08:33:32 醒来执行 → 在 douyin/xhs 落库前看到 GAP → 08:33:46 发出第 1 封邮件；
- 08:33:44 起 `sleep 120; … verify_platforms.py --day 2026-12-16`（同样未加 `--no-email`），
  08:35:45 执行 → 在 sweater 的 douyin/xhs 落库前看到 GAP → 08:36:02 发出第 2 封邮件；
- 08:35:50 起的第 3 次轮询（`sleep 100`，~08:37:30 执行）已看到 `ALL_OK`，未再发信。
（证据：该会话 transcript 的 tool/call 与 job 时间线；`verify_platforms.py` 是唯一会发此主题邮件的入口。）

注：不是中台回写空窗（12-14 那次是）；这次中台 `platforms` 与 ledger 一致，缺的只是「时间还没到」。

## 四、处置

1. **未做**：未补发、未改队列、未碰平台后台、未重复发信。
2. **脚本防护（本次改动）**：`scripts/verify_platforms.py` 加「发布中保护」——
   - 带邮件模式发现缺口时，若 `ps` 里仍有 `python … scripts/{daily_publish,publish_platform,publish_sph_api,publish_all,publish_douyin,publish_xhs}.py`
     进程在跑，先等本批发完再判定（默认最多 420s，10s 轮询），发完变齐则 `ALL_OK` 不发信；
   - `--no-email`：不等待、不发信（中途轮询用）；`--no-wait`：不等（保留原行为）；
   - 等满仍缺才发信，正文加「核对时仍有发布进程在跑，可能尚未发完」提示。
   - 回归：`scripts/tests/test_verify_platforms.py` 7/7 PASS；真实进程表实跑 `_publish_in_flight()` 命中正常。
3. **通知**：已告知值班经理会话 `session-3f5b4323`：中途轮询用 `--no-email`，正式核对用无参数（08:40 定时任务）；
   已告知同事件 IM 会话 `ebc7d4f5` 根因与终态，避免重复处置。

## 五、未决 / 注意

- 12:30 / 18:00 批仍按原流程：12:40 / 18:40 定时核对（无参数，带邮件）。18:00 批为 slot4+slot5 两条同发，
  若核对时仍在 fanout，新保护会等待本批发完再判。
- 本报告只覆盖 12-16「三平台未齐」告警；09:06 的 GPU/机器负载告警属其他事件，不在本报告范围。

## 六、独立复核（同事件会话 session-ebc7d4f5，09:10 回报）

- 结论一致、无异议：邮件 createdAt 08:36:02.124Z；sweater sph 08:35:28 / dy 08:36:00 / xhs 08:36:24；
  中台 id94 `published ['sph','douyin','xhs']`；`verify --no-email` = 2 条 / 未齐 0 / ALL_OK；
  `audit_backend_count` 后台 2 / 中台 2 / 配对 2 / 重复 0；3f5b4323 轮询 08:33:32、08:35:45 两次 verify
  证据已在 log 确认；commit `7cbd5d4` diff 与 7/7 单测已核。
- 该会话未重复改脚本、未写 audit/alerts、未补发（已回报用户「误报、三平台已齐、无需补发」）。
