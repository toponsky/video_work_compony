#!/usr/bin/env python3
"""清理坏候选：逐个 HEAD 检查候选 URL，404/非图片的删掉；然后把每项收敛到 5 个。"""
import json, urllib.request, urllib.error, sys

API="http://192.168.178.132:8080"
def get(p):
    with urllib.request.urlopen(API+p, timeout=20) as r: return json.load(r)
def post(p, b):
    req=urllib.request.Request(API+p, data=json.dumps(b).encode(), headers={"content-type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as r: return json.load(r)
def ok(url):
    try:
        req=urllib.request.Request(API+url, method="HEAD")
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status==200 and (r.headers.get("content-type","").startswith(("image","audio")))
    except Exception: return False

removed=0; total=0
for line in ("popo","office","insight","manju","mv"):
    d=get(f"/api/assets?line={line}")
    for it in d["items"]:
        total+=1
        for o in it["options"]:
            if not ok(o["url"]):
                post("/api/assets/option/delete", {"line":line,"category":it["category"],"slug":it["slug"],"opt_key":o["opt_key"]})
                removed+=1
print(f"检查 {total} 项资产，删除坏候选 {removed} 个")
print(post("/api/assets/prune", {"keep":["v1","v2","v3","v4","v5"]}))
