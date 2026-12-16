#!/usr/bin/env python3
"""字幕误烧机检（2026-12-17 00:03 CFO：B3 v2 重装漏 --no-subs 把遗留 _subs.ass 烧进去）。

原理：3 镜/短片的「字幕」在画面下中部（1080×1920 时 y≈1280–1780，x 100–980）是**白字黑边**；
     无人为字幕时该块近白像素应很低。抽 N 帧算近白占比 → 高于阈值 = 疑似有烧入字幕。
用法：python3 scripts/subs_burn_check.py --slug <slug> [--n 5]
      python3 scripts/subs_burn_check.py --batch 20261216-c23-sausage-3shot,c24...   （逗号分隔 slug 或目录）
退出码 0 无嫌疑 / 1 有嫌疑
"""
import argparse, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def frac_white(video, n=5, thresh=0.020):
    from PIL import Image
    import numpy as np
    dur = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",video],capture_output=True,text=True).stdout.strip() or 0)
    vals=[]
    for i in range(n):
        t = round(dur*(i+0.5)/n, 2)
        tmp=f"/tmp/_sb_{os.getpid()}_{i}.png"
        subprocess.run(["ffmpeg","-v","error","-y","-ss",str(t),"-i",video,"-frames:v","1",tmp],capture_output=True)
        if not os.path.exists(tmp): continue
        im=Image.open(tmp).convert("RGB"); w,h=im.size
        crop=im.crop((int(w*0.09),int(h*0.66),int(w*0.91),int(h*0.93)))
        a=np.asarray(crop).astype(float); lum=a.mean(axis=2)
        vals.append(round(float((lum>225).mean()),4)); os.remove(tmp)
    return vals, dur

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--slug"); ap.add_argument("--batch", default=""); ap.add_argument("--n",type=int,default=5)
    ap.add_argument("--thresh",type=float,default=0.020)
    a=ap.parse_args()
    slugs=[a.slug] if a.slug else [x.strip() for x in a.batch.split(",") if x.strip()]
    if not slugs: print("need --slug/--batch"); return 2
    bad=0
    for s in slugs:
        v=os.path.join(ROOT,"content","output",s,"final.mp4")
        if not os.path.exists(v): print(f"NO_FINAL {s}"); continue
        vals,dur=frac_white(v,a.n,a.thresh)
        mx=max(vals) if vals else 0
        sus = mx>=a.thresh
        bad += 1 if sus else 0
        print(f"{'SUBS_SUSPECT' if sus else 'OK'}\t{s}\tmax_white={mx}\tvals={vals[:5]}")
    return 0 if bad==0 else 1

if __name__=="__main__":
    sys.exit(main())
