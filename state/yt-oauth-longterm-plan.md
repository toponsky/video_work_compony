# YouTube OAuth 长期方案（备份页）— 2026-12-17

## 现状
- 客户端项目：**`data-anaylsys`**（client_id `866018630718-dapra85s5375e91m89mapkqta6h30inb.apps.googleusercontent.com`）
- 授权文件：`~/.config/videostats/youtube-oauth.json`（client secret）；token：`~/.config/videostats/youtube-token.json`（refresh_token，**不入 repo、不打日志**）
- scope：`https://www.googleapis.com/auth/youtube.readonly` + `https://www.googleapis.com/auth/yt-analytics.readonly`
- 2026-12-09 起 refresh_token → `HTTP 400 invalid_grant`（过期/撤销）；OAuth consent screen 仍处 **Testing** → **refresh token 约 7 天过期**
- 采集：`platforms/youtube/collector.js`（读 token 刷新 → 失败则 12-09 起 YouTube 数据停更）

## 长期方案 A（推荐，止住 7 天过期）
**需项目 owner（鸣总）在 Google Cloud Console 操作**：
1. 登录 console.cloud.google.com，选中项目 **`data-anaylsys`**
2. **Google Auth Platform → Audience（OAuth consent screen）→ Publishing status**
3. 点 **Publish app**（Testing → **In production**）
4. 注意：`youtube.readonly` / `yt-analytics.readonly` 属 **sensitive scopes** → 发布会显示「Google hasn't verified this app」并可能要求提交 **verification**（提交/审核需要 owner；未验证的应用可用但有限制）
5. 发布后 refresh_token 不再 7 天过期；重授权只需 Owner 在弹窗过一次通行密钥/密码

## 方案 B（不发布，维持现状）
- 每 **7 天**重新授权一次（Owner 通行密钥/密码）；OAuth 一过期，YouTube 采集停、12h/48h 判点无法执行（12-09→12-17 已停 8 天）
- 成本：每周一次人工；若 owner 不在（假期）→ 数据断（这次就是）
- 建议至少建提醒：到期前 24h 提醒 Owner

## 若需要进一步（评估过、当前不建议）
- **service account + domain-wide delegation**：个人 Gmail 不适用
- **改用 yt-dlp / 另建 API 应用**：需要审计/合规，且上传仍受限；不做

## 当前阻塞（12-17 15:14）
- ego 的 `accounts.google.com` 会话已退出（账号选择页标「已退出账号」；YouTube Studio 本身还能开）→ 重授权卡在 Google **通行密钥/密码** 验证（`challenge/pk/presend`）
- 授权窗已保留：ego space `sph-yt-oauth-hold`（sweep 已加 keep）；回调服务 `localhost:8765` 保留 6h（至 ~21:14）
- 鸣总验证后：页面 →（未验证应用 Continue）→ 授权同意 → 回调写 token → 我跑 `scripts/yt_metrics.py` 验证并回报

## 谁做什么
| 动作 | 谁 | 状态 |
|---|---|---|
| 点 Publish app（Testing→production） | 鸣总（owner） | 待做（12-17 已请裁） |
| 通行密钥/密码验证（OAuth + sau 各一次） | 鸣总 | 待做 |
| 重授权回调 + token 落盘 + yt_metrics 验证 | IT | 待鸣总验证 |
| 7 天到期提醒（若不发布） | IT/值班 | 待建 |
