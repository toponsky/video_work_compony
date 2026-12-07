# notes · 动物界蹦迪 v0（anim01）

## 成品

| 文件 | 说明 |
|---|---|
| `out/final-trend.mp4` | **主版**：15 s / 1080×1920 / 热歌《Pa Pa Pa 云南打跳》remix / 9.5 MB / 峰值 −1 dB |
| `out/final.mp4` | 对照版：同画面，ACE-Step 本地原创 128 BPM EDM（合规兜底） |
| `content/output/anim01/final.mp4` | 主版副本（产线标准位置） |

## 参数

| 项 | 值 |
|---|---|
| 画面 | 704×1280 出片 → 1080×1920 交付；24 fps；4 段 × 3.75 s（128 BPM 下 2 小节） |
| 出歌（对照版） | ACE-Step 1.5 turbo，128 BPM，12 s，8 步 |
| 出图 | H3 image，6 步，832×1216，2 张/次 |
| 出片 | H3 audio_drive `--exact`，704×1280，136 帧 = 5.667 s/镜 |
| 合成 | ffmpeg concat + ASS（Songti SC，PlayRes 1080×1920） |

## BGM 来源（版权风险 Owner 已明示承担，见 `state/decisions.md` D-20261203-12）

- 曲目：《Pa Pa Pa 云南打跳》×《Like I Love You》remix（2026 抖音/TikTok 热曲）
- 榜位：QQ 音乐电音榜 2026_49 第 1（`pa pa pa 云南打跳 (DJ打碟版)`）
- 音源：YouTube `wfq-C7Yt7P4`（yt-dlp 取 360p 音轨）
- 处理：实测 130.4 BPM → `atempo=0.9816` 对到 128 BPM → 卡点落在 3.75 s / 7.5 s / 11.25 s
- 原文件：`audio/src-papapa-云南打跳.wav`

## 机时（实测）

| 步 | 秒 |
|---|---|
| 5 只 3D 群像静帧 | 10 |
| 熊猫 3D 静帧 | 249（含前序排队） |
| 群像蹦迪 5.7 s | 349 |
| 熊猫 solo 5.7 s | 344 |
| 合成 ×2 版 | 120 |
| **合计** | **≈ 18 分钟 GPU** |

## 已知问题

1. 动作幅度偏温和（摇摆为主），不是「甩头蹦跳」
2. 雪地有轻微滑步；固定机位下看得出
3. 群像与 solo 的镜头会轻微漂移（H3 自带）
4. 4 段结构在系列里会重复，需要第 2、3 条换主角/换钩子

## 下一步

1. #2 泰迪主角（渲染中）；#3 反转版（4 只跳、1 只不动 → 突然最猛）
2. 排期：歌曲线保 09:00，动物线占 12:30 或 18:00 slot（待 Owner 确认）
3. 发布后看 8 秒留存 ≥35%、转发 ≥3

## #2（泰迪主角）

- 群像：`stills/group3d-b_2.png`（泰迪改成垂耳卷毛狗，和 solo 角色对得上）→ `clips/group3d-b-dance.mp4`
- solo：`stills/teddy3d_2.png` → `clips/teddy3d-dance.mp4`（驱动音频换成热歌 128 BPM 段 `vo/trend6.wav`）
- 成片：`out/final-trend-2.mp4`（15 s / 11.9 MB）→ `content/output/anim02/final.mp4`
- 文案：动物界蹦迪大赛 → 泰迪：我练了三年 → 谁才是 C 位？→ 你投谁？

## #3（45 s 群舞 → 5 只 solo → 群舞）Owner 2026-12-03 16:17 定结构

- 时间线：24 小节 @128 BPM → 开场群舞 3.75 s + 5 只各 7.5 s + 收尾群舞 3.75 s = 45 s
- solo 出片：7.79 s/段（187 帧，17 的整数倍），5 段共 ≈ 48 min GPU（panda 首跑遇 ComfyUI 重启超时，重启后补跑）
- 字幕：左上「名字牌」样式（BorderStyle=3 半透明底），避免压脸；AI 标识左下
- 成片：`out/final45.mp4`（45.0 s / 34.9 MB / 1080×1920 / 峰值 −1 dB）→ `content/output/anim03/final.mp4`
- 台词：熊猫「C 位我先站了」/ 小虎「猛虎下山」/ 橘猫「干饭第一名」/ 狸花「高冷一姐」/ 泰迪「我练了三年」

## #4（电影级 3D 重制，Owner 2026-12-03 17:24 选定 group3d-c_2）

- 风格：电影级 3D 动画角色（大脑袋、眼神高光、平滑立体毛发、次表面散射、轮廓光+浅景深），替代原「毛绒玩具感」B 版
- 定妆：`stills/c-{panda,tiger,orange,tabby,teddy}_2.png`（都以 `stills/group3d-c_2.png` 为参考图生成，保证同一套造型）
- 出片：`clips/c-group.mp4` + `clips/c-{panda,tiger,orange,tabby,teddy}.mp4`，5 段各 7.79 s，共 ≈ 50 min GPU
- 成片：`out/final45c.mp4`（45.0 s / 36.2 MB / 峰值 −1 dB）→ 覆盖 `content/output/anim03/final.mp4`
- 旧 B 版留档：`out/final45-b-plush.mp4`
- 封面：`out/cover.jpg`（1080×1440，标题 + 谁才是 C 位）
