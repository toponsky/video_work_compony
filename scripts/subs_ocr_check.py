#!/usr/bin/env python3
"""字幕烧入 OCR 抽检（2026-12-17 07:12 CFO：把「签过」变成「验过」）。

抽 N 帧 → 底部条带（1080x1920 时 y 1500–1900）→ 行级边缘密度找文字行带 + tesseract OCR（chi_sim）
→ 命中带 ≥1 且 OCR 出 ≥2 汉字 → 报 SUSPECT（人工/审查部确认）。
用法：python3 scripts/subs_ocr_check.py --batch slug1,slug2  | --slug s [--n 5]
退出码 0 无嫌疑 / 1 有嫌疑
"""
import argparse, os, subprocess, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def check(video, n=5):
    from PIL import Image, ImageFilter
    dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",video],capture_output=True,text=True).stdout.strip() or 0)
    res=[]
    for i in range(n):
        t=round(dur*(i+0.5)/n,2)
        png=f"/tmp/_ocr_{os.getpid()}_{i}.png"
        subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",video,"-frames:v","1","-y",png],capture_output=True)
        if not os.path.exists(png): continue
        im=Image.open(png).convert("L"); W,H=im.size
        y0,y1=int(1500*H/1920),int(1900*H/1920)
        e=im.filter(ImageFilter.Kernel((3,3),[0,1,0,1,-4,1,0,1,0],scale=1,offset=128))
        px=list(e.getdata()); hot=[]
        for y in range(y0,y1):
            row=px[y*W:(y+1)*W]
            if sum(1 for v in row if abs(v-128)>40)/W>0.08: hot.append(y)
        bands=[]
        for y in hot:
            if bands and y-bands[-1][1]<=2: bands[-1][1]=y
            else: bands.append([y,y])
        bands=[b for b in bands if b[1]-b[0]>=10]
        txt=""
        if bands:
            try:
                c=im.crop((0,max(y0,bands[0][0]-8),W,min(y1,bands[0][1]+8)))
                c=c.resize((c.width*2,c.height*2)); c.save(png+".crop.png")
                rr=subprocess.run(["tesseract",png+".crop.png","stdout","-l","chi_sim","--psm","7"],capture_output=True)
                txt=(rr.stdout.decode("utf-8","replace") or "").replace("\n"," ").strip()
                os.remove(png+".crop.png")
            except Exception as e2: txt=f"ERR {e2}"[:40]
        os.remove(png)
        res.append({"t":t,"bands":len(bands),"ocr":txt[:30]})
    return res
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--slug"); ap.add_argument("--batch",default=""); ap.add_argument("--n",type=int,default=5)
    a=ap.parse_args()
    slugs=[a.slug] if a.slug else [x.strip() for x in a.batch.split(",") if x.strip()]
    bad=0
    for s in slugs:
        v=os.path.join(ROOT,"content","output",s,"final.mp4")
        if not os.path.exists(v): print("NO_FINAL",s); continue
        r=check(v,a.n)
        hit=[x for x in r if x["bands"]>0 and len([c for c in x["ocr"] if '\u4e00'<=c<='\u9fff'])>=2]
        sus=len(hit)>=1
        bad+=1 if sus else 0
        print(("SUSPECT" if sus else "OK"), s, "|", [(x["t"],x["bands"],x["ocr"][:14]) for x in r])
    return 0 if bad==0 else 1
if __name__=="__main__": sys.exit(main())
