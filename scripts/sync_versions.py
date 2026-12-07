#!/usr/bin/env python3
"""把每个发布条目的「发布渠道 / 选用版本 / 各版本播放链接」同步到中台。
用法：python3 scripts/sync_versions.py [--days 3]
"""
import argparse, glob, json, os, re, subprocess, urllib.request

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI="http://192.168.178.132:8080"
SSH=["ssh","-o","BatchMode=yes","pi5@192.168.178.132"]

def publish_methods():
    m={}
    p=os.path.join(ROOT,"state","publish-channels.log")
    if os.path.exists(p):
        for line in open(p,encoding="utf-8"):
            parts=line.split()
            if len(parts)>=3:
                ts,slug,how=parts[0],parts[1],parts[2]
                m.setdefault(slug,[]).append((ts,how))
    return {k:v[-1][1] for k,v in m.items()}

def picked(slug):
    p=os.path.join(ROOT,"content","output",f"{slug}-picked.json")
    if os.path.exists(p):
        try:
            d=json.load(open(p,encoding="utf-8")); return d.get("best",{}).get("v")
        except Exception: return None
    return None

def versions(slug):
    out=[]
    for label,suffix in (("v1",""),("v2","-v2"),("v3","-v3")):
        f=os.path.join(ROOT,"content","output",slug+suffix,"final.mp4")
        if not os.path.exists(f):
            f=os.path.join(ROOT,"content","output",slug+suffix,"preview.mp4")
        if os.path.exists(f): out.append((label,f))
    for label,suf in (("volc","-volc-sub.mp4"),("volc_raw","-volc.mp4")):
        vf=os.path.join(ROOT,"content","output",f"{slug}{suf}")
        if os.path.exists(vf): out.append((label,vf))
    return out

def upload(local, name):
    subprocess.run(["scp","-q",local,f"pi5@192.168.178.132:/opt/videostats/data/assets/videos/{name}"],check=True)
    return f"/videos/{name}"

def patch(slug, body):
    req=urllib.request.Request(f"{PI}/api/company/{slug}",data=json.dumps(body).encode(),
        headers={"Content-Type":"application/json"},method="PATCH")
    urllib.request.urlopen(req,timeout=20).read()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--days",type=int,default=3)
    ap.add_argument("--slug",default=None,help="只处理这一条（发布失败兜底用）"); a=ap.parse_args()
    comp=json.load(urllib.request.urlopen(PI+"/api/company",timeout=20))["items"]
    methods=publish_methods()
    done=0
    for item in comp:
        slug=item["slug"]
        if a.slug and slug!=a.slug: continue
        vs=versions(slug)
        if not vs: continue
        body={"publish_method":methods.get(slug)}
        v=picked(slug)
        if v: body["variant"]=f"v{v}"
        links=[]
        for label,f in vs:
            name=f"{slug}-{label}.mp4"
            try:
                url=upload(f,name); links.append({"label":label,"url":url})
            except Exception:
                links.append({"label":label,"url":None})
        body["versions_json"]=json.dumps(links,ensure_ascii=False)
        try:
            patch(slug,body); done+=1
            print(slug,"method",body["publish_method"],"variant",body.get("variant"),"links",len(links))
        except Exception as e:
            print("FAIL",slug,str(e)[:100])
    print("updated",done)

if __name__=="__main__": main()
