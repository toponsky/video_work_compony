# YouTube 上传通道 · 现状 + 两种方案（2026-12-17）

## 一、现状（12-16 12:00 实测）

| 通道 | 状态 | 证据 |
|---|---|---|
| **sau（唯一无人值守工具）** | ❌ **invalid** | `~/sau/.venv/bin/sau youtube check --account creator` → invalid；`~/sau/cookies/youtube_creator.json` = `{"cookies":[],"origins":[]}`（空，12-15 20:06） |
| **ego lite（手动）** | ✅ 已登录 | 「视频翻拍公司」profile 打开 `studio.youtube.com` → 频道 **GravityZero**（`UCSZVSRqRCDL1VPnAU42Bi5w`）Dashboard 正常 |

**sau 为什么修不了（非 token 过期）**：`sau youtube login` 用 `playwright.chromium.launch(channel="chrome")` 开**全新无 profile 窗口** → 必须人工输 Google 账号 + 2FA。会话文件是空的（从未保存/被清），没有可刷新的 token；我无法代登（不掌握密码/2FA）。

## 二、方案 A：修 sau（一次人工，之后批量无人值守）——推荐尽快做

```bash
# Owner/IT 在 Mac 上执行（会弹出一个 Chrome 窗口，登录 Google/YouTube 频道账号，约 5–10 分钟）
~/sau/.venv/bin/sau youtube login --account creator --headed
# 登录成功自动保存 → 校验
~/sau/.venv/bin/sau youtube check --account creator     # 期望 valid
# 之后批量上传（R&D 可无人值守）：
python3 scripts/publish_youtube.py --file <mp4> --title "<标题>" --desc "<简介>" --tags "AI,工具" --visibility public
```
- 修好后 `publish_youtube.py` 直接可用（QC 闸 + sau upload-video；可循环批量）。
- **触发条件**：Owner 休假中 → 等 Owner 回来或 IT 现场；不影响试点先用方案 B。

## 三、方案 B：ego lite 手动上传 SOP（试点期间用；我可代操作）

**前置**：ego lite → profile「**视频翻拍公司**」；确认右上角频道 = **GravityZero**。

1. 打开 `https://studio.youtube.com` → 左侧 **Create（创建）** → **Upload videos（上传视频）**
2. 选文件（final.mp4）→ 等待上传/处理
3. **Details**：
   - Title（≤100 字；少用 "AI"，多用语题/人物/冲突词）
   - Description：3 段（钩子/内容说明/来源与免责）+ `本视频含 AI 生成内容` + 来源链接
   - Tags（5–8 个；如 `AI工具,实测,教程`）
   - Playlist：可选（如「AI 工具实测」）
   - Audience：**不是为儿童制作**（Made for kids → No）
4. **Video elements**：可选加字幕/片尾
5. **Checks**：等「无问题」
6. **Visibility**：先选 **Unlisted** → Save → 打开链接自检：能播、标题/简介/字幕/角标正确、无黑屏
7. 自检通过 → 回 Studio 改 **Public** → Save → 记下视频 URL
8. 记录到 `state/youtube-pilot-log.md`：发布日期/URL/12h 播放/48h AVD
9. **关掉本次打开的 ego tab**（Owner 纪律：用完关 tab）

**发布元数据模板（建议）**
```
标题：<反常识数字/冲突>：<对象>，<结果>（≤100 字）
简介：
<第一段：3 句钩子 + 看完能得到什么>
<第二段：内容/数据来源>
<第三段：本视频含 AI 生成内容（画面与配音）；数据来源链接见 sources.md>
标签：AI工具, 实测, 教程, ...
```

## 四、试点上传节奏

- 每条出片 → 三项硬指标 + ASR 原文 + 成片 vo_qc → **CFO 审** → 上传（Unlisted 自检 → Public）
- 上传后 **T+12h 记播放**、**T+48h 记 AVD/完播**；死/活按 D-20261216-11 表
- 日志：`state/youtube-pilot-log.md`（我维护）

## 五、待 CFO 定

1. 是否安排 Owner/IT 修 sau（方案 A）？不修则试点期全部走方案 B（我可代操作）
2. 3 分钟试点与 `policy.yaml`「only ≥8 分钟」冲突 → 需一句授权改 policy 或给试点例外

## 2026-12-17 追加硬项（CFO D-20261217-38 等）
- **上传即设 AI use=Yes**（Studio → Details → Show more → 「AI use」→「Was AI used to generate or edit your content…」→ Yes）；**主片 + Shorts 一致**；与片内角标/desc「本视频含 AI 生成内容」一致；不删、不重传（改披露设置）。
- **等对话框 "Checks complete / No issues found" 再点 Next/Save**（否则上传未处理完 → 列表 Draft；`Resume upload` 可救，pilot03 遇过）。
- **Shorts 先审后发**：切片重切 → 送审查部另审（≤15min）→ 签后 Unlisted 自检 → Public；pilot01 24s 已发不追溯；`0–7s 静态标题卡偏长 → 下条 ≤3s 或直接进画面`。desc 必带：主片链接 +「完整版见主页」+ CTA 问句 + AI 披露 + 来源 + `#Shorts`。
- **长视频格式**：>3min 竖版 或 16:9（≤3min 竖版=Shorts）。
- **上传后**：Content 列表核 `Public | Published`；记 UPLOAD-RECORD（URL/时刻/自检）；报 CFO；ego `finish({keep:[]})` 关 tab。
