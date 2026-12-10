# 《明天会更好吗》首帧修复第二批（5 张，MV 组 00:22）

**问题**：s02/s04/s06/s07/s09 是「另一个人」（脸更宽、胡茬更重、显老 5–8 岁），与 s01/s03/s05/s08/s10 的年轻干净版不是同一人。
**要求**：全部 `--ref assets/characters/mingtian-man.png`，`--size 1024x1536`，出图后 `--crop` 到 864×1536。

prompt 末尾**必须**固定带这句（一字不许改）：

```
same face as the reference image, identical facial features, clean-shaven jaw with only faint stubble,
same eye shape, same hairline, do not age him, no beard, no moustache
```

| 首帧 | 场景 | 景别 | 完整 prompt（前缀） |
|---|---|---|---|
| s02 | 深夜办公室 | 胸上 | `chest-up shot of a Chinese man in his early 30s, short messy black hair, dark grey zip hoodie, holding a handheld microphone at chest height, singing into camera, dark office at midnight with monitors glowing and moon over city skyline behind him, photorealistic, subject centered, empty sides, no text, no watermark` |
| s04 | 医院走廊 | 胸上 | `chest-up shot of the same Chinese man in his early 30s, short messy black hair, dark grey zip hoodie, holding a handheld microphone, singing into camera, quiet hospital corridor with white fluorescent light and empty waiting chairs behind him, photorealistic, subject centered, empty sides, no text` |
| s06 | 出租屋（夜） | 胸上 | `chest-up shot of the same Chinese man in his early 30s, short messy black hair, dark grey zip hoodie, holding a handheld microphone, singing into camera, small rental room at night with a single warm desk lamp and peeling wall behind him, photorealistic, subject centered, empty sides, no text` |
| s07 | 地铁车厢 | 胸上 | `chest-up shot of the same Chinese man in his early 30s, short messy black hair, dark grey zip hoodie, holding a handheld microphone, singing into camera, inside a subway car with handrails and blurred passengers behind him, cold fluorescent light, photorealistic, subject centered, empty sides, no text` |
| s09 | 天台夜景 | 胸上 | `chest-up shot of the same Chinese man in his early 30s, short messy black hair, dark grey zip hoodie, holding a handheld microphone, singing into camera, on a rooftop at night with laundry lines and a sea of city lights behind him, photorealistic, subject centered, empty sides, no text` |

**判据**：出图后把 5 张与 s01 并排给我看；**同一张脸才继续渲**，否则再调 prompt 重出（单张 $0.044，最多 3 次）。
