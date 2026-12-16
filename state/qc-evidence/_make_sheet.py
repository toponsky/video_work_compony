#!/usr/bin/env python3
"""审查部人眼证据拼图工具（只读成片抽帧；不碰生产文件）。

用法：
  python3 state/qc-evidence/_make_sheet.py --video content/output/<slug>/final.mp4 \
      --times 0.2,1.2,2.0 --out state/qc-evidence/<slug>/sheet-01.png [--cols 5] [--width 216]

每帧左上角烧时间码；输出为带时间标签的拼图，供 G5 人眼证据留档。
"""
import argparse, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont


def grab(video, t, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video,
                    "-frames:v", "1", "-q:v", "2", out], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--times", required=True, help="逗号分隔秒数，如 0.2,1.2,2.0")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--width", type=int, default=216)
    a = ap.parse_args()
    times = [float(x) for x in a.times.split(",") if x.strip()]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    font = None
    for fp in ("/Library/Fonts/Arial Unicode.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"):
        if os.path.exists(fp):
            font = ImageFont.truetype(fp, max(13, int(a.width * 0.085)))
            break
    tmp = tempfile.mkdtemp(prefix="qc_sheet_")
    tiles = []
    for i, t in enumerate(times):
        p = os.path.join(tmp, f"f{i:02d}.png")
        grab(a.video, t, p)
        im = Image.open(p).convert("RGB")
        w = a.width
        h = int(round(im.height * w / im.width))
        im = im.resize((w, h), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        label = f"{t:6.2f}s"
        if font:
            bb = d.textbbox((0, 0), label, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            d.rectangle([0, 0, tw + 8, th + 8], fill=(0, 0, 0))
            d.text((4, 2), label, fill=(255, 255, 0), font=font)
        tiles.append(im)
    cols = a.cols
    rows = (len(tiles) + cols - 1) // cols
    tw, th = tiles[0].size
    canvas = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
    for i, im in enumerate(tiles):
        canvas.paste(im, ((i % cols) * tw, (i // cols) * th))
    canvas.save(a.out)
    print(f"SHEET {a.out} frames={len(tiles)} {cols}x{rows} tile={tw}x{th}")


if __name__ == "__main__":
    main()
