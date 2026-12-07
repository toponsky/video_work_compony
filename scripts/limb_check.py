#!/usr/bin/env python3
"""肢体完整性抽查：抽帧 → 单帧二元提问 → 统计缺陷。用法：python3 scripts/limb_check.py --video x.mp4 [--fps 1]"""
import argparse, json, os, subprocess, time, urllib.request, urllib.error, uuid

HOST="http://192.168.178.104:8188"
Q=("只看这一帧，回答两个问题，每个只答「有」或「无」，不要解释：\n"
   "1. 画面里有人物，但他的腿/下半身被画没了或融进道具了吗？\n"
   "2. 画面里有人物的手或手指数量异常吗？\n"
   "格式：\n缺腿：有/无\n手指异常：有/无")

def upload(p,mime="image/png"):
    b="----m"+uuid.uuid4().hex; d=open(p,"rb").read(); n=os.path.basename(p)
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          +f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{n}\"\r\nContent-Type: {mime}\r\n\r\n".encode()
          +d+b"\r\n"+f"--{b}--\r\n".encode())
    r=urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(r,timeout=120))["name"]

def ask(img):
    g={"1":{"class_type":"LoadImage","inputs":{"image":img}},
       "2":{"class_type":"AILab_QwenVL","inputs":{"model_name":"Qwen3-VL-8B-Instruct","quantization":"4-bit (VRAM-friendly)",
            "attention_mode":"auto","preset_prompt":"🖼️ Detailed Analysis","custom_prompt":Q,"max_tokens":96,
            "keep_model_loaded":True,"seed":42,"image":["1",0]}},
       "3":{"class_type":"PreviewAny","inputs":{"source":["2",0]}}}
    req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":g,"client_id":"limb"}).encode(),headers={"Content-Type":"application/json"})
    try:
        pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]
    except urllib.error.HTTPError as e:
        print("VALIDATION", e.read().decode()[:300]); return ""
    t0=time.time()
    while time.time()-t0<300:
        h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=20))
        if pid in h:
            for node in h[pid].get("outputs",{}).values():
                if isinstance(node,dict) and node.get("text"):
                    return str(node["text"][0] if isinstance(node["text"],list) else node["text"])
            return ""
        time.sleep(2)
    return ""

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--video",required=True); ap.add_argument("--step",type=float,default=2.0)
    a=ap.parse_args()
    d="/tmp/limb_"+uuid.uuid4().hex[:6]; os.makedirs(d,exist_ok=True)
    subprocess.run(["ffmpeg","-y","-i",a.video,"-vf",f"fps=1/{a.step}",f"{d}/f%02d.png","-loglevel","error"])
    frames=sorted(os.listdir(d)); bad=[]
    for i,f in enumerate(frames):
        t=i*a.step
        txt=ask(upload(os.path.join(d,f)))
        flag = ("有" in txt.split("缺腿")[1][:6]) if "缺腿" in txt else False
        hand = ("有" in txt.split("手指异常")[1][:6]) if "手指异常" in txt else False
        if flag or hand:
            bad.append({"t":t,"missing_leg":flag,"hand":hand,"raw":txt.strip()[:60]})
        print(f"  {t:5.1f}s 缺腿={'有' if flag else '无'} 手={'有' if hand else '无'}", flush=True)
    print(f"\n缺陷帧 {len(bad)}/{len(frames)}")
    for b in bad: print(f"  {b['t']}s 缺腿={b['missing_leg']} 手={b['hand']}")

if __name__=="__main__": main()
