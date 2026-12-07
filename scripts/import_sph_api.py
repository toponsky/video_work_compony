#!/usr/bin/env python3
"""把 sph_stats_api.py 的 JSON 写进 Pi 数据库（videos / video_metrics / retention_curves）。"""
import argparse, json, subprocess, sys, datetime
SSH=["ssh","-o","BatchMode=yes","pi5@192.168.178.132"]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--json",default="/tmp/sph_stats.json"); a=ap.parse_args()
    d=json.load(open(a.json))
    rows=d["items"]
    fans=d.get("fans")
    payload=[]
    for it in rows:
        ts=it.get("create_time")
        published=datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).isoformat() if ts else None
        series=None
        if it.get("lost") and it.get("video_len"):
            vl=it["video_len"] or 1
            series=[{"t":round(p["sec"]/vl*100,2),"retention":round(p["rate"]*100,1)} for p in it["lost"]]
        payload.append({"export_id":it.get("export_id"),"object_id":it.get("object_id"),
            "title":(it.get("short_title") or it.get("desc") or "")[:80],
            "desc":(it.get("desc") or "")[:120],"published_at":published,
            "views":it.get("read"),"likes":it.get("like"),"comments":it.get("comment"),
            "shares":it.get("forward"),"duration":it.get("duration"),
            "completion":it.get("full_play_rate"),"avg_s":it.get("avg_play_sec"),
            "follows":it.get("follow"),"series":series})
    json.dump({"rows":payload,"fans":fans}, open("/tmp/sph_api_rows.json","w"), ensure_ascii=False)
    script='''
import json,sqlite3,datetime
data=json.load(open("/tmp/sph_api_rows.json"))
rows=data["rows"]; fans=data.get("fans")
c=sqlite3.connect("/opt/videostats/data/videostats.db")
cols=[r[1] for r in c.execute("PRAGMA table_info(video_metrics)")]
for col,typ in [("recommends","INTEGER"),("follows","INTEGER")]:
    if col not in cols: c.execute(f"ALTER TABLE video_metrics ADD COLUMN {col} {typ}")
nv=nm=nr=0
for r in rows:
    vid=(r["export_id"] or r["object_id"] or "").replace("export/","")
    if not vid: continue
    ex=c.execute("select 1 from videos where platform_id=\\"channels\\" and id=?",(vid,)).fetchone()
    if ex:
        c.execute("""update videos set title=?, published_at=coalesce(?,published_at), views=max(views,?), likes=max(likes,?), comments=?, shares=max(shares,?), duration_s=? 
                     where platform_id=\\"channels\\" and id=?""",
                  (r["title"],r["published_at"],r["views"],r["likes"],r["comments"],r["shares"],r["duration"],vid))
    else:
        c.execute("""insert into videos (platform_id,id,title,published_at,duration_s,type,tag,views,likes,comments,shares,thumb)
                     values (\\"channels\\",?,?,?,?,\\"video\\",\\"\\",?,?,?,?,?)""",
                  (vid,r["title"],r["published_at"],r["duration"],r["views"],r["likes"],r["comments"],r["shares"],None))
        nv+=1
    n=c.execute("select count(*) from video_metrics where platform_id=\\"channels\\" and video_id=?",(vid,)).fetchone()[0]
    if n:
        c.execute("""update video_metrics set views=?,likes=?,comments=?,shares=?,avg_view_s=?,completion_rate=?,follows=?,updated_at=datetime("now")
                     where platform_id=\\"channels\\" and video_id=?""",
                  (r["views"],r["likes"],r["comments"],r["shares"],r["avg_s"],r["completion"],r["follows"],vid))
    else:
        c.execute("""insert into video_metrics (platform_id,video_id,captured_on,views,likes,comments,shares,avg_view_s,completion_rate,follows,updated_at)
                     values (\\"channels\\",?,date("now"),?,?,?,?,?,?,?,datetime("now"))""",
                  (vid,r["views"],r["likes"],r["comments"],r["shares"],r["avg_s"],r["completion"],r["follows"]))
    nm+=1
    if r.get("series"):
        c.execute("""insert or replace into retention_curves (id,platform_id,video_id,captured_at,source_index,series_json,screenshot_path,note)
                     values (?,?,?,?,?,?,?,?)""",
                  (f"api_{vid}","channels",vid,datetime.datetime.now().isoformat(),None,json.dumps(r["series"],ensure_ascii=False),None,"API: get_feed_lost_rate"))
        nr+=1
if fans and fans.get("total") is not None:
    import datetime as _dt
    ts=_dt.datetime.now().strftime("%Y-%m-%dT%H")
    c.execute("insert or replace into snapshots (platform_id,captured_at,views,followers) values (?,?,coalesce((select views from snapshots where platform_id=? order by captured_at desc limit 1),0),?)",
              ("channels",ts,"channels",fans["total"]))
    c.execute("CREATE TABLE IF NOT EXISTS fan_sources (day TEXT, source TEXT, total INTEGER, PRIMARY KEY(day,source))")
    day=_dt.date.today().isoformat()
    for x in fans.get("sources") or []:
        if x.get("name"): c.execute("insert or replace into fan_sources (day,source,total) values (?,?,?)",(day,x["name"],x.get("total") or 0))
    print("followers", fans["total"])
c.commit()
print("videos_new",nv,"metrics",nm,"curves",nr)
'''
    open("/tmp/imp_api.py","w").write(script)
    subprocess.run(["scp","-q","/tmp/sph_api_rows.json","/tmp/imp_api.py","pi5@192.168.178.132:/tmp/"],check=True)
    out=subprocess.run(SSH+["python3","/tmp/imp_api.py"],capture_output=True,text=True)
    print(out.stdout.strip() or out.stderr[-400:])

if __name__=="__main__": main()
