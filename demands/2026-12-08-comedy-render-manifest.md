# 渲染清单 · 《今天又没做到》P0 两条（v1 需求单对应）

> 对应 `demands/2026-12-08-comedy.md` v1。开发部只交付 **spec + 首尾帧静帧规格 + 本清单**；成片由生产会话渲染（`state/production.yaml` render_owner）。

> 形态由开发部定：**2 镜 × 7.8 秒 = 15.6 秒**，tela 25 步、首尾帧驱动、原生中文口播；片头 1.2s「今天又没做到」+ 左下角「AI 生成」。


## 20261208-c01b-diet-short《减肥第一天》

- spec：`content/2026-12-08/20261208-c01b-diet-short.json`（2 镜 × 7.8s = 15.6s）
- 台词：第一天，先称称？ / 就一口…拖鞋也算重量，那再来一口。
- 目标槽位：12-08 09:00（A/B 对照已发 41 秒版）

**静帧规格（每镜首帧/尾帧各 1 张，864×1536，单人、无文字、无数字）**

- `s01_first`：A medium shot in a small apartment living room. A woman stands on a white digital bathroom scale, facing the camera. She raises one index finger, her other hand holds an open box of lettuce. She looks directly at the camera with determined eyes. The scale's digital display is overexposed and completely unreadable. Background includes a sage green sofa, woven round rug, wooden coffee table, TV cabinet, and a small refrigerator on the right. Static moment, no text, no logos.
- `s01_last`：Same camera angle, medium shot. The same woman still stands on the white digital bathroom scale in the center of the small apartment living room. She places both hands on her hips, looks down at the scale surface with a stubborn, displeased expression. The scale display is overexposed and unreadable. Background shows sage green sofa, round woven rug, wooden coffee table, TV cabinet, small refrigerator on right. Single person, no text, no readable brand.
- `s02_first`：A knee-up shot in a small apartment living room. The woman sits cross-legged on a round woven rug. She holds chopsticks up to her mouth, lifting a large piece of lettuce. Her cheeks are puffed out, mouth full of lettuce. On the floor beside her an open box of lettuce rests on the rug. The sage green sofa is visible behind her, no digital scale in the frame. Static moment, no text, no logos.
- `s02_last`：Same knee-up shot. The woman sits cross-legged on the round woven rug, holding a white slipper in her left hand raised beside her face toward the camera. Her right hand still grips chopsticks. Her mouth is stuffed full of lettuce, cheeks bulging, eyes wide as if questioning whether it counts. An open lettuce container is on the floor, no scale in frame. Background sage green sofa, static moment, no text.

**渲染步骤**：
```bash
# 1) 出 4 张静帧（用上面 4 条 prompt，scene/char 固定）
python3 scripts/qwen_compose.py --scene assets/scenes/comedy-living.png \
  --char assets/characters/comedy-lead.png --prompt "<对应 prompt>" \
  --out content/output/20261208-c01b-diet-short/stills/s01.png --seed 86210101 --w 864 --h 1536
# s01_end.png 用 seed+500；s02 同理
# 2) G0 预审并签核
python3 scripts/still_gate.py --dir content/output/20261208-c01b-diet-short/stills --sign 开发部
# 3) 出片（首尾帧驱动）
python3 scripts/tela_shot.py --spec content/2026-12-08/20261208-c01b-diet-short.json --steps 25 --concat --wait-lock 3600
# 4) 收尾：片头「今天又没做到」1.2s + 左下角「AI 生成」，裁到 15.6s，1080×1920
```
- 验收：15±1 秒；2 镜各 ≥6 秒；whisper 与台词一致；单人、无文字、无数字；motion 对白档 ≥1.0（破功镜尽量 ≥4.0）

## 20261208-c02b-weekend《周末计划》

- spec：`content/2026-12-08/20261208-c02b-weekend.json`（2 镜 × 7.8s = 15.6s）
- 台词：爬山，逛街，看电影？ / 算了，明天再去吧。
- 目标槽位：12-08 12:30

**静帧规格（每镜首帧/尾帧各 1 张，864×1536，单人、无文字、无数字）**

- `s01_first`：A medium shot in a small apartment living room. The woman sits on a sage green sofa, holding up a folded white paper with both hands, displaying it to the camera. The paper is completely blank, no writing or print. Her eyes are bright and excited. Around her are a round woven rug, wooden coffee table, TV cabinet, and small refrigerator on the right. Single person, static moment, no text, no readable brand.
- `s01_last`：Same camera angle, medium-wide shot. The woman stands by the apartment door, one hand resting on the door handle, the other hand holding a pair of sneakers down at her side. She looks back over her shoulder at the camera, as if ready to head out. The living room is visible with sage green sofa, wooden coffee table, round rug, and small refrigerator. Single person, static moment, no text, no readable brand.
- `s02_first`：A wide shot in a small apartment living room. The woman is sunk deep into the sage green sofa, one hand holding a smartphone up in front of her as if scrolling. The phone screen is completely overexposed and blank, no visible content. Her other arm hangs limp at her side. The wooden coffee table, round woven rug, TV cabinet, and small refrigerator are visible. Static moment, no readable text, no logos.
- `s02_last`：Same wide shot. The woman is nestled deep in the sage green sofa, a blanket pulled up to her chest. One hand rests on the sofa armrest in a satisfied gesture. Her body is curled slightly deeper into the cushions. Her expression is relaxed and content, conveying a tomorrow feeling. The living room includes wooden coffee table, round woven rug, TV cabinet, small refrigerator. Single person, no text, no readable text.

**渲染步骤**：
```bash
# 1) 出 4 张静帧（用上面 4 条 prompt，scene/char 固定）
python3 scripts/qwen_compose.py --scene assets/scenes/comedy-living.png \
  --char assets/characters/comedy-lead.png --prompt "<对应 prompt>" \
  --out content/output/20261208-c02b-weekend/stills/s01.png --seed 86220101 --w 864 --h 1536
# s01_end.png 用 seed+500；s02 同理
# 2) G0 预审并签核
python3 scripts/still_gate.py --dir content/output/20261208-c02b-weekend/stills --sign 开发部
# 3) 出片（首尾帧驱动）
python3 scripts/tela_shot.py --spec content/2026-12-08/20261208-c02b-weekend.json --steps 25 --concat --wait-lock 3600
# 4) 收尾：片头「今天又没做到」1.2s + 左下角「AI 生成」，裁到 15.6s，1080×1920
```
- 验收：15±1 秒；2 镜各 ≥6 秒；whisper 与台词一致；单人、无文字、无数字；motion 对白档 ≥1.0（破功镜尽量 ≥4.0）

---

# P1 两条（12-09）

> 同一形态：2 镜 × 7.8s = 15.6s，tela 25 步、首尾帧驱动、原生口播；片头「今天又没做到」+ AI 标识。


## 20261208-c03b-midnight《半夜偷吃》

- spec：`content/2026-12-09/20261208-c03b-midnight.json`（2 镜 × 7.8s = 15.6s）
- 台词：半夜了，就喝口水？ / 我在喝水，真的。
- 目标槽位：**12-09 09:00**

**静帧规格（864×1536，单人、无文字、无数字）**

- `s01_first`：Late night, she stands before an open refrigerator, one hand gripping the door edge, the other holding up a single clear bottle of mineral water, index finger raised toward camera in a playful vow. Fridge interior light spills cool white across her face; living room dim, sage green sofa and woven round rug faintly visible. No readable packaging. Static moment.
- `s01_last`：Same camera position. She stands before the open fridge, one hand still resting on the door, the other now holding a white bowl piled high with plain rice and vegetables, her eyes glancing toward the camera with a guilty, sheepish expression. Fridge light casts cool white across her face and the bowl, long shadows in the dim apartment living room around sage green sofa and woven round rug. No readable text.
- `s02_first`：She sits cross-legged on the woven round rug, holding a white bowl in one hand and chopsticks in the other, lifting a large bite of rice and vegetables toward her mouth. Her cheeks bulge, eyes roll upward in a caught-in-the-act panic. Warm lamp light from the side, sage green sofa and wooden coffee table nearby, no other person in frame. Static single moment.
- `s02_last`：Same camera position. She raises a white bowl to cover half of her face, eyes peeking above its rim; her other hand holds up a mineral water bottle toward the camera as if to say she is only drinking water. The bowl is empty, no food visible; dim living room with woven round rug, fridge light behind. Static single moment.

**卡点提示**：半夜那条——冰箱里若有包装盒，需确认没有品牌/文字；早起那条——手机屏必须过曝、无数字。

## 20261208-c04-run《早起跑步》

- spec：`content/2026-12-09/20261208-c04-run.json`（2 镜 × 7.8s = 15.6s）
- 台词：六点，跑五公里？ / 睡眠也是运动。
- 目标槽位：**12-09 12:30**

**静帧规格（864×1536，单人、无文字、无数字）**

- `s01_first`：Early morning, she sits on the edge of her bed in the apartment living room corner, holding a pair of white running shoes up toward the camera with both hands, her expression determined and eager. Soft cool daylight from the window, rumpled bedding, sage green sofa and TV cabinet softly blurred behind. No one else in frame, static single moment.
- `s01_last`：Same camera position. She pauses halfway through putting one running shoe on, one hand pressing the heel, torso upright with one knee raised, head lifted toward the camera with a steady determined gaze. Soft morning light from the side, bed edge, woven round rug, sage green sofa and TV cabinet in simple living room background. Static single frozen moment, no one else visible.
- `s02_first`：She lies back under the blanket, one hand pressing an alarm phone against the pillow, screen overexposed blank white, head sinking deep into the pillow, only one eye visible above the cover. Dim early morning light in the small apartment living room, bed corner, sage green sofa and TV cabinet in shadow. Static single frozen moment, no one else visible.
- `s02_last`：She lies with the blanket pulled up to her chin, the alarm phone face down on the pillow beside her, eyes closed, a deeply satisfied expression of giving up. Soft cool daylight grows brighter, bed in living room corner, woven round rug near bed, sage green sofa in background. Static single frozen moment, no one else visible, no readable text.

**卡点提示**：半夜那条——冰箱里若有包装盒，需确认没有品牌/文字；早起那条——手机屏必须过曝、无数字。
