# changelog · whisperq.py 缺 import os（--help 即 NameError）

- 时间：2026-12-17 05:44（执行会话）
- 问题：12-17 把 ASR 改走 5090（whisper_remote_cli）时漏 `import os` → `python3 scripts/whisperq.py …` 直接 `NameError: name 'os' is not defined`（第 18 行 `os.path`），ASR 跑不起来。
- 改法：补 `import os`。
- 回归：`python3 scripts/whisperq.py /tmp/v15.wav --model medium --language zh --output_format srt --output_dir /tmp/v15q` → `[remoteASR] … asr=16.4s segs=1` 正常。
- 回滚：`git revert` 本提交。
