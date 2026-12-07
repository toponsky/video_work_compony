#!/usr/bin/env python3
"""把本地复盘文件写进 Pi 的 daily_reviews 表。用法：python3 scripts/sync_review_to_pi.py --day 2026-11-26"""
import argparse, json, os, re, urllib.request

PI="http://192.168.178.132:8080/api/daily-reviews"
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def section(md, names):
    for n in names:
        m=re.search(rf"^##\s*(?:[一二三四五六七八九十0-9]+[、.])?\s*{n}\s*$(.*?)(?=^##\s|\Z)", md, re.M|re.S)
        if m: return m.group(1).strip()
    return None

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--day",required=True); a=ap.parse_args()
    rp=os.path.join(ROOT,"reviews",f"{a.day}-review.md")
    if not os.path.exists(rp): print("no review file", rp); return
    md=open(rp,encoding="utf-8").read()
    plan_path=os.path.join(ROOT,"state","next-plan.md")
    plan=open(plan_path,encoding="utf-8").read() if os.path.exists(plan_path) else None
    body={"day":a.day,
          "summary":section(md,["结论","总结"]),
          "analysis":section(md,["归因","原因分析"]),
          "plan_md":plan, "review_md":md}
    req=urllib.request.Request(PI,data=json.dumps(body,ensure_ascii=False).encode(),
                               headers={"Content-Type":"application/json"},method="POST")
    print(urllib.request.urlopen(req,timeout=20).read().decode())

if __name__=="__main__": main()
