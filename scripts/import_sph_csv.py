#!/usr/bin/env python3
"""解析视频号「单篇视频」导出的 CSV，导入 Pi 的 video_metrics。
用法：python3 scripts/import_sph_csv.py [--csv path]
"""
import argparse, csv, json, os, subprocess, sys

SSH=["ssh","-o","BatchMode=yes","pi5@192.168.178.132"]
DEFAULT=os.path.expanduser("~/Downloads/视频号动态数据明细.csv")

def pct(s):
    try: return float(str(s).replace("%","").strip())/100
    except Exception: return None

def secs(s):
    try: return float(str(s).replace("秒","").strip())
    except Exception: return None

def num(s):
    try: return int(float(str(s).replace(",","").strip()))
    except Exception: return None

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--csv",default=DEFAULT)
    a=ap.parse_args()
    rows=[]
    with open(a.csv, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            vid=(r.get("视频ID") or "").replace("export/","").strip()
            if not vid: continue
            rows.append({
              "id":vid, "desc":(r.get("视频描述") or "").strip()[:60],
              "published":r.get("发布时间"), "completion":pct(r.get("完播率")),
              "avg_s":secs(r.get("平均播放时长")), "views":num(r.get("播放量")),
              "recommends":num(r.get("推荐")), "likes":num(r.get("喜欢")),
              "comments":num(r.get("评论量")), "shares":num(r.get("分享量")),
              "follows":num(r.get("关注量")),
            })
    if not rows: print("empty csv"); return
    json.dump(rows,open("/tmp/sph_rows.json","w"),ensure_ascii=False)
    script='''
import json,sqlite3,datetime
rows=json.load(open("/tmp/sph_rows.json"))
c=sqlite3.connect("/opt/videostats/data/videostats.db")
cols=[r[1] for r in c.execute("PRAGMA table_info(video_metrics)")]
for col,typ in [("recommends","INTEGER"),("follows","INTEGER")]:
    if col not in cols: c.execute(f"ALTER TABLE video_metrics ADD COLUMN {col} {typ}")
upd=0; miss=0
for r in rows:
    if not c.execute("select 1 from videos where platform_id='channels' and id=?",(r["id"],)).fetchone():
        miss+=1; continue
    n=c.execute("select count(*) from video_metrics where platform_id='channels' and video_id=?",(r["id"],)).fetchone()[0]
    vals=(r["views"],r["likes"],r["comments"],r["shares"],r["avg_s"],r["completion"],r["recommends"],r["follows"])
    if n:
        c.execute("""update video_metrics set views=?,likes=?,comments=?,shares=?,avg_view_s=?,completion_rate=?,
                     recommends=?,follows=?,updated_at=datetime('now') where platform_id='channels' and video_id=?""", vals+(r["id"],))
    else:
        c.execute("""insert into video_metrics (platform_id,video_id,captured_on,views,likes,comments,shares,avg_view_s,completion_rate,recommends,follows,updated_at)
                     values ('channels',?,date('now'),?,?,?,?,?,?,?,?,datetime('now'))""",(r["id"],)+vals)
    upd+=1
c.commit()
print("updated",upd,"missing",miss)
'''
    open("/tmp/imp_sph.py","w").write(script)
    subprocess.run(["scp","-q","/tmp/sph_rows.json","/tmp/imp_sph.py",f"pi5@192.168.178.132:/tmp/"],check=True)
    out=subprocess.run(SSH+["python3","/tmp/imp_sph.py"],capture_output=True,text=True)
    print(out.stdout.strip() or out.stderr[-300:])

if __name__=="__main__": main()
