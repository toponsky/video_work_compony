# assets 来源盘点（2026-12-09 18:10）

扫描范围：`assets/` 下全部图片（png/jpg/jpeg/webp），共 **922** 张。
判定依据：PNG 内嵌 ComfyUI `prompt`/`workflow` 元数据 = 本地产线（qwen_compose / h3_image / h3_take）；只有 `aspect` 块或无元数据 = 无本地生成证据。

| 分类 | 张数 |
|---|---|
| 本地ComfyUI | 901 |
| 无本地生成证据 | 15 |
| 无元数据 | 6 |

完整清单（逐文件）：`state/assets-provenance-2026-12-09.csv`

## 本地生成（可直接进备份/待确认删除清单）

- `assets/_examples/`：1 张
- `assets/_previews/`：1 张
- `assets/candidates/`：29 张
- `assets/characters/`：35 张
- `assets/faces/`：6 张
- `assets/lines/`：743 张
- `assets/props/`：17 张
- `assets/scenes/`：69 张

## 无本地生成证据（需人工确认来源，不在本轮删除范围）

- `assets/_previews/c11v2-cast.png`（1280x360，2026-12-09 10:38，meta=aspect）
- `assets/_previews/c11v2-stills.png`（1800x534，2026-12-09 11:05，meta=aspect）
- `assets/candidates/2026-12-08/dance-base-owner.jpg`（720x960，2026-12-07 23:18，meta=无）
- `assets/candidates/2026-12-08/dance-base-small.png`（864x1536，2026-12-08 00:06，meta=无）
- `assets/characters/comedy-brickworker-man-front.png`（500x864，2026-12-09 10:46，meta=aspect）
- `assets/characters/comedy-brickworker-man-threeq.png`（500x864，2026-12-09 10:46，meta=aspect）
- `assets/characters/comedy-brickworker-woman-front.png`（500x864，2026-12-09 10:46，meta=aspect）
- `assets/characters/comedy-brickworker-woman-threeq.png`（500x864，2026-12-09 10:46，meta=aspect）
- `assets/characters/comedy-village-man-back.png`（512x864，2026-12-09 03:48，meta=aspect）
- `assets/characters/comedy-village-man-front.png`（512x864，2026-12-09 03:48，meta=aspect）
- `assets/characters/comedy-village-man-threeq.png`（512x864，2026-12-09 03:48，meta=aspect）
- `assets/characters/comedy-village-woman-back.png`（512x864，2026-12-09 03:48，meta=aspect）
- `assets/characters/comedy-village-woman-front.png`（512x864，2026-12-09 03:48，meta=aspect）
- `assets/characters/comedy-village-woman-threeq.png`（512x864，2026-12-09 03:48，meta=aspect）
- `assets/lines/nianhuo/props/transfer-proof.png`（864x1152，2026-12-04 17:00，meta=无）
- `assets/lines/nianhuo/props/transfer-screenshot.png`（864x1152，2026-12-04 17:00，meta=无）
- `assets/lines/office/scenes/office-v2.png`（864x1536，2026-12-03 10:23，meta=aspect）
- `assets/lines/popo/props/transfer-proof.png`（864x1152，2026-12-04 16:57，meta=无）
- `assets/lines/popo/props/transfer-screenshot.png`（864x1152，2026-12-04 16:57，meta=无）
- `assets/scenes/comedy-village-yard-withdog.png`（864x1536，2026-12-09 03:46，meta=aspect）
- `assets/scenes/office-v2.png`（864x1536，2026-12-01 02:06，meta=aspect）
