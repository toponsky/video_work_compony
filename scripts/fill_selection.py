#!/usr/bin/env python3
"""给指定日期条目补/刷新 selection_json：对比本地版与火山版，记录选版理由。"""
import argparse, glob, json, os, re, subprocess, time, urllib.request

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI="http://192.168.178.132:8080"
def sh(c):
    r=subprocess.run(c,shell=True,capture_output=True,text=True); return (r.stdout or "")+(r.stderr or "")
def motion(p):
    m=re.search(r"动作强度\s+([0-9.]+)", sh(f"python3 {ROOT}/scripts/motion_check.py {p!r}")); return float(m.group(1)) if m else None
def mean_db(p):
    m=re.search(r"mean_volume: (-?[0-9.]+) dB", sh(f"ffmpeg -hide_banner -i {p!r} -af volumedetect -f null -")); return float(m.group(1)) if m else None
def dur(p):
    try: return round(float(sh(f"ffprobe -v error -show_entries format=duration -of csv=p=0 {p!r}").strip()),1)
    except Exception: return None

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--day",required=True); a=ap.parse_args()
    q=json.load(open(os.path.join(ROOT,"content","queue",f"{a.day}.json"),encoding="utf-8"))
    # 已有版本号（v1.2.1.1 这类）的条目不要被 generic 的 local/volc 覆盖
    cur={i["slug"]:(i.get("variant") or "") for i in json.load(urllib.request.urlopen(PI+"/api/company",timeout=20))["items"]}
    for item in q["items"]:
        slug=item["slug"]; chosen=os.path.basename(item["file"])
        cands=[]
        mapping={ "local":"content/output/%s/final.mp4"%slug,
                  "volc":"content/output/%s-volc-sub.mp4"%slug,
                  "volc_raw":"content/output/%s-volc.mp4"%slug }
        for label,rel in mapping.items():
            p=os.path.join(ROOT,rel)
            if os.path.exists(p):
                cands.append({"label":label,"file":rel,"scores":{"motion":motion(p),"logic":None,"dur":dur(p),"mean_db":mean_db(p),"total":None}})
        # 综合分：动作强度 + 时长贴合 + 电平
        for c in cands:
            s=c["scores"]; d=s["dur"] or 0
            c["scores"]["total"]=round(min(s["motion"] or 0,10)/10*60 + max(0,1-abs(d-15)/6)*30 + (10 if (s["mean_db"] or -99)>-30 else 0),1)
        if not cands: print(slug,"无候选"); continue
        # 以「实际发布的那一版」为准，不要用分数反推
        published = next((c for c in cands if c["file"] == item["file"]), None)
        cands.sort(key=lambda x:-(x["scores"]["total"] or 0))
        best = published or cands[0]
        for c in cands: c.pop("file", None)
        report={"generated_at":time.strftime("%Y-%m-%dT%H:%M:%S"),
                "versions":cands,"chosen":best["label"],
                "reason":f"综合分最高：动作强度 {best['scores']['motion']}、时长 {best['scores']['dur']}s、电平 {best['scores']['mean_db']} dB",
                "summary":f"实际发布的是 {best['label']}（{chosen}）；候选 {len(cands)} 个"}
        body_fields={"selection_json":json.dumps(report,ensure_ascii=False)}
        if not cur.get(slug): body_fields["variant"]=best["label"]
        body=json.dumps(body_fields,ensure_ascii=False).encode()
        r=urllib.request.Request(f"{PI}/api/company/{slug}",data=body,headers={"Content-Type":"application/json"},method="PATCH")
        try:
            urllib.request.urlopen(r,timeout=20).read(); print(slug,"->",best["label"],best["scores"]["total"])
        except Exception as e: print(slug,"FAIL",str(e)[:60])

if __name__=="__main__": main()
