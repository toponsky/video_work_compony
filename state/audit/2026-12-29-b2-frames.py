#!/usr/bin/env python3
"""12-30 B#2 · 帧证生成（final-frames.png 全覆盖 30 格 + evidence/ 0–3s 大字 / 3 卡 / 片尾）。
用法：python3 state/audit/2026-12-29-b2-frames.py
前置：content/output/20261230-news-b2-A/final.mp4 已冻结。
"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = '/Users/yimingliu/视频翻拍公司'
os.chdir(ROOT)
D = 'content/output/20261230-news-b2-A'
V = f'{D}/v1'
FINAL = f'{D}/final.mp4'
EV = f'{D}/evidence'
FONT = '/System/Library/Fonts/Supplemental/Songti.ttc'
TMP = '/tmp/_b2fr'
os.makedirs(TMP, exist_ok=True)
os.makedirs(EV, exist_ok=True)


def grab(t, name=None):
    p = f'{TMP}/f_{t}.png'
    subprocess.run(['/usr/local/bin/ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-ss', str(t), '-i', FINAL, '-frames:v', '1', p], check=True)
    return p


def fnt(sz):
    try:
        return ImageFont.truetype(FONT, sz)
    except Exception:
        return ImageFont.load_default()


def sheet(times, cols, cell_w, cell_h, out, label_h=32):
    rows = (len(times) + cols - 1) // cols
    W = cols * cell_w
    H = rows * (cell_h + label_h)
    canvas = Image.new('RGB', (W, H), (10, 10, 10))
    dr = ImageDraw.Draw(canvas)
    f = fnt(24)
    for i, t in enumerate(times):
        p = grab(t)
        im = Image.open(p).convert('RGB')
        im.thumbnail((cell_w - 4, cell_h - 4))
        x = (i % cols) * cell_w
        y = (i // cols) * (cell_h + label_h)
        canvas.paste(im, (x + (cell_w - im.width) // 2, y + label_h + (cell_h - im.height) // 2))
        dr.text((x + 6, y + 4), f'{t:.2f}s', fill=(255, 255, 120), font=f)
        dr.rectangle([x, y, x + cell_w - 1, y + cell_h + label_h - 1], outline=(60, 60, 60))
    canvas.save(out)
    print('WROTE', out, canvas.size)


# 1) 全覆盖 30 格（0–2s / 每镜 / 每卡 / 每 DH / 片尾）
T30 = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 2.9, 4.0, 5.6, 6.0, 8.0, 10.0, 12.0, 14.0, 15.5, 17.0, 19.0,
       19.8, 21.5, 23.5, 24.3, 25.0, 27.0, 29.5, 31.0, 31.6, 33.0, 35.3, 37.0, 38.9]
sheet(T30, 6, 270, 480, f'{D}/final-frames.png')

# 2) 0–3s 大字帧证（0.0/0.5/1.0/1.5/2.0/2.5/2.9/3.0）
sheet([0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 2.9, 3.0], 4, 405, 720, f'{EV}/hook-0-3s-frames.png')

# 3) 3 卡 + hook + 片尾 证据（每卡中段；大图）
sheet([0.5, 8.0, 16.0, 21.5, 27.0, 33.0, 38.0], 4, 405, 720, f'{EV}/hook-charts-evidence.png')
print('DONE')
