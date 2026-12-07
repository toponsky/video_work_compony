#!/usr/bin/env python3
"""MV 合成：逐镜片段 → 1080×1920 成片（对齐母带 + 字幕 + AI 标识）。

用法：
  python3 scripts/mv_assemble.py --project projects/20261204-mv03-gongpai \
      --song song-v8.wav --out final.mp4 [--subs subs.ass] [--badge "AI 生成"]

约定：
  · clips/s1.mp4 … s6.mp4 按序号拼接
  · vo/s1.wav … s6.wav 为每镜驱动音频，决定该镜的成片长度（尾巴一律裁掉，K3 的 +0.9s 就是这么来的）
  · 母带音轨整条替换（不保留 H3 重新生成的音轨）
"""
import argparse, json, os, subprocess, sys

W, H, FPS = 1080, 1920, 24


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(r.stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--song", required=True, help="母带（相对 project 目录）")
    ap.add_argument("--out", default="final.mp4")
    ap.add_argument("--subs", default="subs.ass")
    ap.add_argument("--badge", default="AI 生成")
    ap.add_argument("--order", default="", help="逗号分隔的镜顺序，如 s1b,s2,s3b,s4,s5,s6b；默认按文件名数字排序")
    a = ap.parse_args()

    P = a.project
    if a.order:
        clips = [f"{x.strip()}.mp4" for x in a.order.split(",") if x.strip()]
    else:
        clips = sorted([f for f in os.listdir(os.path.join(P, "clips")) if f.endswith(".mp4")],
                       key=lambda x: int("".join(c for c in x if c.isdigit()) or 0))
    if not clips:
        sys.exit("没有 clips/*.mp4")
    def vo_of(f):
        stem = os.path.splitext(f)[0]          # s1b（去掉 .mp4，否则 mp4 里的 4 会被当镜号）
        d = "".join(c for c in stem if c.isdigit())
        return os.path.join(P, "vo", f"s{d}.wav")
    vos = [vo_of(f) for f in clips]
    total = sum(dur(v) for v in vos)
    print(f"{len(clips)} 镜，总长 {total:.2f}s")

    ins, filt = [], []
    for i, (c, v) in enumerate(zip(clips, vos)):
        d = dur(v)
        ins += ["-i", os.path.join(P, "clips", c)]
        filt.append(f"[{i}:v]trim=0:{d:.3f},setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=increase,"
                    f"crop={W}:{H},setsar=1,fps={FPS}[v{i}]")
    # 母带音轨
    ins += ["-i", os.path.join(P, a.song)]
    n = len(clips)
    filt.append(f"[{n}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,"
                f"loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    filt.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vc]")

    vf = "[vc]"
    if a.subs and os.path.exists(os.path.join(P, a.subs)):
        vf += f"ass={os.path.join(P, a.subs)},"
    else:
        vf += "null,"
    vf += (f"drawtext=fontfile=/System/Library/Fonts/Supplemental/Songti.ttc:text='{a.badge}':"
           f"fontcolor=white@0.6:fontsize=30:x=48:y=h-90")

    filt.append(f"{vf}[vout]")

    cmd = ["ffmpeg", "-v", "error", "-y"] + ins + [
        "-filter_complex", ";".join(filt),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-r", str(FPS),
        os.path.join(P, a.out)]
    print(" ".join(cmd)[:400], "...")
    subprocess.run(cmd, check=True)

    out = os.path.join(P, a.out)
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height,duration", "-of", "default=nw=1", out],
                       capture_output=True, text=True)
    print(r.stdout)
    print("done:", out, f"{os.path.getsize(out)/1e6:.1f} MB")


if __name__ == "__main__":
    main()
