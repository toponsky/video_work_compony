#!/usr/bin/env python3
"""growup 总账数字卡（后期叠卡，2026-12-22）
- 卡 PNG：state/qc-evidence/20261224-remake-growup/ledger-cards/c1..c7.png（360 宽 / 圆角24 / rgba(0,0,0,0.55) / 64px 粗体）
- 时间表：见 CARDS（1080×1920 / 79.5s；卡出现=镜起点+0.20，消失=镜终点−0.10）
- 位置：x=670, y=300（右上安全区，不遮脸/角标/底部字幕）
- 4 帧淡入（0.167s），硬切出
用法：python3 scripts/growup_cards.py --video in.mp4 --subs _subs_merged.ass --out out.mp4
"""
import argparse, os, subprocess, sys
CARDS = [  # (png, start, dur, extra)
    ("c1", 60.70, 2.70), ("c2", 63.70, 2.70), ("c3", 66.70, 2.70),
    ("c4", 69.70, 2.70), ("c5", 72.70, 2.70), ("c6", 75.70, 2.50), ("c7", 78.20, 1.10),
]
CARD_DIR = "state/qc-evidence/20261224-remake-growup/ledger-cards"
X, Y = 670, 300
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True); ap.add_argument("--subs", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--font-missing-ok", action="store_true")
    a = ap.parse_args()
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.video]
    for c, _, d in CARDS:
        cmd += ["-loop", "1", "-t", str(d), "-i", os.path.join(CARD_DIR, c + ".png")]
    parts = [f"[0:v]ass={os.path.abspath(a.subs)},setpts=N/(24*TB)[v0]"]
    for i, (c, st, d) in enumerate(CARDS, 1):
        parts.append(f"[{i}:v]format=rgba,fade=t=in:st=0:d=0.167:alpha=1,setpts=PTS+{st}/TB[{c}]")
    cur = "v0"
    for i, (c, st, d) in enumerate(CARDS, 1):
        nxt = f"v{i}"
        parts.append(f"[{cur}][{c}]overlay=x={X}:y={Y}:eof_action=pass[{nxt}]")
        cur = nxt
    fc = ";".join(parts)
    cmd += ["-filter_complex", fc, "-map", f"[{cur}]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", a.out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-2000:], file=sys.stderr); sys.exit(1)
    print("cards ok ->", a.out)
if __name__ == "__main__":
    main()
