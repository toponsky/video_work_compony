#!/usr/bin/env python3
"""已停用（2026-12-02，D-20261202-03）。

DeepSeek 改为「余额差实测」：由 scripts/api_credit_watch.py 每天 09:05 用
「昨日余额 − 今日余额」记一笔 measured（category=deepseek），不再按 token 估。
保留本文件只为查历史口径；加 --force 才会计账。
"""
import argparse, glob, json, os, urllib.request, datetime

PI="http://192.168.178.132:8080"
SESS=os.path.expanduser("~/.dsh/storages/session_projcache/sessions/*.json")

def collect():
    per_day={}
    for f in glob.glob(SESS):
        try: d=json.load(open(f,encoding="utf-8"))
        except Exception: continue
        rows=d.get("record",{}).get("rows",{})
        tm=rows.get("tokenMeasurement",{}).get("val",{})
        usage=(tm.get("anchor") or {}).get("usage") or {}
        i=usage.get("inputTokens"); o=usage.get("outputTokens")
        if not isinstance(i,(int,float)) and not isinstance(o,(int,float)): continue
        ts=tm.get("anchor",{}).get("ts") or d.get("record",{}).get("identity",{}).get("createdAt")
        if isinstance(ts,(int,float)):
            day=datetime.datetime.fromtimestamp(ts/1000 if ts>1e11 else ts).date().isoformat()
        else:
            day=datetime.date.today().isoformat()
        e=per_day.setdefault(day,{"in":0,"out":0})
        e["in"]+=int(i or 0); e["out"]+=int(o or 0)
    return per_day

def post(body):
    r=urllib.request.Request(PI+"/api/cost",data=json.dumps(body).encode(),
        headers={"Content-Type":"application/json"},method="POST")
    return urllib.request.urlopen(r,timeout=20).read()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--rate-in",type=float,default=2.0)
    ap.add_argument("--rate-out",type=float,default=8.0); ap.add_argument("--dry",action="store_true")
    ap.add_argument("--force",action="store_true",help="停用后仍强行记账（只用于对历史）")
    a=ap.parse_args()
    if not a.force:
        print("已停用：DeepSeek 走余额差实测（api_credit_watch.py）。要强行记账加 --force")
        return
    per=collect()
    total=0
    for day in sorted(per):
        e=per[day]; cost=round((e["in"]*a.rate_in+e["out"]*a.rate_out)/1e6,3); total+=cost
        item=f"{day} LLM（DeepSeek）"
        print(f"{day}  in={e['in']:>9} out={e['out']:>8}  ≈{cost} 元")
        if a.dry: continue
        # upsert=true：当天这一行是「到此刻为止的估算」，重跑覆盖而不是重复记账
        post({"day":day,"category":"llm","item":item,"amount_cny":cost,
              "detail":f"in {e['in']} ×{a.rate_in}/M + out {e['out']} ×{a.rate_out}/M（DSH 会话统计，估算）",
              "source":"estimate","upsert":True})
    print("合计 ≈", round(total,2), "元")

if __name__=="__main__": main()
