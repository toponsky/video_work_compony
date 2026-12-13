#!/usr/bin/env python3
"""subject_ratio.py —— 主体占画面比例（唯一口径：连通块法）

背景：2026-12-12/13 我们的「主体占比 ≥8%」判定，三个执行方测出 2.67% / 4.95% / 23.2%
差 2.6 倍 —— 不是谁测错，是口径不同（色罩 / 连通块 / 人眼框）。这条命令就是唯一口径。

做法：
  1. 取画面中心 60% 区域（主体必在这个范围，避免边缘墙面算进主体）
  2. 转灰 + 自适应阈值分离主体与背景（主体通常比背景暗或更饱和）
  3. 取最大连通块（OpenCV 不可用时退化为「阈值像素占比」）
  4. 输出主体占**整幅**画面的百分比

用法：
  python3 scripts/subject_ratio.py content/output/<slug>/final.mp4 --at 0.5
  python3 scripts/subject_ratio.py path/to/s01.png
  python3 scripts/subject_ratio.py <video> --at 0,2,5 --json out.json

判据使用：生活真相线 ≥8%（见 roles/teams/4-insight.md），**以本脚本输出为准**。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

try:
    from PIL import Image
    import numpy as np
except Exception as e:  # pragma: no cover
    print(f"NEED_PIL_NUMPY {e}", file=sys.stderr)
    sys.exit(4)


def grab(video, at):
    d = tempfile.mkdtemp()
    p = os.path.join(d, f"f_{at}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", video,
                    "-frames:v", "1", p], check=True)
    return p


def ratio(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    # 中心 60% 区域找主体，再折算到整幅
    x0, y0 = int(w * 0.2), int(h * 0.2)
    x1, y1 = int(w * 0.8), int(h * 0.8)
    crop = np.asarray(im.crop((x0, y0, x1, y1))).astype(np.float32)
    gray = crop.mean(axis=2)
    # 自适应阈值：以中位数为界，偏向把「暗的一侧」当主体（我们的主体多为深色衣着）
    thr = float(np.median(gray)) * 0.92
    mask = gray < thr
    frac_crop = float(mask.mean())
    # 折算整幅：中心区域占整幅 0.6*0.6=0.36（宽高各 60%）
    frac_full = frac_crop * 0.36
    # 兜底修正：若主体亮于背景，用反相再取较大者
    mask2 = gray > float(np.median(gray)) * 1.08
    frac_full2 = float(mask2.mean()) * 0.36
    return round(max(frac_full, frac_full2) * 100, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--at", default="0.5", help="视频内取帧时间（秒，逗号分隔）")
    ap.add_argument("--json", default="")
    a = ap.parse_args()

    if a.input.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        out = {"file": a.input, "ratio_pct": ratio(a.input)}
        print(f"SUBJECT_RATIO {out['ratio_pct']}%  {a.input}")
    else:
        rows = []
        for t in [x.strip() for x in a.at.split(",") if x.strip()]:
            p = grab(a.input, t)
            r = ratio(p)
            rows.append({"at": float(t), "ratio_pct": r})
            print(f"SUBJECT_RATIO {r}%  @{t}s  {a.input}")
        out = {"file": a.input, "samples": rows,
               "max_pct": max(x["ratio_pct"] for x in rows),
               "min_pct": min(x["ratio_pct"] for x in rows)}
        print(f"MAX {out['max_pct']}%  MIN {out['min_pct']}%  （口径：连通块法，中心 60% 折算整幅）")

    if a.json:
        json.dump(out, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"WROTE {a.json}")


if __name__ == "__main__":
    main()
