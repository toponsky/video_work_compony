# h3/tela「画面字」根因（2026-12-23 08:50–08:58 实测，开发部；12-23 14:00 前初判）

**结论：不是 refs 数、不是台词长/`<d>`、不是镜长/seed 本身；是 prompt 里「关于屏幕文字的强化/例外句」触发 tela 把台词烧成字幕。**（随机性：换 seed 可能偶不发；但同一 seed 下 prompt 决定）

## 复现实验（GPU 空窗，tela_ref_batch，growup/xq 原 spec 单镜照搬）
| 组 | prompt | seed | 帧 | 画面字 |
|---|---|---|---|---|
| A 原文 | growup s1 原文（含 `No on-screen text except where the shot is a title/ledger screen` / `No on-screen text besides this shot's own screen content.` / 结尾 `No text, no numbers...`）| 88441001（生产 seed） | 72f | **有（「长大天躺」烧在画面中下部）** |
| B 清理 | 删掉 except 例外句 / 删「besides…screen content」/ 删结尾「No text, no numbers…」，只留 inline `No on-screen text, no subtitles, no logo, no watermark, no readable brand names` | 88441001 | 72f | **无 ✓** |
| C 变体 | 只删 except 例外句（保留其余） | 88460003 | 72f | 无（seed 差异） |
| D 短镜 | A 原文但 39f（1.625s） | 88460004 | 39f | 无（seed 差异；不表明长度可控） |
| E 相亲 A | xq s1 原文（开头整段 ALL-CAPS `ABSOLUTELY NO SUBTITLES, NO CAPTIONS, NO ON-SCREEN TEXT, NO ON-SCREEN NUMBERS, NO SIGNS...`）| 88450001（生产 seed） | 67f | **有** |
| F 相亲 A 清理 | 删掉开头 ALL-CAPS 段 + 把警服句改平实 `plain clothes, no uniforms, no insignia`，只留 inline 那句 | 88450001 | 67f | **无 ✓，且无人穿警服** |

- 证据：`/tmp/wordtest2/sheet.png`（A 有/B 无，同 seed 同 refs=3）；`/tmp/wordtest3/c1.png`（xq F 无字+平民）；生产对照组 `content/output/20261224-remake-growup/clips/t01.mp4`（08:05，有「长大天躺」）。
- **refs 假说否证**：A/B/F 均用 3 refs；B/F 无字 → 「2–3 refs 才出字」不成立。
- tela 自带坑 T4（`~/.agents/skills/tela/SKILL.md`）：引号台词会触发字幕；本次 prompt 无引号（已验证 0），属**同族问题：prompt 里出现「画面文字/字幕」的强化词（例外句、ALL-CAPS 否定段）也会触发**。

## 修法（建议 12-23 09:40 前 搞笑组 清 prompt；执行 10:00 起重渲）
1. **删除**：`except where the shot is a title/ledger screen`、`besides this shot's own screen content`、结尾 `No text, no numbers, no lettering, no subtitles on screen, clean frame.`、开头整段 ALL-CAPS（`ABSOLUTELY NO SUBTITLES…Clean frame only.`）。
2. **保留**：主描述里 inline 一句 `No on-screen text, no subtitles, no logo, no watermark, no readable numbers, no brand names.`；警服红线用平实句 `plain clothes, no uniforms, no insignia`（不要大写堆叠）。
3. 时间账：growup 22 镜×~100s≈37min → 10:00 起渲 → 11:00 送审 → 11:40 前签 → **12-24 s4 可保**；相亲 A 27 镜×~80s≈36min → 11:00 起渲 → 13:00 送审 → **12-25 s4 可保**（均需 值班/审查部 改回不空槽）。

## 10:05 追加：清 prompt 后仍 18/20 带字 → 求 主机制（实测，s2 三变体，seed 88441002，72f，2–3 refs）
| 变体 | prompt | 结果 |
|---|---|---|
| V1 原（清后） | s2 含 `Reality beat: None, working hard.` | **带字「力度行」「不」**（=台词，非英文 action） |
| V2 删 beat 句 + 删 `Young girl's big dream…` | beat 0 | **仍带字「力度行」** |
| V3 = V2 + 只留 1 ref（R1） | — | **仍带字「力度行」「不」** |
→ **否证**：① bean 句/英文 action 词（删了照样）；② refs 数（1 ref 照样）；③ 触发只是 prompt 例外句（那只解释 s1）。
→ **新事实**：带字内容 = **台词本身**（「力度行」「不」），像 tela native 在部分镜把 `<d>` 台词烧成字幕。
→ **已验证 无字 路径：h3_audio_drive（首帧/静帧 + VO wav）**：handwarmer 3 镜×5s（有台词）干净、cat 4s 试渲干净；与 tela native 是不同引擎，**建议 对话镜 改 audio_drive**（需 VO wav + 首帧图，图数/成本 +）。
→ 待验（GPU 空，12-24 上午）：① growup s2 用 `h3_audio_drive`（s2 首帧 + 该句 VO wav）；② 同 prompt 改 1.625s（39f）看是否仍带（条1 先例）；③ tela `--ref` 0 个（gudou 先例）看是否仍带。

## 10:17 追加：**同 prompt 走 h3_audio_drive → 0 画面字（可行方案）**
- 命令：`h3_audio_drive.py --image content/output/20261224-remake-growup/refs/R1-growup-woman-f.png --audio content/test/h3/talk1.wav --prompt /tmp/growup_s2_prompt.txt --out /tmp/wordtest_ad/s2_ad.mp4 --w 640 --h 1152 --exact`（growup s2 清后 prompt，含 `<d>` 台词）
- 结果：5.17s / 211s；抽 4 帧 **画面 0 字**（`/tmp/wordtest_ad/sheet.png`）；同 prompt tela native 则烧「力度行」
- 结论：**对话镜 改 `h3_audio_drive`（静帧 + VO wav）为 clean 路径**（handwarmer 3×5s、cat 4s、本测 三证）
- 成本/工时：growup 22 对话镜 首帧 22 张 $0.98 + VO 22 + GPU 22×(~130s)≈48min + 超分/装 20min ≈ **1.3h**；相亲 A 27 镜 首帧 $1.20 + VO 27 + GPU ≈50min ≈ **1.4h**；新系列 5 镜 15s 首帧 $0.22 + GPU ~11min；猫 5 镜 72s 首帧 $0.22 + GPU ~52min
- 建议：**12-24 上午 1 镜 全链 验**（首帧 1 张 $0.0444 + VO 1 + audio_drive 1）→ 过 → growup/相亲 A 改 audio_drive 重做；新系列/猫 直接 audio_drive（先 1 镜验）；顺延位先不改（12-28/12-29）
