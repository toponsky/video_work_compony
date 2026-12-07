#!/usr/bin/env python3
"""在成片最后 N 秒叠加系列钩子字幕（默认停留 1.3 秒，≥1 秒）。
用法：python3 scripts/add_end_hook.py --video final.mp4 --text "第 2 集：她做了什么？" [--hold 1.3] [--y 0.70]
就地替换；先写 .hook.mp4 再 rename，失败不动原文件。
"""
import argparse, os, subprocess

FONT = "/System/Library/Fonts/STHeiti Medium.ttc"


def dur(p):
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
        capture_output=True, text=True).stdout.strip() or 0)


def esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "").replace("%", "\\%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--hold", type=float, default=1.3)
    ap.add_argument("--y", type=float, default=0.70, help="文字中心所在高度比例")
    a = ap.parse_args()
    total = dur(a.video)
    if total <= 0:
        raise SystemExit("bad video")
    hold = max(1.0, min(a.hold, total * 0.5))
    start = total - hold
    tmp = a.video + ".hook.mp4"
    vf = (f"drawtext=fontfile='{FONT}':text='{esc(a.text)}':"
          f"fontcolor=white:fontsize=56:box=1:boxcolor=black@0.78:boxborderw=22:"
          f"x=(w-text_w)/2:y=h*{a.y:.3f}:enable='gte(t,{start:.2f})'")
    r = subprocess.run(["ffmpeg", "-y", "-i", a.video, "-vf", vf,
                        "-c:v", "libx264", "-crf", "19", "-preset", "medium",
                        "-c:a", "copy", "-movflags", "+faststart", tmp],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(tmp):
        print("HOOK_FAIL", r.stderr[-300:])
        raise SystemExit(1)
    os.replace(tmp, a.video)
    print(f"hook ok {a.text} @ {start:.2f}-{total:.2f}s")


if __name__ == "__main__":
    main()
