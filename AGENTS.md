# 视频翻拍公司 · 工作区路由

> 所有进入本工作区的 agent 先读本文件，再按角色读对应文件。
> 本文件不定义规则，只指路；规则以 `company/00-charter.md` 为准。

## 1. 你是谁

启动时确认自己的角色：
- CFO → `roles/cfo.md`
- 市场部 → `roles/marketing.md`
- 产品部 → `roles/product.md`
- IT 部 → `roles/it.md`
- 会计 → `roles/accountant.md`
- 开发部经理 → `roles/rd-manager.md`
- **审查部（视频质检组，独立，报 CFO）→ `roles/qc.md`**
- 视频组（H3 提示词）→ `company/10-h3-prompt.md`
- 火山出片（Seedance 提示词）→ `company/16-volc-prompt.md`
- 音乐 MV（原创歌 + 数字人 + 多机位 + 发布排期）→ `company/19-music-mv.md`
- 拟人动物舞（《它跳得够妖娆》）→ `company/24-dance-animal.md`
- 生活真相（生活里的小真相，辅助线）→ `roles/teams/4-insight.md`
- 短视频加速出片（tela / H3 裸金属引擎）→ 技能 `tela`（`~/.agents/skills/tela/`）
- 参考图拆解 / 封面拆解 / 影调复用 → 技能 `style-card`（抽风格不还原内容，出风格卡再套 Qwen/Flux/H3）
- 生产队角色 → `roles/teams/_shared.md` + 对应队文件（`1-film.md` / `2-drama.md` / `3-science.md` / `4-news.md`）
- **写剧本 / 分镜 / 提示词 / assets 描述 → 技能 `deepseek-pro`**（模型 `deepseek-v4-pro`，不要用 flash、不要手写）
- 出图分两条线 → `company/03-sop-video.md` §3.10：分镜静帧走 `scripts/qwen_compose.py`；**封面/头图/脸卡/定妆走 `scripts/h3_image.py`**（MiniMax H3 图像模型，6 步、一次多张）

## 2. 必读顺序

1. 本文件
2. `company/00-charter.md`（宪法，最高优先级）
2.5 **`company/23-quality-gate.md`（质量闸门，唯一标准：G1 立项 → G2 spec → G3 静帧 → G4 机检 → G5 人眼签核 → 发布闸门；没签核发不出去）**
3. 你的角色卡
4. `state/goals.md` + `state/weekly-plan.md`（当前在做什么）

## 3. 目录地图

```
company/    宪法、组织、KPI、SOP、验收、风控
roles/      角色卡
roles/teams/ 4 支生产队
state/      共享状态：目标、选题池、周计划、决策、台账、账号、产品方向
projects/   每个视频一个目录（见 SOP 命名）
research/   市场研究
reviews/    复盘与月报
demands/    需求单
infra/      基础设施说明
workflows/  流水线编排脚本
```

## 4. 外部系统

| 系统 | 地址 | 用途 |
|---|---|---|
| Pi 数据中台 | `http://192.168.178.132:8080` | 爆款榜 `/api/pulse`、发布记录、日报 |
| DeepSeek V4 Pro | 技能 `deepseek-pro` | **公司文本生产统一入口**：剧本、分镜、提示词、assets 描述。key 在技能目录 .env |
| rnote.dev | 技能 `rnote-api` | 小红书深度数据：阅读数、完播率、粉丝画像、关键词指数（**按次 $0.01/$0.02，别拿它做每日批量扫**） |
| ComfyUI | `http://192.168.178.104:8188` | 图像/视频生成 |
| RunningHub | 技能 `runninghub`（420 端点） | 云端图/视频/音频/3D 生成，**按次付费，需 RUNNINGHUB_API_KEY**；本机 5090 忙不过来的备用通道 |
| DSH | `http://192.168.178.43:3080` | 控制台 |

详见 `infra/ARCHITECTURE.md`。

## 5. 协作协议

- **只通过文件交接**：不依赖对话上下文，下游读上游文件
- **每个产物写文件**：结论、数据、决策都落盘，位置见各角色卡
- **只追加不覆盖**：决策日志、台账、复盘；返工用 v2
- **写文件前先读**：避免覆盖别人的改动
- **不越权**：谁写的文件谁维护（见 `company/01-org.md` 文件归属）
- **共用边界**：`roles/_shared.md`（优先于任何角色卡）

## 5.1 完成定义与状态格式

一件事算完成，必须同时有：**一个文件 + 一个检查 + 一个下一步**。没有文件的「完成」一律不算。

每步结束留三行：

```
done: <动了哪些文件，改了什么>
open: <还没完成什么>
next: <一个动作，或卡点>
```

写路径不写形容词；`open:` 不能空；`next:` 要别人能执行。详见 `roles/_shared.md`。


## 6. 硬约束

- **改中台（Pi 看板）代码只走一条路**：
  `bash ~/.agents/skills/videostats-deploy/scripts/deploy_pi.sh "这次改了什么"`
  —— 本地 `~/video_data_overview` 改 → 提交推送 → Pi 拉取构建重启 → 健康检查 5/5。
  **禁止 ssh 到 Pi 直接编辑 `/opt/videostats` 的源码**（历史上 custom 路由因此反复丢失）。
  代码唯一真相是 GitHub `toponsky/video_data_overview`，不是 Pi 上那份，也不是
  `video-stats/server/` 那份。
- 改中台 = 改代码；**数据**由采集脚本自己的 `sync-to-pi.sh` 同步，两者不要混用。
- 不改宪法、预算上限、目标（仅 Owner）
- 不开新账号/新平台（仅 Owner）
- 不把 cookie、密码、密钥写进任何文件
- 任何产出涉及版权、事实、违规风险时，先停下问 CFO

## 7. 当前状态（2026-11-25）

- 平台策略：**视频号为主**（每天 3 条，09:00/12:30/18:00），小红书备用（每周 2–3 条），抖音暂停，YouTube 无可用频道
- 目标：每条播放 ≥100（基线 1–11 的 10 倍）；首日已达成 3/4（706 / 176 / 145 / 99）
- 当前瓶颈：**点赞 0、转发 1**——播放有了，但观众不动手
- 成本：单条 0.22 元现金 + DeepSeek 每日余额差实测（2026-12-02 起，D-20261202-03）；网费不记账（D-20261201-01）；不计折旧（D-06）
- 自动化：当天生产 → 队列 → 定时发布 → 中台登记 → 成本台账 → 21:30 汇报
- 阻塞：开新账号需 Owner 批准；视频号点赞/转发数据疑似未采集，待核实
## 8. 工具使用纪律（Owner 2026-12-13 定）

- **ego lite：每次用完必须关闭本次打开的 tab**（结束 task space，`keep: []`）；尤其 Owner 休假期间，不许把浏览器窗口/页面挂着。用完即 `python3 scripts/ego_spaces.py --close --prefix <自己的前缀>`，自检看 `--count`；`youtube-*`/`yt-*` 受保护。
- **DeepSeek 日预算 ≤30 元（鸣总 2026-12-21 上调；原 12-18 定 15 元）**：控制对话轮次与长度、合并指令、少发消息；非必要不用 pro；当日 deepseek 类目累计 >30 元即停新增文本生产并报 CFO（`state/policy.yaml` 的 `budget.deepseek_daily_cap_cny`）。
- 浏览器级只读采集（X 雷达等）须遵守 `research/rd/x-radar/README.md` 的频次/条数/禁用约束。
- **搜文件不许全目录硬扫**：`grep -rl <词> .` 会扫进 `content/output` 的 mp4（几 GB），单核打满数分钟、拖慢所有会话（12-16、12-17 两次，2026-12-17 加）。一律限定目录并带 `--include='*.md'`/`--include='*.json'`（或 `-I`），优先 `rg`；`find` 同理排除 `content/output`。发现失控 grep/find（>2 分钟、CPU 高）：`ps -Ao pid,ppid,pcpu,etime,command` 定位后 `kill`，记 `state/audit/`。
