# 重启风暴 + 今晚防 OOM 一页（2026-12-18 18:15，开发部；与 IT 对齐稿）

## 一、10:45 重启风暴（事故，入周报 v1.3 流程账）
- 事实：`launchctl submit` 一次性 job 每 ~10s 复跑 → **793 次 kickstart（10:50–13:03）**；10:45 重启后 DSH 反复被杀/重起
- 后果：**12:30 档 13:02 才投递**；slot3 B3 迟发 **3h18m（15:48:15）**；**10 项调度延后（13:05 补投）**；期间 12h/判点/建队 prompt 均 LATE
- 终态：12-18 5/5 全 published（verify ALL_OK 5/0）；B3 虽迟发但三平台齐
- 根因：一次性 `launchctl submit` job + 无重启频率上限，被反复触发
- **立规（与 IT 合写）**：① **禁 `launchctl submit` 一次性 job**；只用 `launchctl kickstart` 或正式 LaunchAgent（有 KeepAlive/ThrottleInterval 的） ② **风暴检测**：同一 job 5min 内重启 >3 次 → 停 + urgent 告警（`dsh_watch` 已加判据，`013ca25`） ③ 重启/熔断操作必须带**冷却 + 计数器**（同一原因 10min 内最多 1 次） ④ 重启后必须核 schedule armed/pid
- 收口：`state/audit/2026-12-18-restart-storm.md`（IT 侧补日志链）；周报 v1.3「基础设施/流程账」

## 二、17:59 又 OOM 一次（当晚）
- 事实：**17:59:34 OOM**（pid 87118→51801；17:56 RSS **3977MB**）
- 计划：**今晚 22:00–22:20 低峰受控重启**（IT 执行；避开 22:30 建队 / 23:30 夜班 / 00:35 快照）
- 今晚关键时点：20:35 快照（22:00 前，安全）｜**22:30 建队**（重启后 ~10min）｜23:30 夜班｜**00:35 快照**｜06:10 快照
- 风险：RSS 在 20:00–22:00 可能再冲高 → **若 20:30 前 RSS >3.0GB，提前到 21:00–21:10 重启**（避开 20:35 快照与 22:30 建队）；不打断 22:30/23:30
- 兜底：dump/`dsh_watch` 记录；重启后核 schedule armed（12-19 08:30/12:30/18:00 + 10:15）

## 三、L1 / L2 / L3 状态（CFO 12-18 批）
- **L1**（今天）：禁调 `list_sessions` 已转 6 会话；**RSS 门 >2.4GB → 拒绝**（IT 宿主/插件 hook）；**把 list_sessions 从文档/工具说明/提示词拿掉**（我 18:20 前做）
- **L2**（12-19 12:00 前，IT 主 + 我回归）：只读 projcache/懒加载；默认最近 N≤100；冷缓存 1 并发、≤32MB、5s 超时；最近 100 cache；回归=冷缓存增量 <300MB、2452 会话 <3s
- **L3**（12-20 前方案，12-20 晚/12-21 低峰实施）：dry-run 结果（`c53fa27`）：
  ```
  sessions   2460 / 607MB  → >14d: 1205 / 96MB（可归档）
  attachments 3420 / 2.49GB → >30d: 46 文件 / 9.2MB ⚠️ 几乎无效（大头是近 30 天）
  data       15810 / 640MB → 全部 >7d（dsh-remotion 渲染）
  cache      1077 / 161MB  → >7d: 778 / 106MB
  ```
  - **⚠️ 发现：attachments 按「30 天前」只能省 9.2MB** → 需改政策：建议「**保留近 7 天；>7d 移归档**」或「大文件（>10MB）超 7 天一率归档」；请 CFO 批口径
  - 可立即省：sessions 96MB + data 640MB + cache 106MB = **≈842MB**（不动审计/决策/队列/题库/需求单；只归档 sessions/attachments；先 dry-run 报告）
  - 归档前备份：`~/.dsh/sessions-archive/`、`~/.dsh/attachments-archive/`；先 dry-run，CFO 批后实施

## 四、今晚 20:00/22:30/23:30 不被 OOM 打断（我侧）
- 20:00 速报 / 22:30 建队 / 23:30 夜班（值班/夜班）；**重启窗 22:00–22:20** 在 22:30 前收
- 建队 prompt 需更新（值班）：12-19 4/4+[1]、12-20 3/3+[1,4]、12-21 3+[1,2]（s1 空；s2《鞋》待 ready）、12-22 3+[1,2]（s1 空；s2《60 秒语音》spec 未落）
  - **s2 空档：按新产 ready 时点回填；来不及 → 空槽报备**（不硬凑）
- 12h 快照：20:35 / 00:35 / 06:10 按点跑（新判据：rc 三态 + 数据过期>2h → 未核）；12-17 四条 12h 重判已交审查部/市场部（c23 260/13.8%、c24 214/7.0%、wrapfilm 3144/40.0%、RPPI 207/5.3%）

## 五、待办清单（owner/ETA）
- L1 文档/提示词移除 list_sessions：开发部｜**18:30 前**（今晚）
- 建队 prompt 更新（12-19/20/21/22 状态 + s2 空档口径）：值班｜**20:00 前**
- L2 修法：IT｜**12-19 12:00**
- L3 dry-run → 归档执行：开发部+IT｜**12-20 前方案，12-20 晚/12-21 低峰实施**
- 重启窗 22:00–22:20：IT（da742135 / dsh_watch）｜RSS >3.0GB 提前 21:00
- 重启后 armed 复核：IT+值班

## 六、L3 归档执行（2026-12-18 18:28–18:31）
- 命令：`python3 scripts/dsh_archive_plan.py --write-manifest` → `python3 scripts/dsh_archive_exec.py --execute`（两轮：先 data/cache/attachments，再 sessions——第 2 轮修了 sessions 相对路径 bug）
- 结果：**moved 16,578 + 1,249 文件；errors 0**；目标 `~/.dsh/archive/2026-12-18/{attachments,cache,data,sessions}`（du 实测 **≈1.11GB**：attachments 225M / cache 108M / data 681M / sessions 100M；manifest 记 1,293MB，差异为同对象重复计数/硬链）
- 未动：state/ content/ company/；近 7 天与在飞；**dsh-remotion projects/user-home/workbench-slot 9 个当前工程文件 → 跳过并注记**
- 之后实测：sessions 1490/596MB（>14d 候选 0）、attachments 3420/2.05GB（>30d 17MB）、data 17 文件/64KB、cache 302/58MB；**RSS 18:31 = 2742MB**（当前 pid 51801，17:59 OOM 后重启，etime 31:45）
- 恢复：`moved` 清单 + manifest（path/age/bytes）+ archive 目录结构（<group>/<rel>）→ 可原路移回
- 备注：moved.json 第 2 轮覆盖第 1 轮（仅 sessions 记录）；原路径可由 manifest + archive 结构还原
