# 《还没到站》LinSeek 出图清单（MV 组 2026-12-10 21:25）

> 角色卡**复用** `assets/characters/mingtian-man.png`（不再新出卡，省一张 + 保证同脸）。
> 12 张首帧全部 `--ref assets/characters/mingtian-man.png --size 1024x1536`，出图后 `--crop` 到 864×1536。
> 每张 prompt 末尾固定带：`same face as the reference image, identical facial features, clean-shaven jaw with only faint stubble, same eye shape, same hairline, do not age him, no beard, no moustache`

| 首帧 | 场景 | 景别 | 对应歌词（第 2i-1 / 2i 句） |
|---|---|---|---|
| s01 | 清晨地铁站台 | 全身 | 清晨的地铁刚好错过一班／我把昨天留在上一节车厢 |
| s02 | 车厢内靠窗 | **腰上中景**（原胸上，打回重出） | 路线图贴着掌心微微发烫／下一班风会吹向什么地方 |
| s03 | 城市天桥上 | 全身 | 还没到站，先别下车／广播里的地名还不像家 |
| s04 | 地铁车厢中段 | **腰上中景**（原胸上，打回重出） | 还没到站，先别下车／天窗外面已经亮起来了 |
| s05 | 新城市车站闸口 | 全身 | 拖着行李箱穿过新的闸口／工牌换过几次名字没换 |
| s06 | 便利店门口夜 | **腰上中景**（原胸上，打回重出） | 便利店热饮烫着陌生路口／等路灯亮起继续往前走 |
| s07 | 夜班公交站 | **腰上中景**（原胸上，打回重出） | 还没到站，先别下车／广播里的地名还不像家 |
| s08 | 车窗夜景 | 全身 | 还没到站，先别下车／天窗外面已经亮起来了 |
| s09 | 换乘通道 | **腰上中景**（改景别，未出则按此出） | 离终点还差几次转乘／我把沿途站牌都当成纪念 |
| s10 | 末班车窗边（留白） | 全身 | 车窗上雨痕斜着往后流／还没到站，这一程还没看够 |
| s11 | 备：站台长椅 | **腰上中景** | 备用（s02/s04 不满意时） |
| s12 | 备：夜路路灯 | 全身 | 备用（s05/s10 不满意时） |

**出图命令模板**：
```bash
python3 scripts/linseek_image.py --size 1024x1536 --crop 864x1536 \
  --ref assets/characters/mingtian-man.png \
  --prompt "<场景描述> + chest-up / full-body shot of the same Chinese man in his early 30s, short messy black hair, dark grey zip hoodie, holding a handheld microphone, singing into camera, photorealistic, subject centered, empty sides, no text, no watermark, same face as the reference image, identical facial features, clean-shaven jaw with only faint stubble, same eye shape, same hairline, do not age him, no beard, no moustache" \
  --out content/output/20261211-mv-daozhan/stills/s01.png
```

**纪律**：每 4 张出完拼一次同脸图给我看，**不同脸就停下重出那几张**，不要 12 张铺完才发现。


---

## 2026-12-10 21:35 修订：胸上 → 腰上中景（治换脸）

**观察**：4 张胸上特写（s02/s04/s06/s07）人脸被放大到半屏，胡茬/眼周纹理随之放大，观感比角色卡老 10 岁；全身镜（s01/s03/s05/s08）全部贴合。

**决定**：MV 内不再使用 `chest-up` 景别，凡是原「胸上」一律改 **`waist-up medium shot`**；prompt 其余部分与 face 后缀不变。

| 帧 | 状态 |
|---|---|
| s02 / s04 / s06 / s07 | **重出**（waist-up） |
| s09 / s11 | **未出则直接按 waist-up** |
| s01 / s03 / s05 / s08 / s10 / s12 | 全身镜，已过/不动 |
