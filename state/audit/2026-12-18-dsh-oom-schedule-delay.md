# DSH 宿主机 OOM → 整夜调度延迟（D-20261218-01⑤ / D-20261218-03，owner=IT）

## 结论（根因链，非睡眠/非单会话）
1. **DSH web（node 25.5.0）堆上限只有 2.35GB**（8GB Mac 的默认值：`v8.getHeapStatistics().heap_size_limit`=2.35GB）→ **12-17 21:38:59 堆 OOM 崩溃**
   - 证据：`~/Library/Logs/DiagnosticReports/Retired/node-2026-12-17-213859.ips` 为**首条崩溃**（SIGABRT/Abort trap: 6），此前 21:30:35 最后一次准点投递、21:40 起无投递
   - `~/dsh-gateway/web-3080.log`：`FATAL ERROR: Ineffective mark-compacts near heap limit / Reached heap limit ... JavaScript heap out of memory` + `line 42: <pid> Abort trap: 6`
2. **崩溃后 launchd KeepAlive 反复拉起，但 node 加载依赖失败**：`dyld: Library not loaded: /usr/local/opt/llhttp/lib/libllhttp.9.3.dylib`
   - 原因：**brew 在 12-17 20:32 把 llhttp 9.3.0→9.5.0**（`/usr/local/opt/llhttp -> Cellar/llhttp/9.5.0`，`~/Library/Logs/Homebrew/llhttp` 12-17 20:32），而 node 25.5.0（bottle，`otool -L` 显示）仍链 `libllhttp.9.3.dylib` → 旧 dylib 路径消失
   - 结果：21:39:00 起每 1–2 分钟一次 abort，**Retired 里 32 条 node 崩溃报告（12-17 21:38:59 → 12-18 07:28）**；期间无人知道（KeepAlive 重启无告警、restart.log 无记录）
3. **12-18 07:08 有人补了兼容软链**（`/usr/local/Cellar/llhttp/9.5.0/lib/libllhttp.9.3.dylib -> libllhttp.9.5.0.dylib`，mtime 07:08）→ 07:08:31 start-dsh 首次起来 → **积压的 31 条 occurrence 在 07:09:14–07:10:47 全部补投**（`~/.dsh/storages/schedule.json` lastDelivery；延迟 60–570min）
4. **07:34:17 又 OOM 一次**（`node-2026-12-18-073417.ips` 37KB 堆栈）→ 07:34:15 起 pid 32781，当前运行（etime ~1h25m，RSS ~2.08GB）
5. 非机器睡眠：`sysctl kern.boottime`=12-16 18:05（up 1d13h）；heartbeat 整夜 44–60 条/小时；`pmset` 有记录

## 影响范围
- 12-17 21:40 之后到 12-18 07:09 之间的所有 schedule（31 条）延迟到 07:09–07:10 补投：12h 判点（RPPI/wrapfilm/c23/c24/YouTube pilot01-03）、21:50 补采、21:55 核对、22:00 复盘、22:30 建队、23:00 备份、23:10/05:00/05:10 GPU 打点、23:30 生产、23:55 LinSeek 日终、23:58/00:02 LinSeek 快照、00:05 对账、05:00 采集、05:20 粉丝、05:25 核对、05:40 例会、06:10 快照等
- **今日准点**：08:00 自检 08:00:01、08:30 发布 08:30:00 已准点投递；无积压（最近 lastDelivery=07:15）；10:15 All Hands / 12:30 / 18:00 任务都在（当前 DSH pid 32781 07:34 起稳定）
- LinSeek 23:55/00:05 也被延迟到 07:10:35/07:10:47：**结果已出**——12-17 linseek_image 5.76 足额（706+652）；`state/linseek-daily.csv` 已写 12-18 行 $0.0000；12-18 首日 0 张；00:05 对账 12-17 无差（见 07:10 后 session）
- 补投语义：**全部补投（不跳过）**——31 条按到达顺序在 2 分钟内一起投出；对时间敏感任务（12h 判点/日报）会造成「晚 4–9 小时的假新鲜」；幂等靠各任务自己（如 LinSeek sync 幂等键、日报是只读）

## 修复（已落地）
1. **堆上限**：`~/dsh-gateway/scripts/start-dsh.sh`（备份 `.bak-20261218`）→ `node --max-old-space-size=4096`（2.35→4GB；8GB 机留余量）
2. **重启留痕**：start-dsh.sh 起/停各写 `~/.dsh/restart.log`（时间+rc+pid）；之前自 12-13 后无记录
3. **依赖固定**：`brew pin llhttp node`（已 pin，防再次被 brew upgrade 换掉）；兼容软链（07:08 补的）保留
4. **守护 + 告警**：`scripts/dsh_watch.py` + LaunchAgent `~/Library/LaunchAgents/ai.videostats.dsh-watch.plist`（**StartInterval=300，独立于 DSH 调度**）
   - 检测：DSH 不在/pid 变化/etime<10min（重启）→ urgent；RSS>3.2GB urgent / >2.6GB normal（OOM 前兆）；web-3080.log 新增 OOM/libllhttp/FATAL → urgent；最近 20 分钟内 ≥2 条 occurrence 延迟>10min（批量补投）→ normal
   - 日志 `state/audit/dsh-watch.log`、状态 `state/audit/dsh-watch-state.json`；去重 30min
   - 首次运行（--no-email）已捕获历史 876 行致命日志（作为证据），随后状态落盘；实测 08:53:54 起每 5 分钟打印 `pid/etime/rss`
5. 审计：本文件

## 未完成 / 风险（请裁）
- **新 heap 上限要下次启动才生效**：当前 pid 32781 仍是默认 2.35GB（RSS 2.08GB）。建议**低峰窗口受控重启一次**（`launchctl kickstart -k gui/$(id -u)/ai.dsh.web`，约 20s），建议 09:15–10:15 之间（All Hands 前）或 10:30 后；重启会短暂中断在跑会话（会话可恢复）
- **heap 增长原因未查**：20+ 会话常驻 + 大转录/日志；建议（a）每日低峰定点重启回收（如 04:30，需 CFO 同意）；（b）查是否有单会话/日志泄漏（可另开 2h 任务）
- **libllhttp 软链是权宜**：brew 已 pin 但若未来手工 upgrade node/llhttp 会再破；建议后续 `brew reinstall node` 对齐（低优先）
- **补投降噪**：建议时间敏感任务 prompt 加「交付比计划晚 >X 分钟就只写未核、不追跑假动作」；调度延迟告警我侧只做「批量补投」检测，逐条延迟告警按 CFO/开发部 09:30 方案
- 12-17 21:39–07:08 期间抓到的 32 条崩溃报告可留档；08:00/08:30 今天准点（见上）
