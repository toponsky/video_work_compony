#!/usr/bin/env python3
"""从视频号详情页截图里按像素还原「观众留存趋势」曲线。
用法：python3 scripts/retention_curve.py --img shot.png [--out curve.json]
输出：0–100% 时间轴上的留存百分比序列。
"""
import argparse, json, sys
from PIL import Image

def is_orange(r,g,b):
    return r>180 and 90<g<200 and b<160 and r-b>50 and r-g>20

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--img",required=True); ap.add_argument("--out",default=None); ap.add_argument("--crop",default=None)
    a=ap.parse_args()
    im=Image.open(a.img).convert("RGB")
    if a.crop:
        x0,y0,x1,y1=[int(v) for v in a.crop.split(",")]
        im=im.crop((x0,y0,x1,y1))
    W,H=im.size
    px=im.load()
    pts=[]
    for x in range(0,W,2):
        for y in range(0,H,2):
            r,g,b=px[x,y]
            if is_orange(r,g,b): pts.append((x,y))
    if len(pts)<50: print("NO_CURVE", len(pts)); sys.exit(2)
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    x0,x1=min(xs),max(xs); y0,y1=min(ys),max(ys)
    print(f"curve bbox x[{x0},{x1}] y[{y0},{y1}] points={len(pts)}")
    # 每列取中位 y
    cols={}
    for x,y in pts: cols.setdefault(x,[]).append(y)
    # 网格线：在 bbox 内找浅灰横线
    grid=[]
    for y in range(y0-40, y1+40):
        if y<0 or y>=H: continue
        grey=0
        for x in range(x0, x1, max(1,(x1-x0)//40)):
            r,g,b=px[x,y]
            if abs(r-g)<8 and abs(g-b)<8 and 200<r<245: grey+=1
        if grey>30: grid.append(y)
    # 合并相邻
    lines=[]
    for y in grid:
        if lines and y-lines[-1]<=2: continue
        lines.append(y)
    print("gridlines:", lines[:8])
    # 校正：如无网格线，用 bbox 上下界当 100%/0%
    if len(lines)>=2:
        top,bot=lines[0],lines[-1]
    else:
        top,bot=y0,y1
    series=[]
    for i in range(0,101,5):
        x=int(x0+(x1-x0)*i/100)
        cand=None
        for dx in range(0,6):
            for xx in (x+dx, x-dx):
                if xx in cols: cand=cols[xx]; break
            if cand: break
        if not cand: continue
        y=sum(cand)/len(cand)
        pct=(bot-y)/(bot-top)*100 if bot!=top else 0
        series.append({"t":i,"retention":round(max(0,min(100,pct)),1)})
    print(json.dumps(series,ensure_ascii=False))
    if a.out: json.dump({"img":a.img,"bbox":[x0,y0,x1,y1],"grid":lines,"series":series},open(a.out,"w"),ensure_ascii=False,indent=1)

if __name__=="__main__": main()
