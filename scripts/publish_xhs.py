#!/usr/bin/env python3
"""通过本机 小红书 MCP 发布视频。用法：
python3 scripts/publish_xhs.py --video <abs path> --title "..." --content "..." --tags 搞笑,打工人
"""
import argparse, json, urllib.request, time, sys

URL="http://127.0.0.1:18060/mcp"
def post(body, sid=""):
    h={"Content-Type":"application/json","Accept":"application/json, text/event-stream"}
    if sid: h["Mcp-Session-Id"]=sid
    req=urllib.request.Request(URL,data=json.dumps(body).encode(),headers=h,method="POST")
    with urllib.request.urlopen(req,timeout=180) as r:
        return r.headers.get("Mcp-Session-Id",""), r.read().decode()

def call(name,args,sid):
    _,raw=post({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":name,"arguments":args}},sid)
    return raw

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--video",required=True); ap.add_argument("--title",required=True)
    ap.add_argument("--content",default=""); ap.add_argument("--tags",default="")
    ap.add_argument("--visibility",default="公开可见")
    a=ap.parse_args()
    sid,_=post({"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"dsh","version":"1"}}})
    _,login=post({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_login_status","arguments":{}}},sid)
    print("login:",login[:120])
    tags=[t.strip() for t in a.tags.split(",") if t.strip()]
    raw=call("publish_with_video",{
        "title":a.title,"content":a.content,"video":a.video,
        "tags":tags,"visibility":a.visibility},sid)
    print(raw[:500])

if __name__=="__main__": main()
