# 基础设施架构（LAN）

> 记录于 2026-11-23。任何设备/端口变更，改这里的表格，并在文末「变更日志」加一行。

## 1. 三台机器

| 角色 | 设备 | 地址 | 运行什么 | 权限 |
|---|---|---|---|---|
| 控制面 | Mac mini（macOS 15.7.7, x86_64） | 192.168.178.43 | DSH Web(:3080)、Python(:3081)、xhs-redno(:18063) | 全权限 |
| 数据面 | 树莓派 `pi5`（Raspberry Pi 5, Debian 13, aarch64） | 192.168.178.132 | 视频数据中台 `:8080`（Hono + SQLite + React），systemd 服务 `videostats` | 全权限（`pi5` 免密 SSH） |
| 算力面 | Windows 主机 | 192.168.178.104 | ComfyUI `:8188`（v0.33.0, torch 2.11 cu130, 68GB RAM）+ TTS `:7860`（Gradio） | 全权限（HTTP 无鉴权） |
| 存储面 | NAS `SuperSyno`（Synology DS718+, DSM 7） | 192.168.178.20 | SMB `:445`、DSM `:5001`、SSH `:22`（用户 `toponsky`；Pi 的公钥已授权，免密可用） | 待确认（共享目录） |

网络：`192.168.178.0/24`，网关 `192.168.178.1`（Fritz!Box）。云侧另有一台 GPU 机 `x-gpu.com:60002`（SSH），当前未用于本业务。

## 2. 关键端点

### Pi 数据中台 `http://192.168.178.132:8080`

| 路径 | 用途 |
|---|---|
| `/` | 总览 |
| `/pulse` | 热榜：多平台爆款 Top5 + 今日总结 + 给翻拍 agent 的 Brief |
| `/compare` | 内容对比 |
| `/publish` | 发布记录 |
| `/reports` | 日报/周报（markdown 渲染） |
| `/api/overview` | 总览数据 |
| `/api/pulse` | 热榜 JSON |

`/api/pulse` 结构：

```
{ date, dates[], summary, analysis, brief, health, platforms[],
  keywords: [{ keyword, platforms: [{ id: douyin|tiktok|xhs, label,
      items: [{ rank, title, author, fans, likes, comments, collects,
                shares, plays, duration_s, ratio, url, cover,
                published_at, video_id }] }] }] }
```

当前关键词：剧情、娱乐、搞笑、流行歌曲。数据库 `/opt/videostats/data/videostats.db`。

### Pi 中台媒体路由（视频/封面，2026-11-27 事故后记录）

- 对外路径：`/videos/<id>.mp4`、`/covers/<id>.jpg`；文件在 `/opt/videostats/data/assets/{videos,covers}/`。
- 路由在 `/opt/videostats/server/index.ts`，必须保留这三条：

```ts
app.use("/thumbs/*", serveStatic({ root: "./data" }));
app.use("/videos/*", serveStatic({ root: "./data/assets" }));
app.use("/covers/*", serveStatic({ root: "./data/assets" }));
```

- **2026-11-27 事故**：12:00 左右中台换版，`/videos`、`/covers` 两条路由被删、`data/assets` 目录也被清空，所有视频链接回退成 399 字节的 HTML 首页。
- 恢复步骤：
  1. `ssh pi5@192.168.178.132`，`cd /opt/videostats`，改前先 `cp server/index.ts server/index.ts.bak-$(date +%Y%m%d)`
  2. 把上面两行 `serveStatic` 补回
  3. `sudo systemctl restart videostats`
  4. Mac 上 `python3 scripts/upload_assets.py --day <YYYY-MM-DD>`（会重建 assets 并逐个校验链接）
- 判据：`curl -s -o /dev/null -w "%{http_code} %{content_type}" <url>` 必须是 `200/206 video/mp4`；出现 `text/html` 就是路由又丢了。
- 隐患：`/opt/videostats` 是 git 仓库但没有任何提交，页面代码改动不在版本控制里，换版会覆盖。要根治，把这两条路由写进部署源。

### ComfyUI `http://192.168.178.104:8188`
- 图像/视频生成工作流（漫剧、白板已在使用）
- 通过 HTTP API 提交 prompt（`/prompt`、`/history`、`/view`）
- 通过 `/system_stats` 查看显存与队列
- **GPU 利用率**：`/system_stats` 只有显存、没有计算利用率，所以由 Pi 每分钟 ssh 过来跑
  `nvidia-smi`（`scripts/gpu_sample.py`，Pi 的 cron），POST 到中台 `/api/gpu/sample`，
  `/company` 的「GPU 利用率」卡按天聚合（2026-12-06 起，D-20261206-08）。

### TTS `http://192.168.178.104:7860`
- IndexTTS-2.5（Gradio），语言 ZH/EN/JA/AR/ES
- 支持音色预设、情绪控制（Happy/Angry/…）、参考音频克隆
- 用于 ⑤ 配音阶段

### 小红书发布 MCP `http://127.0.0.1:18060/mcp`
- `xiaohongshu-mcp` v2.0.0，浏览器自动化（本机 Chrome）
- 工具：`check_login_status` / `publish_content` / `publish_with_video` / `search_feeds` 等
- 详见 `infra/PUBLISHING.md`

### DSH `http://192.168.178.43:3080`

- 公司控制台：CFO / 市场 / 产品 / IT / 开发经理的 agent 都在这台机器上调度

## 3. 数据流

```
平台（抖音/视频号/小红书/YouTube）
   │  tikhub API（约 $0.007/次，按次计费）
   ▼
Pi 采集任务 → videostats.db → /api/pulse（爆款榜+Brief）
                                   │
                                   ▼
                          市场部 agent（分析、给需求）
                                   │
                                   ▼
                        产品部/CFO（定方向、立项）
                                   │
                                   ▼
              开发部 4 队（脚本→分镜→素材→成片，ComfyUI 出图/图生视频）
                                   │
                                   ▼
                      IT agent（发布记录写回 Pi /publish）
                                   │
                                   └─→ 7 天后数据回收 → 市场部复盘 → 下一轮
```

## 4. 约束与风险

1. **Pi 是单点**：采集、看板、报表都在这台机器，断电即停。DB 需要定期备份。
2. **ComfyUI 无鉴权**：局域网内任何设备都能提交任务，勿暴露到公网。
3. **tikhub 按次计费**：采集配额必须由 CFO 管，避免无限重扫。
4. **无素材归档**：NAS 路径与目录规范尚未建立，成片暂存 Mac mini。
5. **ComfyUI 与 DSH 跨机**：生成结果需要下载回 Mac mini 再剪辑，注意网络与磁盘。
6. **ComfyUI 在跑任务时不要等、也不要 `/free`**（2026-12-01）：卡上有任务就直接 `POST /prompt` 排队，`sleep` 等空闲等于白等；卡忙时清显存会挤掉正在跑的 job 的模型。状态查 `python3 scripts/comfy_queue.py`，规则见 `roles/rd-manager.md` §队列纪律。
7. **网络会丢 DSCP CS1 的包**（见 §5），凡是「认证成功但命令没输出」的 SSH/rsync，先怀疑这个。

## 5. 已知坑：DSCP CS1（TOS 0x20）的包会被丢

**症状**：`ssh host '命令'` 认证成功后卡住、无输出；`rsync`/`scp` 报 `Read from remote host: Operation timed out`；交互式（有 tty）反而正常。

**根因**：OpenSSH 按会话类型打 DSCP 标记——交互式用 AF21（0x48），批量/非交互用 **CS1（0x20）**。这条 LAN 路径会丢 CS1 的包（2026-11-25 实测：Pi 侧 `ping -Q 0x20` 到 .20/.43/.1 全 100% 丢，`-Q 0x00` 与 `-Q 0x48` 全通；Mac→Pi:22 带 TOS 0x20 的 SYN 超时，TOS 0/0x48 正常；到外网 `ping -Q 0x20 1.1.1.1` 正常）。

**30 秒判据**：

```bash
ssh host 'echo OK'      # 卡住
ssh -tt host 'echo OK'  # 通了 → 就是标记问题，不是主机/网络/黑名单
ping -c3 -Q 0x20 host   # 100% 丢；ping -c3 -Q 0 host 正常 → 定位确认
```

**客户端和服务端都要关**（只关一边没用：卡住的往往是「对端 sshd 回给 Pi 的包」）：

- Mac mini 客户端：`~/.ssh/config` 里 `Host * IPQoS none`（2026-11-24，修 Mac→Pi 卡死 40 小时）。
- Mac mini sshd：`/etc/ssh/sshd_config.d/90-ipqos-none.conf` 一行 `IPQoS none`，`launchctl kickstart -k system/com.openssh.sshd` 生效（2026-11-25，修 Pi→Mac）。
- NAS sshd：`/etc/ssh/sshd_config` 在第一个 `Match` 块之前加 `IPQoS none`（2026-11-25，修 Pi→NAS）。备份 `/etc/ssh/sshd_config.bak-20261125`，回滚删掉该行即可。

校验：`sudo /usr/sbin/sshd -T | grep ipqos` 应显示 `ipqos none none`（Mac / NAS 都一样）。**DSM 升级、macOS 大版本升级后可能被覆盖，升级后重测。**

**仍未修的部分**：底层网络照样丢 CS1，所以任何「对端 sshd 还是默认配置」的内网主机（例如 192.168.178.104 上的 SSH）从 Pi 去连仍会卡在认证后。两条根治路子：给那台机器也加 `IPQoS none`，或给 Pi 插网线（`eth0` 现在 `NO-CARRIER`）绕开这段 Wi-Fi 路径。

**已验证可用（2026-11-25）**：Pi→NAS ssh（公钥免密）、Pi→NAS rsync、Pi→Mac ssh、Pi→Mac rsync、Pi→VPS ssh。NAS 上用 `rsync` 归档：目标写 `toponsky@192.168.178.20:<相对路径>` 或 `/volume1/homes/TopOnSky/...`；`scp` 因 DSM 的 SFTP 把用户 chroot 在 home，写 `/tmp` 会报 `No such file or directory`，别用。

## 6. 待确认

- [x] Pi 的 SSH 用户名：`pi5`（免密）
- [x] NAS 的 IP：`192.168.178.20`（用户 `toponsky`，Pi 公钥已授权）；共享目录仍待定
- [ ] ComfyUI 上可用的模型清单（决定 4 类内容能做哪些画风）
- [ ] 视频号 / 抖音 / YouTube 的发布通道与账号

## 变更日志

| 日期 | 变更 |
|---|---|
| 2026-11-23 | 初版，确认三机分工 |
| 2026-11-25 | 补 NAS 地址 `.20` 与 `toponsky`；新增 §5「DSCP CS1 丢包」；NAS sshd + Mac sshd 均加 `IPQoS none`，Pi→NAS、Pi→Mac 的非交互 SSH 与 rsync 恢复 |

## 7. 媒体与数据取数优先级（2026-11-23 定）

1. **优先本地中台**：`/pulse`（爆款榜）、`/publish`（发布记录）、`/reports`（日报）、`/api/overview`（自有账号）
2. **tikhub 只在必要时用**：按次计费（约 $0.007/次），每次调用登记到 `state/ledger.csv`；能用中台拿到的数据不许调 tikhub
   rnote 同理：爬虫 $0.01/次、蒲公英 $0.02/次，`rn.py` 自动记进中台 `category=rnote`（×7.2，D-20261201-02）
3. tikhub 的接口细节记录在「低分爆火翻拍」对话里；用时先查那轮对话，不要重新试错

违反第 2 条（例如重复扫同一天数据）按浪费预算处理，CFO 周会点名。

## 6. 自有账号数据采集（2026-11-27 起只采视频号）

- 入口：`scripts/collect_video_stats.sh`（固定 `VIDEOSTATS_PLATFORMS=channels`），内部调
  `~/.agents/skills/video-stats-collect/scripts/collect.sh`；加平台只改该脚本里那一行。
- 浏览器 profile：采集必须在 Ego 的 **「视频翻拍公司」（id `Profile 2`）** 里跑，视频号登录态存在该 profile。
  `video-stats/platforms/channels/collector.js` 已固定在这个 profile 上新建 `videostats-sph` 空间；
  旧的 `videostats-channels` 空间建在「亲子视频」profile 上，会话过期，不要再复用。
- Pi 侧：`scripts/sync-to-pi.sh` 会把 `VIDEOSTATS_PLATFORMS` 透传到 Pi 的 import，
  所以 Pi 也只导入本轮采过的平台，不会给未采平台写假的当天快照。

### 2026-11-28 根因定位与加固（上面那条「隐患」已处理）

**根因找到了**：不是「中台换版」，是 `~/Documents/deepseek-harness/default-workspace/video-stats/scripts/sync-to-pi.sh`（采集任务每天推数据时跑）：

1. `rsync -az --delete --exclude '*.db*' data/ → Pi:data/`。本地 `data/` 里没有 `assets/`、`backups/`、`snapshots/` 这三个目录（它们只在 Pi 上生成），`--delete` 就把它们整棵删了——**公司成片、DB 备份、发布截图**一起没了。
2. `rsync -az server/ → Pi:server/`。本地 `server/index.ts` 里没有 `/videos`、`/covers` 两条 `serveStatic`，一同步就覆盖掉。

验证（dry-run）：旧参数 `*deleting assets/videos/9.mp4 ...`；加上排除后无任何删除。

**已做的三处修复**（2026-11-28 16:44–16:50）：

| 位置 | 改动 |
|---|---|
| `video-stats/server/index.ts` | 补回 `/videos`、`/covers` 两条 `serveStatic`（带注释，防再删）；备份 `index.ts.bak-20261128-1648` |
| `video-stats/scripts/sync-to-pi.sh` | rsync 加 `--exclude 'assets/' 'backups/' 'snapshots/'`；备份 `sync-to-pi.sh.bak-20261128-1648` |
| Pi `/opt/videostats/scripts/ensure-media-routes.sh` + `videostats-guard.timer` | 每 15 分钟自查：路由缺失就补回并重启、`data/assets` 空了就从 `data/backups/media-*-full.tar.gz` 恢复；日志 `/opt/videostats/logs/route-guard.log` |

**备份**：`/opt/videostats/data/backups/media-20261128-1645-full.tar.gz`（82MB，assets+server+deploy+package.json）、`db-20261128-1645-pre-asset-restore.db`；Pi 源码已首次提交 git（`ff93b0f`，105 个文件）。

**仍未处理**：`video-stats` 本地仓库同样没有任何 git 提交，`/opt/videostats` 的 `.git` 也没有 remote——两边都只是本地快照，没有异地副本。
