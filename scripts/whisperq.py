#!/usr/bin/env python3
"""全局串行 whisper 包装（2026-12-15 整改 / 例会立项）。

所有 whisper 调用统一走这里：内部对 /tmp/whisper.lock 加 flock，保证并发=1。
用法：python3 scripts/whisperq.py <whisper 的原参数...>
例： python3 scripts/whisperq.py /tmp/a.wav --model medium --language zh --output_format txt --output_dir /tmp/o
（strict_qc / vo_qc 的 sh() 已有同样的锁；本包装给诊断/手工/其它脚本用。）
"""
import fcntl
import os
import subprocess
import sys

LOCK = "/tmp/whisper.lock"

def main():
    if len(sys.argv) < 2:
        sys.exit("用法：python3 scripts/whisperq.py <whisper 参数...>")
    cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "whisper_remote_cli.py")] + sys.argv[1:]  # 2026-12-17：ASR 全走 5090（鸣总令）
    with open(LOCK, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        return subprocess.run(cmd).returncode

if __name__ == "__main__":
    sys.exit(main())
