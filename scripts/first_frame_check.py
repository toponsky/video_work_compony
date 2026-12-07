#!/usr/bin/env python3
"""首帧硬门槛实测（2026-11-29 next-plan 第 4 条）：
① 前 0.5 秒人脸无遮挡（人工看抽帧，脚本导出三帧拼图）
② 非眨眼帧（人工看拼图里 0.0/0.25/0.5s 三帧，至少两帧睁眼）
③ 底部纯黑 ≤10%，且 0.5 秒内出首句字幕

用法：python3 scripts/first_frame_check.py --video a.mp4 [--sheet out.png]
输出三帧拼图路径 + 底部纯黑占比（最下 8%，避开字幕底框）+ 最下 15% 占比（参考）。
"""
import argparse, os, subprocess, tempfile

from PIL import Image, ImageStat


def frame(video, t, dest):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", video,
                    "-frames:v", "1", dest], check=True)


def black_ratio(path, top_frac):
    im = Image.open(path).convert("L")
    w, h = im.size
    band = im.crop((0, int(h * top_frac), w, h))
    px = list(band.getdata())
    return sum(1 for v in px if v < 12) / max(1, len(px))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--sheet", default=None)
    a = ap.parse_args()
    tmp = tempfile.mkdtemp()
    frames = []
    for t in (0.0, 0.25, 0.5):
        p = os.path.join(tmp, f"f{t}.png")
        frame(a.video, t, p)
        frames.append((t, p))
    rows = []
    for t, p in frames:
        b8 = black_ratio(p, 0.92)
        b15 = black_ratio(p, 0.85)
        im = Image.open(p).convert("L")
        rows.append((t, b8, b15, ImageStat.Stat(im).mean[0]))
        print(f"t={t:.2f}s bottom8_black={b8:.1%} bottom15_black={b15:.1%} mean={rows[-1][3]:.1f}")
    if a.sheet:
        ims = [Image.open(p) for _, p in frames]
        w, h = ims[0].size
        sheet = Image.new("RGB", (w * len(ims), h), "black")
        for i, im in enumerate(ims):
            sheet.paste(im, (i * w, 0))
        sheet.save(a.sheet)
        print("sheet", a.sheet)
    print("判定：截图人工看①无遮挡 ②三帧至少两帧睁眼 ③bottom8_black≤10% 且 0.5s 内已有首句字幕")


if __name__ == "__main__":
    main()
