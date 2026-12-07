#!/usr/bin/env python3
"""Qwen-Image-Edit 合成：场景图 + 人物卡 → 每镜静帧（锁脸）。
用法：python3 scripts/qwen_compose.py --scene a.png --char b.png --prompt "..." --out c.png [--seed N] [--w 864 --h 1536]
"""
import argparse, json, os, time, urllib.request, urllib.parse, uuid, sys

HOST="http://192.168.178.104:8188"

def upload(path):
    boundary="----dsh"+uuid.uuid4().hex
    data=open(path,"rb").read(); name=uuid.uuid4().hex[:10]+"_"+os.path.basename(path)  # 唯一名，避免多会话在同一 ComfyUI input 目录撞名
    body=(f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          + f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: image/png\r\n\r\n".encode()
          + data + b"\r\n" + f"--{boundary}--\r\n".encode())
    req=urllib.request.Request(HOST+"/upload/image", data=body,
        headers={"Content-Type":f"multipart/form-data; boundary={boundary}"})
    return json.load(urllib.request.urlopen(req, timeout=180))["name"]

def graph(scene, char, prompt, seed, w, h, DEN=1.0, prop=None):
    return {
      "1":{"class_type":"UNETLoader","inputs":{"unet_name":"Qwen\\qwen_image_edit_2511_fp8mixed.safetensors","weight_dtype":"default"}},
      "2":{"class_type":"CLIPLoader","inputs":{"clip_name":"qwen_2.5_vl_7b_fp8_scaled.safetensors","type":"qwen_image","device":"default"}},
      "3":{"class_type":"VAELoader","inputs":{"vae_name":"Qwen\\qwen_image_vae.safetensors"}},
      "4":{"class_type":"LoadImage","inputs":{"image":scene}},
      "5":{"class_type":"LoadImage","inputs":{"image":char}},
      **({"13":{"class_type":"LoadImage","inputs":{"image":prop}}} if prop else {}),
      "6":{"class_type":"TextEncodeQwenImageEditPlus","inputs":{"clip":["2",0],"vae":["3",0],"prompt":prompt,"image1":["4",0],"image2":["5",0],
            **({"image3":["13",0]} if prop else {})}},
      "7":{"class_type":"TextEncodeQwenImageEditPlus","inputs":{"clip":["2",0],"vae":["3",0],"prompt":"","image1":["4",0],"image2":["5",0]}},
      "8":{"class_type":"ImageScale","inputs":{"image":["4",0],"upscale_method":"lanczos","width":w,"height":h,"crop":"center"}},
      "9":{"class_type":"VAEEncode","inputs":{"pixels":["8",0],"vae":["3",0]}},
      "10":{"class_type":"KSampler","inputs":{"model":["1",0],"seed":seed,"steps":22,"cfg":2.6,
            "sampler_name":"euler","scheduler":"simple","positive":["6",0],"negative":["7",0],
            "latent_image":["9",0],"denoise":DEN}},
      "11":{"class_type":"VAEDecode","inputs":{"samples":["10",0],"vae":["3",0]}},
      "12":{"class_type":"SaveImage","inputs":{"images":["11",0],"filename_prefix":"qwen-compose"}},
    }

# --- GPU 互斥闸（2026-12-07 Owner 批方案 A；见 scripts/gpu_gate.py）---
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gpu_gate
except Exception:
    gpu_gate = None

def main():
    if gpu_gate and not gpu_gate.acquire("comfy"):
        sys.exit(9)
    ap=argparse.ArgumentParser()
    ap.add_argument("--scene",required=True); ap.add_argument("--char",required=True)
    ap.add_argument("--prompt",required=True); ap.add_argument("--out",required=True)
    ap.add_argument("--seed",type=int,default=20261126)
    ap.add_argument("--w",type=int,default=864); ap.add_argument("--h",type=int,default=1536)
    ap.add_argument("--denoise",type=float,default=1.0)
    ap.add_argument("--prop",default=None)
    ap.add_argument("--neg",default="")
    a=ap.parse_args()
    s=upload(a.scene); c=upload(a.char); pr=upload(a.prop) if a.prop else None
    g=graph(s,c,a.prompt,a.seed,a.w,a.h,a.denoise,pr)
    g["7"]["inputs"]["prompt"]=a.neg
    req=urllib.request.Request(HOST+"/prompt", data=json.dumps({"prompt":g,"client_id":"dsh"}).encode(),
                               headers={"Content-Type":"application/json"})
    pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]
    t0=time.time(); out=None
    while time.time()-t0<1200:
        h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
        if pid in h:
            for node in h[pid].get("outputs",{}).values():
                for k,v in node.items():
                    for it in (v if isinstance(v,list) else []):
                        if isinstance(it,dict) and it.get("filename"): out=it
            if out: break
        time.sleep(4)
    if not out: print("TIMEOUT"); return
    q=urllib.parse.urlencode({"filename":out["filename"],"subfolder":out.get("subfolder",""),"type":out.get("type","output")})
    open(a.out,"wb").write(urllib.request.urlopen(f"{HOST}/view?{q}",timeout=300).read())
    print("saved",a.out)

if __name__=="__main__":
    main()
