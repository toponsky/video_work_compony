# 发布通道

> 现状：小红书已打通（MCP），其余三平台待接。任何发布动作前先读 `company/04-acceptance.md` 与 `company/05-risk.md`。


## 0. 发布铁律（2026-11-24 Owner 定）

1. **不用 MCP 发布**。MCP 登录与调用不稳定，只用于读数据（如需）。
2. **一律用 ego lite 发布**（Profile 2「Yiming」，已登录四平台）。
3. **一天只发一个平台，每个平台 4 条**（搞笑/时事热点/流行歌曲/剧情 各 1），不得超量。
4. 平台轮换：抖音 → 小红书 → 视频号 → YouTube → 循环。
5. 同一天不在同一平台重复发同类内容。

## 1. 小红书（已验证）

| 项 | 值 |
|---|---|
| 服务 | `xiaohongshu-mcp` v2.0.0 |
| 地址 | `http://127.0.0.1:18060/mcp`（Mac mini 上） |
| 启动 | `~/xhs-run/xiaohongshu/xiaohongshu-mcp-darwin-amd64 -port :18060 -bin "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"` |
| 登录态 | 已登录：**明天无云**（2026-11-23 验证） |
| cookie | `~/xhs-run/xiaohongshu/cookies.json` |

### 工具

| 工具 | 用途 |
|---|---|
| `check_login_status` | 查登录态 |
| `get_login_qrcode` | 取二维码（base64）扫码登录 |
| `delete_cookies` | 重置登录（之后必须重扫） |
| `publish_content` | 发图文：`title` `content` `images[]` `tags[]` `visibility` `is_original` `schedule_at` `products` |
| `publish_with_video` | 发视频：`title` `content` `video`(本地绝对路径) `tags[]` `visibility` `schedule_at` |
| `search_feeds` / `list_feeds` / `get_feed_detail` / `user_profile` | 选题与竞品调研 |
| `like_feed` / `favorite_feed` / `post_comment_to_feed` / `reply_comment_in_feed` | 互动（慎用，账号安全） |

### 调用方式（MCP over HTTP，JSON-RPC）

```python
POST http://127.0.0.1:18060/mcp
Header: Content-Type: application/json
        Accept: application/json, text/event-stream
        Mcp-Session-Id: <initialize 返回的 header>
1) initialize  → 拿 Mcp-Session-Id
2) tools/call  {"name":"publish_with_video","arguments":{...}}
```

注意：缺 `Accept` 头会返回 400；`video` 必须是 **Mac mini 本地绝对路径**（MCP 的浏览器在本机读文件）。

### 登录 / 掉线处理

1. `check_login_status` → 若未登录
2. `get_login_qrcode` 拿二维码 → 用小红书 App 扫
3. 仍失败则 `delete_cookies` 后跑 `~/xhs-run/xiaohongshu/relogin.command` 重扫

## 2. 抖音 / 视频号 / YouTube（ego lite，已登录）

| 平台 | 发布地址 | 登录 profile | 状态 |
|---|---|---|---|
| 小红书 | `https://creator.rednote.com/publish/publish` | Profile 2「Yiming」 | ✅ |
| 抖音 | `https://creator.douyin.com/creator-micro/content/upload` | Profile 2「Yiming」（Default 也有） | ✅ 已确认「作品发布」页 |
| 视频号 | `https://channels.weixin.qq.com/platform/post/create` | Profile 2「Yiming」 | ✅ |
| YouTube | `https://studio.youtube.com` | Profile 2 / Default | ❌ 上传页无文件输入（账号无频道），暂不可用 |

> 2026-11-23 起：四个平台的登录态统一在 **Profile 2「Yiming」**。Default 保留抖音/YouTube 作为备用。

### 关键坑

1. **小红书海外访问是 `rednote.com`**，不是 `xiaohongshu.com`；创作中心是 `creator.rednote.com`。用错域名会一直跳登录页。
2. ~~登录态分散在不同 ego profile~~ → 已统一到「Yiming」。
3. **通知权限弹窗会锁住任务空间**：ego 弹出「通知权限」提示时，agent 会被阻断，需要人点掉后用 `takeOverTaskSpace(spaceId)` 恢复。建议在 ego 设置里对常用站点一次性允许/拒绝。
4. 用 `ego-browser nodejs`（无 profileId 参数）走默认 profile；指定 profile 用 `taskSpace(name, { profileId: "Profile 2" })`。

## 3. 发布前检查（硬性）

- [ ] 审查单结论为「通过」（`05-review.md`）
- [ ] 成片参数符合 SOP（竖屏 1080×1920，时长达标）
- [ ] 标题 ≤ 20 字，话题 3–5 个
- [ ] AI 生成标识已设置
- [ ] 原创声明与内容类型匹配（解说/翻拍不声明原创）
- [ ] 发布记录写入 `projects/<id>/06-publish.md` 与 Pi `/publish`

## 7. 统一发布脚本（2026-11-24 新增）

```bash
# 视频号
python3 scripts/publish_platform.py sph --file a.mp4 --title "标题" --desc "描述" --short "短标题"

# 抖音
python3 scripts/publish_platform.py dy --file a.mp4 --title "标题" --desc "描述"

# YouTube（当前不可用：NO_FILE_INPUT）
python3 scripts/publish_platform.py yt --file a.mp4 --title "标题" --desc "描述"
```

底层复用 `~/Documents/deepseek-harness/default-workspace/xhs-flow/` 的 ego 发布器（支持 shadow DOM、上传进度、回查确认）。
注意：xhs-flow 自带的 04:00 四平台批量任务与本项目「一天一个平台」规则冲突，**不要启用它**。
