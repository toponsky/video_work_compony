# 生产实战教训（2026-11 汇总，尚未并入 SKILL.md 正文）

来自 Happy Children EP08/EP09、instruments、insects、english_kids 等多个项目的实测。
按「现象 → 根因 → 改法」写，直接照做即可。

---

## 1. NAS 归档：OpenSSH 10 客户端 × Synology 8.2 sshd = 会话卡死

**现象**：`ssh toponsky@NAS` 认证成功（publickey/password 都过），但任何命令都不返回；
`scp` 报 `subsystem request failed on channel 0`；`ssh -v` 显示停在 `Sending command` 之后。
从 Mac mini（OpenSSH 9.x）用同样账号密码能正常登录。

**根因**：Pi5 的 OpenSSH 10.0 默认发送 `no-more-sessions@openssh.com` 等新扩展请求，
Synology DSM 的 OpenSSH 8.2 老 sshd 处理不了 → 命令通道卡死。
（顺带：NAS 的 SFTP 子系统本身没启用，所以 `scp` 一直必须 `-O` 走 legacy 协议。）

**改法（按优先级）**：
1. **首选**：用 paramiko，绕开 OpenSSH 客户端。
   ```bash
   python3 -m venv ~/.venvs/nas && ~/.venvs/nas/bin/pip install paramiko
   ```
   ```python
   import paramiko, os
   c = paramiko.SSHClient(); c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
   c.connect("192.168.178.20", username="toponsky", password=os.environ["NAS_PASS"],
             timeout=12, look_for_keys=False, allow_agent=False)
   _, out, _ = c.exec_command("ls /volume1/photo/n8n_workflow/output/")
   print(out.read().decode()); c.close()
   ```
   SFTP 上传用 `c.open_sftp().put(local, remote)`（paramiko 自带 SFTP，不依赖 NAS 的子系统）。
2. **临时**：从另一台 OpenSSH 9.x 的机器中转（桥接）。
3. **别做**：反复重试 `ssh`。几十次失败会触发 NAS 的 fail2ban，把 Pi5 的 IP 封掉，
   之后连认证都会被掐断（表现为 `EOFError`）。被封后要去 DSM 控制面板 → 安全性 → 自动封锁 里解封，
   或者等它自己过期。

**验证归档成功的唯一标准**：`ls -l` 看到目标文件且字节数与本地一致，不看 scp 退出码。

---

## 2. MiniMax H3 API 参数：只认节点链接，不认字面值

**现象**：API 提交报 `tuple index out of range` 或数值越界。

**改法**：
- `width` / `height` / `length` 必须通过节点链接（`["node_id", 0]`）传，不能直接写数字。
- 必须用 ComfyUI 界面 **Export (API)** 导出的格式，不要手写。
- 模板里 UNETLoader 的文件名常缺 `pruned` 后缀，要重选。
- 首尾帧约束用 `ImageToVideo` 的 `first_frame` + `last_frame`（双图输入）防背景漂移；
  只给首帧时背景容易逐段漂移。
- 参数边界：768 短边，长边 ≤1344；24fps；时长 ≤15s。
- 输出 736×416，**必须过 SeedVR2 超分**才够 1080p。

**H3 出片后必做**：抽 5-8 帧做质检（构图/人物数/背景/文字），不要只看首帧。

---

## 3. 超分：整片超分会崩 ComfyUI，必须按幕拆段

**现象**：一条 5 分钟成片直接丢 SeedVR2 → 显存爆 / 队列卡死 / 跑一半进程消失。

**改法**：
- 按幕（或按 30-60s）切成 4 段，逐段超分，最后 ffmpeg concat。
- 每段跑完 `nvidia-smi` 确认显存回落；不回落就重启 ComfyUI 再跑下一段。
- SeedVR2 参数：`batch_size=33`、`resolution=1080`、`temporal_overlap=3`；
  模板里 **必须删 `JoinImageWithAlpha` 节点**（alpha 必填，不删必报错）。

---

## 4. 背景偏好：干净空旷（麦昆休息区教训）

**现象**：H3 / Qwen 三参考自行往背景里补轮胎堆、油桶、杂物、路障，画面脏。

**改法**：
- prompt 里**显式否定**：「无轮胎堆、无油桶、无杂物、无散落道具、地面干净空旷」，
  只写「干净的空地」不够，模型会自己加。
- 生成后**必须抽帧检查**，不要凭 prompt 认为没问题。
- 休息区/赛前集结这类场景，参考图本身就要是空旷的，否则三参考会继承杂乱元素。

---

## 5. 人工审核纪律（最重要的一条，违反会白跑一整集）

**规矩**：每个阶段产出（剧本 / 分镜 / 角色卡 / 背景 / 场景源图 / 视频 / 成片粗剪）
都**停下等用户明确说「通过 / 可以 / 继续」**，才进下一步。绝不自动连跑。

- 用户原话：「记住步步要人工审核」。
- 成片先出 736×416 粗剪预览给用户看（「合并起来我先看看效果」），
  确认后才做 1080p 超分。
- 审查方式：图片用户在 Windows ComfyUI 界面直接看（不要下载后发给他）；
  视频用户会要求发过来。
- 审图分两步：① 助手用本地 Qwen3.5 提示词反推自审 → ② 用户人工复审。两步都过才继续。

---

## 6. 状态管理：tracker.json 是唯一真相源

**位置**：`/home/pi5/media_tracker/tracker.json`

**规矩**：
- 成片归档 NAS 成功后，**立刻**写入 tracker（不是等发布）。
- 字段：`id / name / file / nas / douyin / sph / xhs / note / updated`。
- 同一 `id` 先删再插，保证幂等。
- **未核实的平台字段不得乐观标 yes**（宁可 no）。
- 平台发布与制作解耦：制作到「归档 + 写 tracker」结束；发布走独立的 publishing skill。

---

## 7. 长任务：中途报进度，失败直接说

- 超分 / H3 批量这类长任务（>10 分钟），每完成一段报一句进度（用户会主动问「卡住了吗」）。
- 夜间全自动批处理遇问题：**直接发消息报错**，不要等第二天再长篇总结。
- 失败要报真实原因（哪个节点、什么报错），不要用「好像成功了」含糊过去。

---

## 8. 显存与进程卫生

- llama-server（Qwen3VL 质检，~7GB）、IndexTTS2（~2-3GB）用完**立刻杀进程**，
  否则 ComfyUI 生成时 OOM。
- Wan 2.2 GGUF 双 UNet 跑完仍驻留 VRAM（~28-31GB），`/free` 释放不干净 → **重启 ComfyUI**。
- 提交新任务前先 `nvidia-smi --query-compute-apps=pid,process_name --format=csv,noheader`，
  杀掉非 ComfyUI 的 python。

---

## 9. 发布环节（已从制作管线剥离，另见 publishing skills）

- 三平台（抖音 / 视频号 / 小红书）统一走 ego lite 浏览器，复用真实登录态。
- 只发中文版；`_en_final.mp4` 跳过。
- 小红书：标题 ≤20 中文字；**不勾原创**（勾了会弹「原创须知」挡住发布按钮）；
  上传超过 ~12MB 极易卡死，先 ffmpeg 压到 720p/CRF30。
- 发前必须查重（翻平台笔记列表比对标题关键词）。
- 一条一次独立调用，不要 for 循环批跑（会无声退出）。
- 详见 `ego-lite-publishing` / `douyin-publishing` / `wechat-channels-publishing` 三个 skill。
