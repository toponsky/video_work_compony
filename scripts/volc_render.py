#!/usr/bin/env python3
"""火山方舟 Seedance 出片：提交任务 → 轮询 → 下载。
用法：ARK_API_KEY=xxx python3 scripts/volc_render.py --prompt-file p.txt --out x.mp4 [--duration 11] [--ratio 9:16] [--image URL ...]
"""
import argparse, json, os, ssl, sys, time, urllib.request, urllib.error
CTX=ssl._create_unverified_context()

BASE="https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks"
MODEL=os.environ.get("ARK_MODEL","doubao-seedance-2-0-mini-260615")


def _load_key():
    """自动从技能目录的 .env 读取 ARK_API_KEY，免去手动 export。"""
    import os as _os
    if _os.environ.get("ARK_API_KEY"): return _os.environ["ARK_API_KEY"]
    p=_os.path.expanduser("~/.agents/skills/volc-seedance/.env")
    if _os.path.exists(p):
        for line in open(p,encoding="utf-8"):
            line=line.strip()
            if line.startswith("ARK_API_KEY="):
                _os.environ["ARK_API_KEY"]=line.split("=",1)[1]
                return _os.environ["ARK_API_KEY"]
    return None

def req(method, url, key, body=None):
    data=json.dumps(body).encode() if body is not None else None
    r=urllib.request.Request(url, data=data, method=method,
        headers={"Content-Type":"application/json","Authorization":f"Bearer {key}"})
    try:
        with urllib.request.urlopen(r, timeout=120, context=CTX) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode()[:600]); sys.exit(1)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--prompt-file",required=True); ap.add_argument("--out",required=True)
    ap.add_argument("--duration",type=int,default=11); ap.add_argument("--ratio",default="9:16")
    ap.add_argument("--audio",action="store_true",default=True); ap.add_argument("--image",action="append",default=[])
    ap.add_argument("--resolution",default="480p",help="480p/720p/1080p；默认 480p（省钱，靠本地超分补）")
    ap.add_argument("--model",default="")
    a=ap.parse_args()
    key=_load_key()
    if not key: sys.exit("缺少 ARK_API_KEY")
    text=open(a.prompt_file,encoding="utf-8").read()
    content=[{"type":"text","text":text}]
    for u in a.image:
        content.append({"type":"image_url","image_url":{"url":u},"role":"reference_image"})
    body={"model":a.model or MODEL,"content":content,"generate_audio":a.audio,
          "ratio":a.ratio,"duration":a.duration,"watermark":False}
    if a.resolution: body["resolution"]=a.resolution
    r=req("POST",BASE,key,body)
    tid=r.get("id"); print("task",tid,flush=True)
    if not tid: print(json.dumps(r)[:400]); return
    t0=time.time()
    while time.time()-t0<1800:
        s=req("GET",f"{BASE}/{tid}",key)
        st=s.get("status"); print("  status",st,flush=True)
        if st=="succeeded":
            url=(s.get("content") or {}).get("video_url")
            if not url: print(json.dumps(s)[:500]); return
            open(a.out,"wb").write(urllib.request.urlopen(url,timeout=600,context=CTX).read())
            print("saved",a.out, f"{time.time()-t0:.0f}s"); return
        if st in ("failed","cancelled"):
            print(json.dumps(s,ensure_ascii=False)[:600]); return
        time.sleep(15)
    print("TIMEOUT")

if __name__=="__main__": main()
