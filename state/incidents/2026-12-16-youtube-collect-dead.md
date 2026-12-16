# 事故 · YouTube 数据采集从 12-09 起中断（2026-12-16 发现）

**发现**：CFO 2026-12-16 20:00 查 `~/.config/videostats/youtube-token.json`（mtime **12-09 05:04**），用其中 refresh_token 去刷 → **HTTP 400**（refresh token 失效/过期）
→ collector 刷新失败 → 返回 false → **YouTube 数据从 12-09 起没再入库**（`collect.sh` 的 youtube 分支静默失败）。

**影响**：
- 我们报的「YouTube 75 条 / 4,739 播放」是 **12-09 的数**，不是现在的（12-10 → 12-16 全空）。
- **ep1 修复版 12-16 06:02 上 YouTube 后的播放/AVD 我们一条都没采到**（48h AVD 判点 12-18 06:00 仍有效，但判读只能靠 CFO 手动 Studio）。
- **D-20261216-11**（YouTube 新类型长视频试验，判据 12h 播放 <100 / 48h AVD <60s）**缺自动数据源**。

**处置**：
1. **短期（CFO 定 B）**：`scripts/yt_metrics.py` 用 **ego 只读 Studio**（不点按钮）→ 写 `state/youtube-metrics.json`（带 `captured_at`）→ 12h 播放 / 48h AVD 从它取 → kill-list 自动判；**抓不到 → 「未核」，不许猜**。
2. **长期（IT）**：YouTube OAuth 重新授权（Data API + Analytics；scope 已有）→ 一次授权 → API 自动出数（含 AVD）。
3. **教训**：
   - **collect 失败不告警 = 静默停采**：`collect.sh` 的 youtube 分支失败只返回 false，没有「N 天无新数据」的告警 → 加 **数据新鲜度告警**（某平台 >24h 无新行 → 告警）。
   - **token 过期没有可见信号**：`youtube-token.json` mtime 7 天没变应该被看板/心跳发现 → 心跳加「token/collect 新鲜度」检查。
   - 同理族：**「陈旧快照」第 5 例**（此前 pulse / pexels / keepalive / GPU 半桶）。

**复核**：/api/company 的 platforms 只有 sph/xhs/douyin（无 YouTube）→ YouTube 数据不经中台；如需进中台，另加。
