#!/usr/bin/env python3
"""把公司已发布条目同步到 Pi 的 publish_events 表（/publish 页面数据源）。
用法：python3 scripts/sync_publish_events.py [--day 2026-11-26]
"""
import argparse, json, subprocess, urllib.request, uuid

PI="http://192.168.178.132:8080"
SSH=["ssh","-o","BatchMode=yes","pi5@192.168.178.132"]
MAP={"sph":"channels","channels":"channels","dy":"douyin","douyin":"douyin","xhs":"xhs","yt":"youtube","youtube":"youtube"}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--day",default=None); a=ap.parse_args()
    comp=json.load(urllib.request.urlopen(PI+"/api/company",timeout=15))
    rows=[]
    for it in comp["items"]:
        if it["status"]!="published" or not it.get("published_at"): continue
        if a.day and it["day"]!=a.day: continue
        try: plats=json.loads(it.get("platforms") or "[]")
        except Exception: plats=[]
        for p in plats:
            rows.append({"platform":MAP.get(p,p),"day":it["day"],"ts":it["published_at"],
                         "title":it["title"],"file":it.get("video_path") or "", "slug":it["slug"]})
    if not rows: print("nothing"); return
    payload=json.dumps(rows,ensure_ascii=False)
    code='''
import json,sqlite3,hashlib
rows=json.loads(PAYLOAD)
c=sqlite3.connect("/opt/videostats/data/videostats.db")
ins=0
for r in rows:
    rid=hashlib.md5((r["slug"]+r["platform"]).encode()).hexdigest()[:16]
    if c.execute("select 1 from publish_events where id=?",(rid,)).fetchone(): continue
    c.execute("insert into publish_events (id,platform,day,started_at,finished_at,title,status,error,url,attempt,source_file) values (?,?,?,?,?,?,?,?,?,?,?)",
              (rid,r["platform"],r["day"],r["ts"],r["ts"],r["title"],"success",None,None,1,r["file"].split("/")[-1]))
    ins+=1
c.commit(); print("inserted",ins)
'''.replace("PAYLOAD",repr(payload))
    out=subprocess.run(SSH+["python3","-c",code],capture_output=True,text=True).stdout
    print(out.strip() or "ssh failed")

if __name__=="__main__": main()
