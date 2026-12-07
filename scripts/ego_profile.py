#!/usr/bin/env python3
"""解析 ego profile：只允许用名为「视频翻拍公司」的 profile，其他一律拒绝。"""
import json, subprocess, sys

WANT="视频翻拍公司"
JS="console.log('PROFILES:'+JSON.stringify(await ego.listProfiles()));"

def resolve():
    r=subprocess.run(["ego-browser","nodejs"],input=JS,capture_output=True,text=True,timeout=120)
    out=(r.stdout or "")+(r.stderr or "")
    for line in out.splitlines():
        if line.startswith("PROFILES:"):
            data=json.loads(line[9:])
            for p in data.get("profiles",[]):
                if p.get("name")==WANT and p.get("id"):
                    return p["id"], p["name"]
    raise SystemExit(f"找不到名为「{WANT}」的 ego profile，已中止（不允许用别人的 profile）")

if __name__=="__main__":
    pid,name=resolve()
    print(json.dumps({"id":pid,"name":name},ensure_ascii=False))
