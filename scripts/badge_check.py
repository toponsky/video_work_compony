#!/usr/bin/env python3
"""AI 角标机检（CFO 2026-12-17 03:40 P0：新片**全片常驻左下「AI 生成」**，DH/主播镜也算）。

做法：抽 N 帧 → 裁左下区域（x 0..640, y H-150..H）→ 算**近白像素占比**（角标=白字+黑底）
     → 逐帧占比；任一样点低于阈值 → 报 BADGE_MISSING_AT（人工复核裁图）。
只读；不改片。产出：state/qc-evidence/<slug>/badge-crops.png（拼图）+ 终端判定。

用法：python3 scripts/badge_check.py --slug 20261217-news-rppi [--n 8] [--json]
退出码：0 ok / 1 疑似缺角标 / 2 参数错
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THRESH = 0.0035      # 近白像素下限（badge 白字应明显高于此）
REGION_H = 150       # 底部裁切高度（1080x1920 时 y 1770..1920）


def frames(video, n):
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                       capture_output=True, text=True).stdout.strip()
    dur = float(d or 0)
    ts = [round(dur * (i + 0.5) / n, 2) for i in range(n)]
    return ts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--threshold", type=float, default=THRESH)
    a = ap.parse_args()
    out_dir = os.path.join(ROOT, "content", "output", a.slug)
    video = os.path.join(out_dir, "final.mp4")
    if not os.path.exists(video):
        print(f"NO_FINAL {video}")
        return 2
    from PIL import Image
    import numpy as np
    ts = frames(video, a.n)
    ev = os.path.join(ROOT, "state", "qc-evidence", a.slug)
    os.makedirs(ev, exist_ok=True)
    rows, crops = [], []
    for t in ts:
        tmp = f"/tmp/_badge_{os.getpid()}_{t}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", video, "-frames:v", "1", tmp],
                       capture_output=True)
        if not os.path.exists(tmp):
            rows.append({"t": t, "white": None, "verdict": "NO_FRAME"})
            continue
        im = Image.open(tmp).convert("RGB")
        w, h = im.size
        crop = im.crop((0, max(0, h - REGION_H), min(w, 640), h))
        arr = np.asarray(crop).astype(float)
        lum = arr.mean(axis=2)
        frac = float((lum > 200).mean())
        rows.append({"t": t, "white": round(frac, 5), "ok": frac >= a.threshold})
        crops.append((t, crop))
        os.remove(tmp)
    # 拼图
    if crops:
        cw, ch = crops[0][1].size
        mont = Image.new("RGB", (cw, ch * len(crops)), (0, 0, 0))
        for i, (t, c) in enumerate(crops):
            mont.paste(c, (0, i * ch))
        mont.save(os.path.join(ev, "badge-crops.png"))
    bad = [r for r in rows if r.get("ok") is False]
    verdict = "BADGE_OK" if not bad else "BADGE_MISSING_SUSPECT"
    if a.json:
        print(json.dumps({"slug": a.slug, "verdict": verdict, "rows": rows}, ensure_ascii=False))
    else:
        print(f"BADGE_CHECK {a.slug}｜{verdict}｜n={len(rows)}｜threshold_white={a.threshold}")
        for r in rows:
            print(f"  t={r['t']:>6}s white={r.get('white')} {'ok' if r.get('ok') else 'LOW'}")
        if a.n and os.path.exists(os.path.join(ev, "badge-crops.png")):
            print("裁图：", os.path.relpath(os.path.join(ev, "badge-crops.png"), ROOT))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
