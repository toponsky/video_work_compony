# 「!! 飞书通道失效」复核（session-c3f5595d，2026-12-18 16:37）

> 触发：13:30:39 邮件轮创建本会话。邮件主题《【视频翻拍公司】!! 飞书通道失效》，正文：
> `发送失败：IM 投递 3 个目标；DSH age=15s，启动窗口内重试上限 120s；bot-not-connected 可延至 60s`；
> 3 个目标 `第1次失败: 连接失败: [Errno 61] Connection refused（可重试）`；标题「10:45 重启后核对异常」。
> 对应 `state/alerts.log` 13:02:58 最后一条 POSTRESTART_EXECUTOR 告警（DSH 被每 ~10s 一次的 kickstart 杀/重启，`3080` 不可达 → 3 目标全部连接被拒 → `alert.py` 走兜底邮件）。
> 关联（均已由其他会话落盘）：`2026-12-18-1045-restart-postmortem.md`、`2026-12-18-1045-postrestart-storm.md`、`2026-12-18-1555-alert-channel-verify.md`、`2026-12-18-1535-mail-im-alert-gap.md`。

## 1. 结论

1. **飞书通道未坏。** 13:02:58 的「飞书通道失效」是 DSH 重启风暴（`launchctl submit` 保活重跑一次性重启脚本，10:50:14–13:03:04 共 793 次 `kickstart -k`）期间 `3080` 端口不可达导致的 `Connection refused`，不是飞书 bot 断开。根因与收口见 `2026-12-18-1045-postrestart-storm.md`。
2. **本次只读复核（16:37）**：
   - 15:58 / 16:10 管理 RPC `dsh-im/feishu connection.status`：`state=connected`、`health=healthy`（「长连接运行正常」）、bot `connected=True`。
   - 16:10/16:12 直测 `POST https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal` → **HTTP 200 / 0.92s**。
   - 16:13 直投飞书目标 `tgt_c61839c36c32e771` → **`200 {"sent":true}`**：内容 = 15:37 未送达 urgent「DSH web 内存逼近上限」补投 + 通道状态 + 收口说明。
3. **当前通道的真实短板（与 15:35/15:55 两份审计一致）**：
   - **Gmail 日发送额度耗尽**：15:52 `notify_email.py` 直发返回 `550 5.4.5 Daily user sending limit exceeded`（ssl465 与 starttls587 均试）；SMTP 登录正常、仅发送被限。今日邮件告警风暴（含 96 封同题兜底）打满额度 → Gmail 重置前 `MAIL` 与兜底邮件不可用。2 个邮箱目标（`tgt_13268e761fe9ddf5` / `tgt_ddbd78837e1e50b2`）同样受 Gmail 限额影响。
   - **飞书投递时点性失败**：`web-3080.log` 可见 `open.feishu.cn/.../tenant_access_token/internal` `timeout of 15000ms exceeded`（AxiosError `ECONNABORTED`），对应 14:5x–15:37 的 IM 失败（含 13:39 slot2 的 `HTTP 502 delivery-failed`、15:07/15:37 的 `IM=fail`）。属高负载/出网抖动，非 bot 断连。
   - **`notify_im` 语义**：3 个目标全部 `sent:true` 才判成功；2 个邮箱目标 502 会把整条判 `IM=fail`，即使飞书目标已送达。故 14:51 后 `dsh_watchd.out` 的 `IM=fail` **不等于飞书失败**。
4. **15:37:20 urgent「DSH web 内存逼近上限」（RSS 3698MB）当时 IM/MAIL 双失败未送达**；16:13 已由本会话经飞书补投（见 §1.2），与 session-406d1483 16:06 的飞书状态说明并存（两条均 200，属重复提醒，非重复告警风暴）。
5. **内存现状**：16:36:54 实测 pid **87118**（etime 03:33，`--max-old-space-size=4096`），RSS **3715MB**（GC 摆动 2.5–3.8GB），16:34:38 曾回落到 2560MB；无 OOM、无重启；`launchctl list` 无 `ai.dsh.restart-1045` / `ai.dsh.postrestart-1045` / `test.*` 残留。是否受控重启用 `2026-12-18-1045-postrestart-storm.md` §6 的建议（CFO/IT 唯一执行人、直接 `kickstart -k gui/502/ai.dsh.web`，**禁止 `launchctl submit`**）。

## 2. 本次动作

- 只读核验 + 通道探针（connection.status、Feishu API、SMTP 登录/发送）与 1 条飞书补投/收口消息（16:13，`{"sent":true}`，仅飞书目标；未群发 3 目标）。
- **未重启 DSH、未改 `alert.py` / `notify_im.py` / `notify_email.py` / `start-dsh.sh` / `dsh_watch.py`、未改发布队列。**

done: 飞书 connected/healthy + API 200 复核；15:37 未送达 urgent 经飞书补投（16:13 `{"sent":true}`）；确认 Gmail 550 日限额与飞书 token 超时为当前两类失败原因；审计落盘。
open: Gmail 日额度（今日不可用，需换发件账号/中继或等重置）；`notify_im` 三目标全成功语义会把邮箱 502 误报成飞书失败（建议区分 per-target）；DSH RSS 3.7GB 高位，受控重启待 CFO/IT 定。
next: IT 核飞书出网/代理与 token 超时并清 dsh-email pending；CFO/IT 择机受控重启并核对 18:00 档与看守；明日 Gmail 额度恢复后复测告警链路。
