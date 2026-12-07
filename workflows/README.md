# 流水线编排

## 文件

| 文件 | 作用 |
|---|---|
| `video-pipeline.js` | 6 阶段接力：立项 → 脚本 → 分镜 → 素材清单 → 剪辑方案 → 预审 |

## 怎么跑

用 workflow 工具执行 `video-pipeline.js` 的脚本体，`args` 传：

```json
{ "type": "science", "topic": "为什么手机电量到 20% 就焦虑", "slug": "电量焦虑" }
```

产出目录：`projects/YYYYMMDD-<type>-<slug>/`，共 6 个文件。

## 现在能跑到哪一步

- ✅ 立项、脚本、分镜、素材清单、剪辑方案、预审（纯文本阶段）
- ⏳ 实际生成：需要把 `03-assets.md` 的提示词提交到 ComfyUI（`192.168.178.104:8188`），再下载素材
- ⏳ 成片：需要 TTS + ffmpeg/Remotion 合成

## 下一步接入

1. 写 `workflows/generate-comfy.js`：读 `03-assets.md`，逐镜头调用 ComfyUI `/prompt`，轮询 `/history`，下载 `assets/`
2. 写 `workflows/render.js`：ffmpeg 合成（图 + 配音 + 字幕 + BGM）
3. 成片后追加一环：真实审查（看片）→ `05-review.md` 更新为终审
