# 声音克隆管线

漫剧角色声音克隆有三种方式，按推荐顺序。

## 查找参考音频：yt-dlp YouTube 搜索

当需要为某个角色找参考音频（如卡通人物原声）时，用 yt-dlp 搜索 YouTube：

```bash
# 搜索主题曲/音乐
yt-dlp "ytsearch10:fireman sam opening theme song" --print "%(title)s | %(duration)s | %(id)s"

# 搜索音效/片段
yt-dlp "ytsearch10:fireman sam sound effects voice clips" --print "%(title)s | %(duration)s | %(id)s"

# 搜索对白/合集
yt-dlp "ytsearch15:fireman sam cartoon clips funny moments" --print "%(title)s | %(duration)s | %(id)s"
```

**输出格式**：`标题 | 时长(秒) | YouTube ID`，方便快速筛选。

**下载参考音频**：
```bash
# 仅下载音频（需要 deno + remote-components 才能绕过 YouTube 区域限制）
# Pi5 上首次使用需先装 deno:
#   curl -fsSL https://deno.land/install.sh | sh -s -- -y --no-modify-path
# 然后用 full flags:
PATH="$HOME/.deno/bin:$PATH" yt-dlp --js-runtimes deno --remote-components ejs:github \
  -f bestaudio --extract-audio --audio-format wav -o "ref_audio.%(ext)s" \
  "https://youtube.com/watch?v=VIDEO_ID"

# 下载指定片段（前30秒）
PATH="$HOME/.deno/bin:$PATH" yt-dlp --js-runtimes deno --remote-components ejs:github \
  --postprocessor-args "-ss 0 -t 30" -f bestaudio -o "clip.%(ext)s" "URL"
```

**⚠️ yt-dlp 区域限制修复**（Pi5 Ireland/Europe）：
- 不加 `--js-runtimes deno --remote-components ejs:github` 时，大部分 Cocomelon/儿童内容显示 "This video is not available"
- deno 提供 JS 运行时，`--remote-components ejs:github` 下载挑战求解器脚本绕过 SABR-only streaming
- 部分视频始终不可用 — 用浏览器搜索 `youtube.com/results?search_query=...` 找替代视频

**浏览器搜索备选**（yt-dlp search 也受区域限制时）：
```bash
# 浏览器搜索 YouTube 结果 → 从页面提取 video ID → 再 yt-dlp 下载
# 示例：导航到 https://www.youtube.com/results?search_query=cocomelon+jj+voice
# 然后用 browser_console 提取:
#   document.querySelectorAll('a#video-title').map(a => a.getAttribute('href'))
```

## 方式 1：ComfyUI IndexTTS2 节点（推荐，与视频管线统一）

ComfyUI 已安装 `ComfyUI-IndexTTS2` 插件（`D:\ComfyUI_Mie_2026_V8.0\ComfyUI\custom_nodes\ComfyUI-IndexTTS2\`），提供五个节点：

| 节点 | 功能 |
|------|------|
| `IndexTTS2Simple` | 文本→语音，输入参考音频(AUDIO)+文本(STRING)，输出 AUDIO |
| `IndexTTS2Advanced` | 高级参数控制 |
| `IndexTTS2EmotionFromText` | 从文本提取情感向量 |
| `IndexTTS2EmotionVector` | 情感向量控制 |
| `IndexTTS2SaveAudio` | 保存音频到文件 |

### Whisper + IndexTTS2 自动换声工作流

已创建 `whisper_indextts2_voice_clone.json`，流程：

```
VHS_LoadVideo → Apply Whisper(转录) → IndexTTS2Simple(克隆) → VHS_VideoCombine
                    ↓ text(STRING)    ↑ 参考音频(上传)
```

**已验证**：Apply Whisper 的 `text` 输出（STRING）与 IndexTTS2Simple 的 `text` 输入（STRING）类型匹配，可直连。

## 方式 2：IndexTTS2 Python API（批量/脚本）

IndexTTS2 独立安装在 `D:\index-tts2.0\`，通过 SSH 远程调用。

```python
import sys; sys.path.insert(0, 'indextts')
from indextts.infer_v2 import IndexTTS2

tts = IndexTTS2(model_dir='checkpoints', cfg_path='checkpoints/config.yaml', use_fp16=True)
tts.gr_progress = lambda *a, **kw: None  # 必须！否则 TypeError
tts.infer(spk_audio_prompt='voices/ref.wav', text='台词', output_path='voices/output.wav')
```

详见 `index-tts2-api` skill。

## 方式 3：OpenAI TTS 生成参考 → IndexTTS2 克隆

用于初次建立角色音色：

```
OpenAI TTS(gpt-4o-mini-tts) → 参考音频 → ffmpeg转wav → scp到Windows → IndexTTS2克隆
```

推荐音色分配：
- Michael (5岁男孩): `nova`
- Luke (4岁男孩): `echo`
- Ella (2岁女孩): `shimmer`
- 王奶奶 (80岁): `alloy`

## IndexTTS2 服务管理

- **Windows 计划任务**: `\IndexTTS-WebUI`，触发条件「用户登录时」
- **启动命令**: `D:\index-tts2.0\start_webui.bat`
- **Python**: `D:\index-tts2.0\myvenv\python.exe` (Python 3.10.11)
- **端口**: 7860 (Gradio WebUI)
- **模型版本**: 2.0
- **检查状态**: `netstat -an | findstr :7860`（需 LISTENING）
- **首次加载**: 启动后 30-60 秒模型加载，期间端口可能未就绪
