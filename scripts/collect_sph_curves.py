#!/usr/bin/env python3
"""抓取前 N 条视频的留存曲线，并挂到正确的视频 ID 上入库。
用法：python3 scripts/collect_sph_curves.py [--n 5]
"""
import argparse, csv, glob, json, os, re, subprocess, sys, time

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_GLOB=os.path.expanduser("~/Downloads/视频号动态数据明细*.csv")
SSH=["ssh","-o","BatchMode=yes","pi5@192.168.178.132"]

def norm(s):
    s=(s or "").replace("\n"," ").replace("\ufeff","")
    return re.sub(r"\s+","",s)

def load_csv():
    files=sorted(glob.glob(CSV_GLOB), key=os.path.getmtime, reverse=True)
    if not files: return []
    with open(files[0], encoding="utf-8-sig", newline="") as f:
        return [{"id":(r.get("视频ID") or "").replace("export/","").strip(),
                 "desc":r.get("视频描述") or "", "date":(r.get("发布时间") or "").replace("/","-")}
                for r in csv.DictReader(f)]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--n",type=int,default=5)
    a=ap.parse_args()
    rows=load_csv()
    if not rows: print("NO_CSV"); sys.exit(2)
    out=[]
    for i in range(a.n):
        r=subprocess.run([sys.executable, os.path.join(ROOT,"scripts","collect_sph_retention.py"),
                          "--index",str(i)], capture_output=True, text=True, timeout=600)
        jf=os.path.join(ROOT,"state","retention",f"idx{i}.json")
        if not os.path.exists(jf): continue
        d=json.load(open(jf))
        rowtext=(d.get("row") or {}).get("text") or ""
        m=re.search(r"(\d{4}/\d{2}/\d{2})", rowtext)
        title=rowtext[:m.start()].strip() if m else rowtext
        date=(m.group(1).replace("/","-") if m else None)
        # 按标题前 12 字匹配 CSV
        vid=None
        for r2 in rows:
            if norm(title)[:12] and norm(title)[:12] in norm(r2["desc"]):
                if not date or r2["date"]==date:
                    vid=r2["id"]; break
        out.append({"index":i,"title":title,"date":date,"video_id":vid,"series":d.get("series"),"captured_at":d.get("captured_at")})
        print(f"{i}: {title[:20]} -> {vid or 'UNMATCHED'}", flush=True)
    json.dump(out,open("/tmp/curves.json","w"),ensure_ascii=False)
    script='''
import json,sqlite3,datetime
rows=json.load(open("/tmp/curves.json"))
c=sqlite3.connect("/opt/videostats/data/videostats.db")
n=0
for r in rows:
    if not r.get("video_id"): continue
    rid=f"ch_{r['video_id']}"
    c.execute("""insert or replace into retention_curves (id,platform_id,video_id,captured_at,source_index,series_json,screenshot_path,note)
                 values (?,?,?,?,?,?,?,?)""",
              (rid,"channels",r["video_id"],r.get("captured_at") or datetime.datetime.now().isoformat(),
               r["index"], json.dumps(r["series"],ensure_ascii=False), "/content/sph-retention-shot.png", r.get("title")))
    n+=1
c.commit()
print("upserted",n)
'''
    open("/tmp/ins_curves.py","w").write(script)
    subprocess.run(["scp","-q","/tmp/curves.json","/tmp/ins_curves.py","pi5@192.168.178.132:/tmp/"],check=True)
    print(subprocess.run(SSH+["python3","/tmp/ins_curves.py"],capture_output=True,text=True).stdout.strip())

if __name__=="__main__": main()
