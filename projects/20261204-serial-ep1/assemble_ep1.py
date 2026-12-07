#!/usr/bin/env python3
"""Ep1 60s 成片：4 段超分 → 统一响度/15s → 硬切 → 烧宋体字幕。
用法：python3 projects/20261204-serial-ep1/assemble_ep1.py
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "content/output/20261205-serial-ep1-volc")
FONT_DIR = "/System/Library/Fonts/Supplemental"
ASS = os.path.join(D, "subs60.ass")
CARD = "/tmp/card1080.mp4"


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def dur(p):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]
    ).decode().strip())


def norm(src, out, extra_audio=None):
    """统一到 -16 LUFS、48k、1080x1920/24fps、15.0s。"""
    cmd = ["ffmpeg", "-y", "-i", src]
    if extra_audio:
        cmd += ["-i", extra_audio]
        amap = "1:a"
    else:
        amap = "0:a"
    cmd += [
        "-t", "15",
        "-map", "0:v", "-map", amap,
        "-vf", "fps=24,format=yuv420p",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000",
        "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", out,
    ]
    run(cmd)


def main():
    for f in ("seg1-up.mp4", "seg2h-up.mp4", "seg3h-up.mp4", "seg4h-up.mp4"):
        p = os.path.join(D, f)
        assert os.path.exists(p), f"缺 {p}"

    # seg2：画面用超分版，声音用重建后的 seg2-hybrid（避免 12.6s 处 room tone 跳变）
    seg2_base = os.path.join(D, "seg2-base.mp4")
    run(["ffmpeg", "-y", "-i", os.path.join(D, "seg2h-up.mp4"),
         "-i", os.path.join(D, "seg2-hybrid.mp4"),
         "-map", "0:v", "-map", "1:a", "-t", "15",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", seg2_base])

    # seg4：把 3.4-4.6 的黑底卡换成「虚化现场 + 白卡」（避免 blackdetect）
    seg4_base = os.path.join(D, "seg4-base.mp4")
    run(["ffmpeg", "-y", "-i", os.path.join(D, "seg4h-up.mp4"), "-i", CARD,
         "-filter_complex",
         "[0:v]trim=0:3.4,setpts=PTS-STARTPTS[v0];"
         "[1:v]trim=0:1.2,setpts=PTS-STARTPTS[v1];"
         "[0:v]trim=4.6:15.0,setpts=PTS-STARTPTS[v2];"
         "[v0][v1][v2]concat=n=3:v=1:a=0[v];"
         "[0:a]atrim=0:15,asetpts=PTS-STARTPTS[a]",
         "-map", "[v]", "-map", "[a]", "-t", "15",
         "-c:v", "libx264", "-crf", "18", "-preset", "medium",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", seg4_base])

    # 四段统一
    names = ["seg1", "seg2", "seg3", "seg4"]
    srcs = [
        os.path.join(D, "seg1-up.mp4"),
        seg2_base,
        os.path.join(D, "seg3h-up.mp4"),
        seg4_base,
    ]
    finals = []
    for n, s in zip(names, srcs):
        out = os.path.join(D, f"{n}-final.mp4")
        norm(s, out, extra_audio=(os.path.join(D, "seg2-hybrid.mp4") if n == "seg2" else None))
        finals.append(out)
        print(n, "dur", round(dur(out), 3), flush=True)

    # 硬切拼接
    lst = os.path.join(D, "concat60.txt")
    with open(lst, "w") as f:
        for p in finals:
            f.write(f"file '{p}'\n")
    raw = os.path.join(D, "raw60.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", raw])

    # 烧字幕
    final = os.path.join(D, "final.mp4")
    run(["ffmpeg", "-y", "-i", raw,
         "-vf", f"ass={ASS}:fontsdir={FONT_DIR}",
         "-t", "59.96",
         "-c:v", "libx264", "-crf", "18", "-preset", "medium",
         "-c:a", "copy", "-movflags", "+faststart", final])
    print("FINAL", final, "dur", round(dur(final), 3), "size MB",
          round(os.path.getsize(final) / 1024 / 1024, 1), flush=True)


if __name__ == "__main__":
    main()
