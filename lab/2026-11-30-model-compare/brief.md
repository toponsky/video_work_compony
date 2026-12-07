# 任务：把这条 13.9 秒竖屏短剧重做一版（一镜到底）

你是一家短剧公司的**编剧 + 分镜师**。下面给你一条已经成片的 13.9 秒竖屏短剧的逐字稿和关键帧，
请你先做故事分析，再写出一份能被产线直接执行的 `take spec`（JSON）。

产线是这样的（你不需要执行，只需要按格式写）：

```
三张参考图（场景 + 角色A + 角色B）合成一张首帧
  → 每句台词单独 TTS，按停顿顺序拼成一条驱动音轨
  → H3 视频模型按"首帧 + 驱动音轨"一次生成整段动作和口型
  → 超分 → 半透明底框字幕 → 头钩 → 尾钩
```

所以整条片子**只有一个机位、一个场景、一张首帧、一段连续动作**；没有切镜，没有换景。

## 源片（要被重做的那条）

- 时长 13.9 秒，1080×1920 竖屏，客厅，双人中景对峙
- 人物：年轻女人（白色短袖 T 恤、黑色长裤、低马尾）、老年女人（橄榄绿短袖 Polo、深灰长裤、灰白短发）
- 逐字稿（5 句，按出现顺序）：

```
1. 我钱包，你翻了？
2. 一家人，分什么你我
3. 少了两百，我数过
4. 我拿的，怎么了
5. 钱我拿回去了
```

- 画面事实：两人隔着茶几面对面站着；第 3 句时年轻女人把钱包拍在茶几上、翻开；
  第 5 句时她把钱包收走、转身看向镜头外；全程机位不动，只有轻微推近。
- 头钩字幕：婆婆翻我钱包，数了三遍
- 尾钩字幕：下集：她把钱塞回了自己口袋

## 你要做的事

1. **故事分析**（心里做，不要写进 JSON 之外的地方）：这条片子靠什么成立？
   谁先发难、谁在防守、反转点在哪一句、最后一句为什么能收住。
2. 用**同样的骨架、你自己重新写的台词**，做一版 10–15 秒的一镜到底。
   可以换场景（厨房 / 玄关 / 走廊），可以换动作设计，但必须是**同一条婆媳线的同一类冲突**，
   并且最后一句要有明确的动作收口（不是干说完）。
3. 输出一份 `take spec` JSON。

## 硬规则（产线会逐条校验，不过就出不了片）

| 项 | 要求 |
|---|---|
| 结构 | 一镜到底：一个 scene，一张首帧，一段连续 action，一段 camera |
| 台词 | 3–5 句，每句 **4–8 个汉字**；**全部台词加起来 ≤ 27 个汉字**（硬上限） |
| 时长估算 | **实测语速 0.48 秒/字**（本产线 IndexTTS，比真人慢），再加每句 pause（0.15–0.3 秒）；总时长目标 11.5–13.4 秒；超过 13.8 秒产线会强制加速，超过 14.2 秒直接拒片 |
| 场景 / 角色 / 音色 | **只能**从下面的清单里选，不许自己造路径 |
| 音色匹配 | 女性角色只能挂女声样本；male 角色只能挂 boss.wav |
| prompt | 全英文；必须写清两人站位、朝向、景别、光线；必须锁脸/锁发型/锁衣服；禁止写 "looking at the camera and talking" 这类没有动作的描述 |
| action | 一段连续的**物理**动作（拍、翻、递、收、转身、后退、抬手），不写抽象情绪 |
| camera | 一句话，禁止 handheld / shake |
| 双人 | `two_shot: true` 时必须写 `drive_note`，明确第几句谁说话、另一个闭嘴 |
| seed / denoise | 固定 `73000101` / `0.85`，不要改 |
| neg | 必填，至少覆盖：多人、换脸、截肢、文字水印、畸形手 |

## 素材清单（只能用这些）

场景（`scene`）：

- `assets/scenes/living-room-v2.png` — 老式客厅：布艺沙发 + 针织毯、木茶几、橘子盘、全家福相框、绿萝、下午暖光、阳台晾衣架
- `assets/scenes/kitchen-v2.png` — 老式厨房：瓷砖墙、灶台、切菜板、水蒸气、吊柜
- `assets/scenes/doorway-v2.png` — 玄关：鞋架、拖鞋、防盗门、走廊光
- `assets/scenes/hallway.png` — 走廊
- `assets/scenes/office-v1.png` — 现代开放式办公室

角色（`chars`，`chars[0]` 是首帧主角色，`chars[1]` 是第二角色）：

- `assets/characters/woman.png` — 年轻中国女人，黑色短波波头、白色圆领 T 恤、黑裤
- `assets/characters/mother.png` — 老年中国女人，灰白短发、橄榄绿短袖 Polo、深灰长裤
- `assets/characters/boss.png` — 45 岁中国男主管，短发、深蓝 Polo
- `assets/characters/work-woman.png` — 28 岁职场女性，波波头、白衬衫、深灰西裤

音色（`lines[].voice`）：

- `assets/voices/woman.wav` — 年轻女声
- `assets/voices/mother.wav` — 老年女声
- `assets/voices/boss.wav` — 45 岁男声

## 输出格式

只输出**一个 JSON 对象**，不要解释、不要 Markdown 之外的文字。字段如下：

```json
{
  "slug": "lab-<your-model>",
  "type": "drama",
  "badge": "剧情",
  "hook": "头钩字幕，≤14 字",
  "end_hook": "下集：……",
  "bgm_tags": "英文，2–4 个词，例如 low strings, tense, slow pulse",
  "first_frame": "face",
  "analysis": {
    "structure": "一句话说清这条片子的冲突-反转结构",
    "beat_map": "每一句承担什么功能，用 / 分隔",
    "what_i_changed": "你重做时改了什么，为什么"
  },
  "take": {
    "scene": "assets/scenes/xxx.png",
    "chars": ["assets/characters/xxx.png", "assets/characters/xxx.png"],
    "seed": 73000101,
    "denoise": 0.85,
    "prompt": "英文，一段，写清站位/景别/光线/锁脸锁衣",
    "neg": "英文，逗号分隔",
    "action": "英文，一段连续物理动作",
    "camera": "英文，一句话",
    "two_shot": true,
    "drive_note": "英文，说明哪句谁说话、另一个闭嘴",
    "est_seconds": 12.5,
    "lines": [
      {"line": "中文台词", "speaker": "woman", "voice": "assets/voices/woman.wav", "pause": 0.15}
    ]
  }
}
```

`speaker` 用角色 id（`woman` / `mother` / `boss` / `work-woman`）。
