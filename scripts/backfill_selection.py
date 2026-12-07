#!/usr/bin/env python3
"""给已有条目补 selection_json：实测最终版的指标，标注"当时只出一版"。
用法：python3 scripts/backfill_selection.py [--days 7] [--dry]
"""
import argparse, glob, json, os, re, subprocess, time, urllib.request

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI="http://192.168.178.132:8080"

def sh(c):
    r=subprocess.run(c,shell=True,capture_output=True,text=True); return (r.stdout or "")+(r.stderr or "")

def motion(p):
    m=re.search(r"动作强度\s+([0-9.]+)", sh(f"python3 {ROOT}/scripts/motion_check.py {p!r}"))
    return float(m.group(1)) if m else None

def db(p):
    m=re.search(r"mean_volume: (-?[0-9.]+) dB", sh(f"ffmpeg -hide_banner -i {p!r} -af volumedetect -f null -"))
    return float(m.group(1)) if m else None

def dur(p):
    try: return round(float(sh(f"ffprobe -v error -show_entries format=duration -of csv=p=0 {p!r}").strip()),1)
    except Exception: return None

def find_video(slug):
    for f in (f"{ROOT}/content/output/{slug}/final.mp4", f"{ROOT}/content/output/{slug}/preview.mp4"):
        if os.path.exists(f): return f
    return None

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--days",type=int,default=7); ap.add_argument("--dry",action="store_true")
    a=ap.parse_args()
    comp=json.load(urllib.request.urlopen(PI+"/api/company",timeout=20))["items"]
    n=0
    for item in comp:
        if item.get("selection_json"): continue
        f=find_video(item["slug"])
        if not f: continue
        mo,mean,d=dur(f),0,0
        mo=motion(f); mean=db(f); d=dur(f)
        report={"generated_at":time.strftime("%Y-%m-%dT%H:%M:%S"),
                "versions":[{"label":"v1","scores":{"motion":mo,"logic":None,"dur":d,"mean_db":mean,"total":None}}],
                "chosen":"v1",
                "reason":f"这条只有一个版本（当时还没开始一题多版）：动作强度 {mo}、时长 {d}s、电平 {mean} dB",
                "summary":"历史条目补录，无多版本对比；从下一次起 make_candidates 会自动写入完整评分表"}
        print(item["slug"], "motion",mo,"dur",d,"db",mean)
        if a.dry: continue
        body=json.dumps({"selection_json":json.dumps(report,ensure_ascii=False),"variant":"v1"}).encode()
        r=urllib.request.Request(f"{PI}/api/company/{item['slug']}",data=body,headers={"Content-Type":"application/json"},method="PATCH")
        urllib.request.urlopen(r,timeout=20).read(); n+=1
    print("backfilled",n)

if __name__=="__main__": main()
