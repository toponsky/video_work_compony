# 《明天会更好吗》LinSeek 出图清单（MV 组 20:20 出，执行会话执行）

> 规则：`scripts/linseek_image.py --size 1024x1536 --out <path>`，出图后 **crop 到 864×1536**（保留中间 84%，主体居中、两侧留空）。
> 一致性做法：**先出 1 张角色卡，后面 18 张全部用 `--ref 角色卡`**；每批出完自查同脸再进下一批。
> 单价 $0.0444/张，共 19 张 ≈ $0.84。

## 批次 1（20:30–20:45）：角色卡 + 3 张场景卡

```bash
# 1) 角色卡（唯一身份锚点，无 ref）
python3 scripts/linseek_image.py --size 1024x1536 --out assets/characters/mingtian-man.png \
 --prompt "cinematic vertical portrait of an ordinary Chinese man, early 30s, short messy black hair, light stubble, dark grey zip hoodie, black trousers, standing facing camera, weary but calm expression, holding a handheld microphone at chest height, full body head to shoes, plain flat warm grey background, even soft studio light, photorealistic, subject centered, empty space on both sides, no text, no watermark"

# 2) 场景卡：地铁车厢
python3 scripts/linseek_image.py --size 1024x1536 --out assets/scenes/mingtian-subway.png \
 --prompt "cinematic vertical photograph of the interior of a crowded morning subway car, metal handrails and hanging straps, blurred passengers, cold fluorescent light, window reflections of tunnel lights, empty floor space in the foreground center where a person could stand, photorealistic, no text, no watermark"

# 3) 场景卡：出租屋（夜）
python3 scripts/linseek_image.py --size 1024x1536 --out assets/scenes/mingtian-rental-night.png \
 --prompt "cinematic vertical photograph of a small Chinese rental apartment at night, single warm desk lamp, old desk with paperwork and a cheap electric kettle, peeling wall, narrow window with city lights, empty space in the center foreground, photorealistic, no people, no text"

# 4) 场景卡：深夜办公室
python3 scripts/linseek_image.py --size 1024x1536 --out assets/scenes/mingtian-office-night.png \
 --prompt "cinematic vertical photograph of an empty office at midnight, rows of desks with monitors glowing, one desk lamp on, floor-to-ceiling window with moon and city skyline, empty aisle center, photorealistic, no people, no text"
```

## 批次 2（20:45–21:00）：其余 3 张场景卡

```bash
# 5) 早餐摊（清晨）
python3 scripts/linseek_image.py --size 1024x1536 --out assets/scenes/mingtian-breakfast.png \
 --prompt "cinematic vertical photograph of a small street breakfast stall before dawn, steam from a steamer basket, warm hanging bulb, plastic stools, dark street behind, empty space center foreground, photorealistic, no people, no text"

# 6) 医院走廊
python3 scripts/linseek_image.py --size 1024x1536 --out assets/scenes/mingtian-hospital.png \
 --prompt "cinematic vertical photograph of a quiet hospital corridor, white fluorescent tubes, rows of empty waiting chairs, cold clean light, long perspective, empty center, photorealistic, no people, no text"

# 7) 天台夜景
python3 scripts/linseek_image.py --size 1024x1536 --out assets/scenes/mingtian-rooftop.png \
 --prompt "cinematic vertical photograph of a rooftop at night above an old residential building, laundry lines and water tank, distant sea of city lights, cold wind feel, empty center foreground, photorealistic, no people, no text"
```

## 批次 3–5（20:30 起并行，21:45 前出完）：12 张首帧

统一 `--ref assets/characters/mingtian-man.png`，每张 prompt 结构：
`<场景描述> + the same man as the reference image (same face, same stubble, same dark grey hoodie, holding a handheld microphone), singing into camera, <景别>, photorealistic, subject centered, empty sides, no text`

| 首帧 | 场景卡 | 景别 | 对应歌词 |
|---|---|---|---|
| s01 | subway | 全身 | 地铁挤到手机举不高／加班的路灯陪我熬 |
| s02 | office-night | 胸上 | 房租涨得比工资还早／体检报告我拖着不敢瞧 |
| s03 | rental-night | 全身 | 明天会更好吗，谁也不敢答／房租压着肩，家还在很远 |
| s04 | hospital | 胸上 | 天黑了也得往前走／碗里有饭，就还没倒下 |
| s05 | breakfast | 全身 | 父母的电话总说家常／我笑着说最近也挺忙 |
| s06 | rental-night | 胸上 | 房东说下月又要商量／楼下的早餐摊亮着光 |
| s07 | subway | 胸上 | 明天会更好吗，谁也不敢答／房租压着肩，家还在很远 |
| s08 | rooftop | 全身 | 天黑了也得往前走／碗里有饭，就还没倒下 |
| s09 | rooftop | 胸上 | 明天怎么样，没人签保障／先把今天这步，踩稳当 |
| s10 | office-night | 全身 | 明天会更好吗，谁也不敢答／我背着光走，影子有点烫 |
| s11（备） | rental-night | 全身 | 备用，若 s06 特写不满意 |
| s12（备） | breakfast | 胸上 | 备用，若 s05 全身不满意 |
