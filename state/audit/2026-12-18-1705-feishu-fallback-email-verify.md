# 邮件《!! 飞书通道失效》/《10:45 重启后核对异常》独立复核（2026-12-18 17:05）

> 本会话：lead（session-b5e2f0a0，email 轮，14:02:38 创建，cwd `~/.dsh/im`）。
> 触发邮件：`【视频翻拍公司】!! 飞书通道失效`，正文「IM 投递 3 个目标；DSH age=14s，启动窗口内重试上限 120s；bot-not-connected 可延至 60s；3 目标第 1 次失败：连接失败 [Errno 61] Connection refused（可重试）」；标题 `10:45 重启后核对异常`。
> 只读核验 + 一次飞书直投收口；**未重启 DSH、未改配置/脚本/队列、未发布**。根因与修复已有 4 份审计，本文件只记本会话独立验证到的事实与当前状态。

## 1. 结论

1. **不是飞书故障，这是一封延迟回放的兜底邮件**：10:50:14–13:03:04 一次性重启脚本被 `launchctl submit` 保活重跑，每 ~10s `kickstart -k`（共 793 次），DSH 始终起不来；`notify_im.py` 对 3 目标（含 2 个邮箱目标）在「启动窗口 120s」内重试仍全部 `Connection refused` → `alert.py` 补发兜底邮件 → 邮件通道再把每封告警当用户来信新建 DSH 会话。本会话即 14:02 这批重复会话之一（同主题约 138 个重复会话，见 `2026-12-18-email-alert-session-storm.md`）。
2. **飞书通道当前正常**：16:46 本会话直投飞书目标 `tgt_c61839c36c32e771` → `HTTP 200 {"sent":true}`（2.65s）；`dsh-watchd.out` 17:07 起恢复 `IM=ok MAIL=fail`。
3. **真正仍在失败的只有直发 SMTP 告警邮件**：Gmail 日发送额度耗尽（`550 5.4.5 Daily user sending limit exceeded`，15:32 实测），`notify_email.py` 发出的主告警/兜底邮件失败；dsh-im 的 3 目标投递（飞书 + 2 邮箱目标）17:07 已 `IM=ok`。因此 14:51–16:37 的 `IM=fail` 是混合故障（DSH 高负载下飞书 token 接口 15s 超时 + 邮件目标因额度失败导致「任一目标失败=IM fail」），**不能据此判定飞书坏**。
4. **网络层排查（shell 实测，排除外网断）**：`POST open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal` → HTTP 200（invalid param）0.94s；`api.deepseek.com/models` → HTTP 401 0.30s；`smtp.gmail.com:465` TCP 可达。即出网正常，插件 15s 超时源于 DSH 高负载（RSS 3.3–4.05GB / heap 4096 / CPU 105–145%）。
5. **`10:45 重启后核对异常` 已由新核对脚本判 OK**：15:39:59 `scripts/dsh_postrestart_check.py` 输出：new pid=87118（单实例）、heap=`--max-old-space-size=4096`、restart.log 近 10 分钟 start 次数=0、看守=EXPIRED_OK、schedule.future=54。旧 POSTRESTART_EXECUTOR 于 13:02:58 停止，launchd 中已无 `restart-1045`/`postrestart-1045` job。

## 2. 已核实恢复/修复项

- `~/.dsh/restart.log` 末 3 行：12:59:15 start / 13:00:21 exit rc=1（cwd=`~/dsh-gateway` 触发 DSH_TOKEN in `.env`）/ 13:03:15 start；之后无新 start。
- 当前 DSH：**pid 87118 单实例**，13:03:15 起，etime 4h08m（17:11），`--max-old-space-size=4096`。
- **`.env` 陷阱已修**：`~/dsh-gateway/.env` 已不存在，token 改放 `caddy.env`（16:16 核实）；`docker-compose.yml` 用 `env_file: ./caddy.env`（15:17 改）；`docker inspect dsh-caddy` env 有 DSH_TOKEN；`start-dsh.sh` 15:18 改为写 `caddy.env`。
- `/tmp/dsh-restart-1045.sh` 已加过期 guard；15:21 实测 `REFUSE: target 10:47:40 passed 273min ago`。
- 告警回路修复（其他会话落盘，本会话复核脚本现状）：`notify_email.py` 加 `Auto-Submitted: auto-generated` + `X-Auto-Response-Suppress: All`（15:14）；`alert.py` 加同类去重、DSH 不可达不补发兜底、兜底 10min 冷却（15:32）；`dsh_watch.py` 加重启风暴检测（15:26）；`dsh_postrestart_check.py` 新增（15:39）。`/tmp/t_alert.out` 6/6 PASS。
- 发布侧：12:30 slot3 `20261216-c27-dogtable-3shot` 已于 15:48:15 published；18:00 档任务在表；视频号 13:41 已恢复（新看守 5512）。

## 3. 仍开放的风险（交给 IT/CFO/值班）

1. **OOM 风险**：17:07–17:11 实测 RSS **3.69–3.73GB**（>3.2GB urgent 线；heap 4096MB），etime 4h+，load ~6。16:08 urgent 告警因 IM/MAIL 双失败未送达（仅留档）。建议 18:00 前若持续 >3.5GB，由**唯一执行人**直接 `launchctl kickstart -k gui/502/ai.dsh.web` 一次（**严禁 `launchctl submit`**；submit=保活重跑）；重启前按 `restart-inflight-checklist.md` 查在飞，重启后立即恢复 `ai.videofanpai.sph-login-recover` 看守并核 18:00 档。本会话未执行重启。
2. **旧告警邮件回放**：`~/.dsh/integrations/dsh-email/bots/email_20ddfbb0946a15d2d0b69a54/state.json` 16:30 实测 `pendingMessages=37`、`deferred=118`、`sessions=517`；仍可能继续逐封新建会话。建议清空/跳过该批旧告警邮件，或在邮件入站侧加「主题以 `【视频翻拍公司】` 开头 + 发件人为本机 bot」硬护栏（Auto-Submitted 只对修复后新发邮件生效）。
3. **Gmail 日额度**：今日告警邮件/兜底邮件不可用（`MAIL=fail`），明天额度恢复后按 `2026-12-18-email-alert-session-storm.md` §5 做一次端到端验证（发测试信 → 0 新会话）。
4. **`notify_im.py` 未按目标分类**：任一邮箱目标失败即整条 `IM=fail`，会把「邮件额度耗尽」误报成「飞书失效」；建议返回每目标明细并单独标注飞书目标状态。
5. 长期：告警去重/限频、专用发信账号或额度、受控重启固定单一执行会话并带 session id。

## 4. 本会话动作

- 只读核验（DSH 进程/日志/配置/邮件状态/网络探测），**未重启、未改脚本/配置/队列**。
- 16:46 直投飞书目标 `tgt_c61839c36c32e771` 一条收口说明 → `HTTP 200 {"sent":true}`（2.65s，兼作飞书通道实时验证）。
- 追加 `state/alerts.log` 收口行；写本文件。

done: 新增本审计；alerts.log 追加收口行；16:46 飞书直投收口 1 条（200 sent:true）。未重启/未改配置。
open: DSH RSS 3.7GB 待受控重启（IT/CFO 定）；旧告警邮件 pending 37/deferred 118 待清；Gmail 日额度今日耗尽；notify_im 未按目标分类。
next: IT/CFO 指定唯一执行人，18:00 前评估直接 `launchctl kickstart -k gui/502/ai.dsh.web`（勿 submit）并立即恢复看守；清理/跳过旧告警邮件 pending；明日复测邮件回路。

## 5. 17:30 补记

- DSH pid 87118 仍单实例运行（etime 4h27m），RSS **3.89GB**（17:17 峰值 3.93GB）；17:10 `DSH web 内存逼近上限` urgent 告警已 `IM=ok` 送达（`MAIL=fail`，仅 SMTP 额度问题）；17:07 起 `dsh-watchd.out` 稳定 `IM=ok MAIL=fail`。
- 18:00 发布档在 30 分钟内；若 RSS 继续冲 4GB 会 OOM 硬崩。重启决策仍归 IT/CFO 唯一执行人；本会话不执行。
