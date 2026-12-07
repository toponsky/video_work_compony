#!/usr/bin/env python3
"""12-08 搞笑《假装在练瑜伽》装配：clips/c01..c07 → raw.mp4（24fps）→ 超分 1080x1920 → final.mp4。
无台词语音：默认静音轨（-an）；如需 BGM 用 --bgm <file>。
用法：python3 scripts/assemble_yoga.py [--bgm f.mp3] [--no-upscale]
"""
import argparse, json, os, subprocess, sys

ROOT = "/Users/yimingliu/视频翻拍公司"
SLUG = "20261208-c04-yoga"
D = os.path.join(ROOT, "content/output", SLUG)
CLIPS = os.path.join(D, "clips")
N = 7


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bgm", default=None)
    ap.add_argument("--no-upscale", action="store_true")
    a = ap.parse_args()

    parts = [os.path.join(CLIPS, "c%02d.mp4" % i) for i in range(1, N + 1)]
    missing = [p for p in parts if not os.path.exists(p) or os.path.getsize(p) < 10000]
    if missing:
        print("MISSING clips:", missing)
        sys.exit(1)

    lst = os.path.join(D, "clips.txt")
    with open(lst, "w") as f:
        f.write("\n".join("file '%s'" % p for p in parts))
    raw = os.path.join(D, "raw.mp4")
    r = sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
            "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-r", "24", "-an", raw])
    print("concat rc=%d size=%s" % (r.returncode, os.path.getsize(raw) if os.path.exists(raw) else None))
    if r.returncode != 0:
        print(r.stderr[-500:]); sys.exit(1)

    base = raw
    if not a.no_upscale:
        hd = os.path.join(D, "hd.mp4")
        r = sh([sys.executable, os.path.join(ROOT, "scripts/upscale_video.py"),
                "--in", raw, "--out", hd, "--w", "1080", "--h", "1920", "--fps", "24"])
        print("upscale rc=%d ok=%s" % (r.returncode, os.path.exists(hd)))
        print((r.stdout or "")[-300:])
        if os.path.exists(hd) and os.path.getsize(hd) > 100000:
            base = hd

    final = os.path.join(D, "final.mp4")
    cmd = ["ffmpeg", "-y", "-i", base]
    if a.bgm and os.path.exists(a.bgm):
        cmd += ["-stream_loop", "-1", "-i", a.bgm, "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                "-af", "volume=0.25,afade=t=in:st=0:d=1,afade=t=out:st=40:d=3"]
    else:
        cmd += ["-map", "0:v:0", "-c:v", "copy", "-an"]
    cmd += ["-movflags", "+faststart", final]
    r = sh(cmd)
    print("final rc=%d %s" % (r.returncode, final if os.path.exists(final) else r.stderr[-300:]))
    if os.path.exists(final):
        dur = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                  "-of", "csv=p=0", final]).stdout.strip()
        res = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                  "stream=width,height", "-of", "csv=s=x:p=0", final]).stdout.strip()
        print("final dur=%s res=%s size=%d" % (dur, res, os.path.getsize(final)))


if __name__ == "__main__":
    main()
