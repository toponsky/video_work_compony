# oh-story-dsh 试装实测（2026-12-10 00:16）

> 决定：Owner 2026-12-10 00:15「zenstory-ai/oh-story-dsh 可以试一试」→ R&D 先做**隔离试装**（不动公司 `web` profile、不动当前 GUI）。
> 结论：**装得上、装好了、没启动服务**。下一步要不要真试用一个独立沙盒（端口/DSH_HOME 全隔离）等你点头。

## 一、环境核对（全过）

| 项 | 要求 | 本机 | 结果 |
|---|---|---|---|
| DSH 版本 | `>=0.2.2-rc.5 <0.2.3-0` 或 `>=0.2.3-alpha.3 <0.2.4-0` | `0.2.2-rc.5` | ✅ |
| Node | `>=24.0.0` | `v25.5.0` | ✅ |
| npm registry | 能拉包 | `registry.npmjs.org` 200；`@oh-story/dsh` latest = **0.1.32** | ✅ |
| 磁盘 | — | 插件 8.8MB / profile 8.9MB | ✅ |

## 二、装了什么（实测命令与结果）

```bash
dsh plugin --profile ohstory add @oh-story/dsh@0.1.32
# → pnpm 10.28.2，+1 package，2.7s 完成
# → profile 落盘：~/.dsh/profiles/ohstory/package.json
#   "bundles": ["@deepseek-ai/dsh-base", "@oh-story/dsh"]
```

`dsh --profile ohstory --dump-config` 组合成功（无报错），插件作为 `@oh-story/dsh` 插入配置树。

**插件内容清点（33 个技能、7 个角色）**：

| 模块 | 内容 |
|---|---|
| 短剧（drama） | 12 skills：write / develop / assets / storyboard / image-prompts / video-prompts / produce / review / edit / breakdown / novel-analyze / short-drama |
| 小说（oh-story） | 14 skills：story / story-setup / story-long-*(scan/analyze/write)/(short-*) / story-review / story-deslop / story-cover / story-publish / story-import / browser-cdp |
| 互动游戏 | 5 skills（novel-to-game / game-build / game-qa / game-design / novel-game-analyze） |
| 视频解说 | 2 skills（video-recap / video-reference） |
| 角色 | 7 个 role：story-architect / narrative-writer / character-designer / consistency-checker / story-explorer / story-researcher / chapter-extractor |
| UI | client 注入 4 个 web 包（store/conversation/layout/tool）；命令入口 `/story`、`/short-drama`、`/video-recap` |

## 三、**没做**的事（避免影响生产）

- ❌ 没有把插件装进公司 `web` profile（当前 GUI 用的就是它）——所有会话/技能/命令不受影响。
- ❌ 没有启动第二个 Web 服务：`--help` 探测时它试图 boot，已立即 kill，`lsof` 确认 3080 之外没有新监听。
- ❌ 没有改 `~/.agents/skills`、`content/queue/`、`company/`。
- ✅ 只新增了一个隔离 profile 目录 `~/.dsh/profiles/ohstory/`（8.9MB），删掉即回退。

## 四、真试用怎么开（两个方案，推荐 A）

**方案 A（推荐，全隔离，不碰公司任何东西）**

```bash
export DSH_HOME="$HOME/.dsh-ohstory"          # 独立状态目录（独立 session 库，不共享 236MB 现库）
dsh plugin --profile web add @oh-story/dsh@0.1.32   # 在沙盒里重装一次（2.7s）
DEEPSEEK_API_KEY=<从 ~/.dsh/.credentials.yaml 取，不落新文件> \
  dsh --profile web --host 127.0.0.1 --port 3090 --no-open
# 浏览器开 http://127.0.0.1:3090 ，用 /short-drama 起一个测试项目
```
- 隔离掉会话库、配置、插件，**崩了也不影响公司库**；端口 3090 已确认空闲。
- 需要你批：占用一个新端口 + 一份 `~/.dsh-ohstory` 目录（可随时 `rm -rf` 清掉）。

**方案 B（正式化，需 IT 批 + 维护窗）**
在 `web` profile 装、重启现有 Web（`dsh.greenislandhomes.ie` 会中断几十秒）。好处是公司所有会话都能用短剧工作台；坏处是影响面大，建议等方案 A 验完再说。

## 五、接入我们自己的引擎（只记配置点，不动产线）

| 能力 | 插件要的环境变量 | 我们的对应物 |
|---|---|---|
| 写剧本/分镜/提示词 | 用当前 DSH 模型（DeepSeek） | `deepseek-pro` 技能（公司口径仍是这条） |
| 出图 | `OPENAI_API_KEY` + `OPENAI_BASE_URL`（可指向兼容端点） | **可指到 linseek**（`https://linseekai.com/external/openai/v1`，$0.0444/张，自动记账） |
| 出视频 | `MINIMAX_API_KEY`（H3）/ `ARK_API_KEY`（Seedance） | H3 本地 tela 不在此列；线上 H3 要另配 key（我们无）；Seedance 公司政策 `volc: disabled` 不接 |
| 配音/配乐 | `MINIMAX_API_KEY` | 我们目前用 IndexTTS/ACE-Step 本地 |
| 不配视频 key | 也能跑完五份文档 + 出关键帧图 | 先这样试，**0 现金** |

## 六、试用评估清单（方案 A 跑通后按这个打分）

1. `/short-drama` 能否完整走一遍：剧本→视觉设定→分镜→图片提示词→视频提示词（**不接视频 key，纯文本+图**）。
2. 用我们真实题材（《先别急着关门》或生活真相《砧板》）做 dry-run，产出放 `research/rd/trials/ohstory-run/`，**不进 content/**。
3. 它的「连戏锁/预览单/审查问题单」是否比我们现有 `check_spec`+G5 多抓问题（见 `2026-12-10-drama-skills-borrow.md`）。
4. 与公司闸门冲突点：它默认的目录结构/五份 md 会不会诱导绕开 G0–G5？→ 若试用就必须在 prompt 里强制「先过 check_spec/G0」。
5. 出图走 linseek 的记账是否仍进 `state/linseek-cost.json`（它走 OpenAI 兼容接口，可能绕过我们的记账脚本）→ **必须核对，否则成本台账失真**。
6. 卸载回退演练：`dsh plugin --profile ohstory remove @oh-story/dsh` + `rm -rf ~/.dsh/profiles/ohstory`（或沙盒目录）。

## 七、风险

- **版本锁**：插件要求 DSH `0.2.2-rc.5`；公司 DSH 升级时要跟插件版本（它 README 有兼容表）。
- **双轨风险**：它自带一套流程文档，若有人直接用它替代公司 SOP，会绕开 G0–G5。
- **凭据**：配置模型/媒体 key 时只走环境变量或 DSH 原生配置，不落项目文件（公司硬约束）。
- **数据位置**：它把作品写成普通文件，试用时必须指定到 `research/rd/trials/`，不许写进 `content/`。

## 八、待批

1. 批方案 A（3090 端口 + `~/.dsh-ohstory` 沙盒）→ 我今晚/明早跑 dry-run。
2. 不批也能用：已装的隔离 profile 不影响任何东西，随时可删。

**回退命令**（随时可用）：
```bash
dsh plugin --profile ohstory remove @oh-story/dsh && rm -rf ~/.dsh/profiles/ohstory
```

---

## 九、实际启动记录（2026-12-10 00:3x，Owner 要求「改成本地 LAN access」）

- 沙盒 HOME：`~/.dsh-ohstory`（8.9MB，独立 sessions/profile/storages，**不共享公司 236MB 会话库**）
- 安装：`DSH_HOME=~/.dsh-ohstory dsh plugin --profile web add @oh-story/dsh@0.1.32` → +1 package，725ms
- 启动：`DSH_HOME=~/.dsh-ohstory DEEPSEEK_API_KEY=<从 ~/.dsh/.credentials.yaml 读，不落文件> dsh --profile web --no-open --host 192.168.178.43 --port 3090 --public-url http://192.168.178.43:3090/ --trusted-host 192.168.178.43`
- 实测：`lsof` = node 监听 `192.168.178.43:3090`；带 token 请求返回 200（页面 41.6KB，含 `oh-story` 客户端 bundle 与 DeepSeek provider）；公司 3080 未受影响。
- 访问：`http://192.168.178.43:3090/?token=<启动日志里的 token>`（**纯 HTTP + token，只绑 LAN IP，不对公网**；重启换 token）
- 未配媒体 key（0 现金）；出图若要接 linseek，需另配 `OPENAI_BASE_URL`/`OPENAI_API_KEY` 并核对记账。
- 停用：`kill <pid>`（pid 见 `lsof -nP -iTCP:3090`），或让我停；回退删 `~/.dsh-ohstory`。

---

## 十、清理记录（2026-12-10 00:4x，Owner 令「3090 环境彻底清理」）

- 停止：`job_kill` 结束 3090 沙盒进程；`lsof -nP -iTCP:3090` 已无监听，无残留 `dsh` 进程。
- 删除：`~/.dsh-ohstory`（8.9MB 沙盒 HOME）、`~/.dsh/profiles/ohstory`（主 HOME 里的隔离 profile）、以及 `/tmp/ohstory-web.log`、`/tmp/oh_page.html`、`/tmp/oh_index.html`、`/tmp/ohcookies.txt`。
- 复核：
  - `~/.dsh/profiles/` 只剩 `headless`、`web`；
  - `~/.dsh/profiles/web/package.json` 不含 `@oh-story`，全库 grep 无 `@oh-story` 残留；
  - 公司主站 `192.168.178.43:3080`（PID 65262）未受影响，仍是唯一 dsh 进程。
- 结论：**环境已回到试装前状态**；如需重试，`dsh plugin --profile ohstory add @oh-story/dsh@0.1.32` 3 秒可重装（本文件 §二 有记录）。

---

## 十一、正式装进本环境（2026-12-10 00:5x，Owner：「装到这里吧」）

- **目标**：当前公司 `web` profile（就是本会话在用的环境），不是沙盒。
- **方式**：`plugin_manager install_bundle @oh-story/dsh@0.1.32`（走 DSH 插件管理器，非手改文件）
- **结果**：`stage=enable / enabled=true / application=applied` —— **热加载生效，无需重启**。
- **实测证据**：
  - `~/.dsh/profiles/web/package.json` dependencies 含 `@oh-story/dsh: 0.1.32`，bundles 末尾已追加 `@oh-story/dsh`；
  - `list_plugins`：`include:oh-story / @oh-story/dsh / enabled=true / fiberPhase=active`，总条目 217→218；其余 12 个旧插件（memsearch、ffmpeg、remotion、im、sidebar、kanban、context、session-tools 等）全部仍 `active`；
  - 本会话技能目录已实时多出 `short-drama-*`（12）、`story-*`+`story`（14）、`novel-to-game`/`game-*`（5）、`video-recap`/`video-reference`（2）、`browser-cdp`；新工具 `oh_story_role`、`oh_story_production`、`oh_story_bundled_reference` 已出现；命令入口 `/short-drama`、`/story`、`/video-recap`；
  - 主站 `192.168.178.43:3080` 正常（未鉴权 401 = 活着），安装期间未中断。
- **安装输出里的 peer warnings**：与现有其它插件同一类（DSH 运行时提供 peer，pnpm 只报 warning），不影响 active 状态。
- **3090 沙盒**：仍是已清空状态，未复活、未占用端口。
- **回退**：`plugin_manager set_plugin` 禁用 `include:oh-story`，或 `dsh plugin --profile web remove @oh-story/dsh`（移除后可能需重启 Web 才彻底卸载客户端 UI）。
- **待办**：媒体 key 未配（0 现金支出）；如接 linseek 出图需先核 `state/linseek-cost.json` 记账是否被绕过；产出建议落 `research/rd/trials/ohstory-run/`，不写 `content/`。

---

## 十二、工作台调用方式（2026-12-10 00:2x）

插件在 DSH Web 注入两个 UI 槽位：
- `conversation.hero.frame` → **空白会话欢迎卡**「Oh Story 创作工作台」（4 个方向卡：写小说 `/story`、编短剧 `/short-drama`、做互动游戏 `/novel-to-game quick`、剪视频解说 `/video-recap`，点一下自动填入输入框）。
- `shell.overlay` → **session 级工作台浮层**（`oh-story-workspace`）：有短剧项目时自动展开，内部有画布/分镜/素材/任务/剧集文档/项目配置；可「收起工作台」「展开原生 Chat」。
- `plugins.bundle.config` → 设置里的插件配置页（「插件 → @oh-story/dsh」，含空白会话欢迎引导开关）。

调用路径（4 条）：
1. 新开空白会话 → 顶部欢迎卡 → 点「编短剧」→ 回车（`/short-drama` 已填入）。
2. 任意会话手动输入 `/short-drama` / `/story` / `/video-recap` / `/novel-to-game quick`。
3. 左侧「工作区」→「添加工作区」选含 `short-drama.json` 的作品目录 → 自动展开对应工作台。
4. Agent 调用 `oh_story_production({action:"open_section", section:"canvas|shots|assets|tasks|sequence", episode:"剧集/EP001"})` 直接把工作台打开到指定区（已实测成功）。

实测：用 `project_tool.py init + scaffold-episode` 在 `research/rd/trials/ohstory-run/demo-001` 建了示例项目（EP001 五份文档骨架，0 成本），并成功向该会话工作台发送「打开画布」意图。
