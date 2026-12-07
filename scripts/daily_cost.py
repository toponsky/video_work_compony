#!/usr/bin/env python3
"""每日成本记账（幂等）：当天成片电费。
网费（宽带）自 2026-12-01 起不再记账（D-20261201-01）。
用法：python3 scripts/daily_cost.py [--day YYYY-MM-DD] [--minutes-per-video 6]
"""
import argparse, datetime, glob, json, os, urllib.request

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI="http://192.168.178.132:8080"
ELEC, GPU_W = 3.0, 550

def existing(day):
    d=json.load(urllib.request.urlopen(f"{PI}/api/cost?from={day}&to={day}",timeout=20))
    return {(i["category"], i["item"]) for i in d.get("items", [])}

def post(body):
    req=urllib.request.Request(PI+"/api/cost",data=json.dumps(body).encode(),
        headers={"Content-Type":"application/json"},method="POST")
    return urllib.request.urlopen(req,timeout=20).read()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--day",default=datetime.date.today().isoformat())
    ap.add_argument("--minutes-per-video",type=float,default=6.0)
    a=ap.parse_args(); day=a.day
    have=existing(day); added=0

    # 当天产出的成片数（按文件修改日期）
    n=0
    for f in glob.glob(os.path.join(ROOT,"content","output","*","final.mp4")):
        if datetime.date.fromtimestamp(os.path.getmtime(f)).isoformat()==day: n+=1
    if n:
        amt=round(GPU_W/1000*(n*a.minutes_per_video*60)/3600*ELEC,3)
        item=f"{day} 生产电费（{n} 条）"
        if ("power",item) not in have:
            post({"day":day,"category":"power","item":item,"amount_cny":amt,
                  "detail":f"{n} 条×{a.minutes_per_video}分钟 GPU 550W","source":"auto"}); added+=1
            print("电费 +",amt,f"({n} 条)")
    print("done, added",added)

if __name__=="__main__": main()
