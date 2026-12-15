# 阻塞项：YouTube 上传（2026-12-15 00:15）

**结论三句**：**工具在**（`sau` + 新 wrapper）｜**缺登录**（cookies 空，11-12 后没登过；采集 token 只读）｜**缺 yt 接线**（08:30 后改）。

| 项 | 事实 |
|---|---|
| 工具 | `~/sau/.venv/bin/sau youtube upload-video --account creator`（`--check/--login/--upload-video` 三个子命令） |
| 我们的封装 | `scripts/publish_youtube.py`（2026-12-15 00:10 新建；`--check` 未登录 rc=2；未登录一律 `YT_LOGIN_REQUIRED`，不尝试登录/扫码） |
| 登录态 | `sau youtube check --account creator` → **invalid**；`cookies/youtube_uploader/` 空（11-12 后未登录） |
| 采集 token | scope = `youtube.readonly` + `yt-analytics.readonly` → **能读不能上传** |
| 断裂点 | `scripts/publish_platform.py` 里 `CFG["yt"]["js"] = "yt_publish.js"` **文件不存在** → 即使登录也会断；需把 yt 分支改调 `publish_youtube.py`（**08:30 后做**，发布前夜不改上传路径） |
| 历史 | 12-10 是我们把 YouTube 停发（policy disabled）；12-13 解禁，但**并不是"没接过"**，是没有登录 |

**影响**：长口播（8.5 分钟）做出来、审完、存好后 **只能发国内三平台，发不出 YouTube**；**不阻塞制作**。
**解除条件**：① 在浏览器登录一次（Owner/IT：`sau youtube login --account creator`，遇密码/2FA 停下问 Owner，不许猜、不绕 2FA）② 08:30 后接 yt 分支（开发部）。
