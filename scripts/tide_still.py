#!/usr/bin/env python3
"""Z-Image Turbo 出 16:9 电影感静帧。用法：python3 scripts/tide_still.py --prompt "..." --out a.png [--w 1344 --h 768]"""
import argparse, json, time, urllib.request, urllib.parse

HOST="http://192.168.178.104:8188"
NEG=("cartoon, anime, illustration, 3d render, cgi, plastic skin, oversaturated, text, watermark, logo, "
     "extra people, deformed hands, extra fingers, blurry, lowres, jpeg artifacts")

def graph(pos, neg, seed, w, h, steps=8):
    return {
      "1":{"class_type":"UNETLoader","inputs":{"unet_name":"Qwen\\z_image_turbo_bf16.safetensors","weight_dtype":"default"}},
      "2":{"class_type":"CLIPLoader","inputs":{"clip_name":"Qwen\\qwen_3_4b.safetensors","type":"qwen_image"}},
      "3":{"class_type":"VAELoader","inputs":{"vae_name":"Z-image-vae.safetensors"}},
      "4":{"class_type":"CLIPTextEncode","inputs":{"text":pos,"clip":["2",0]}},
      "5":{"class_type":"CLIPTextEncode","inputs":{"text":neg,"clip":["2",0]}},
      "6":{"class_type":"EmptySD3LatentImage","inputs":{"width":w,"height":h,"batch_size":1}},
      "7":{"class_type":"KSampler","inputs":{"model":["1",0],"seed":seed,"steps":steps,"cfg":1.0,"sampler_name":"euler","scheduler":"simple","positive":["4",0],"negative":["5",0],"latent_image":["6",0],"denoise":1.0}},
      "8":{"class_type":"VAEDecode","inputs":{"samples":["7",0],"vae":["3",0]}},
      "9":{"class_type":"SaveImage","inputs":{"images":["8",0],"filename_prefix":"tide"}},
    }

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--prompt",required=True); ap.add_argument("--out",required=True)
    ap.add_argument("--w",type=int,default=1344); ap.add_argument("--h",type=int,default=768)
    ap.add_argument("--seed",type=int,default=20261128); ap.add_argument("--steps",type=int,default=8)
    a=ap.parse_args()
    req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":graph(a.prompt,NEG,a.seed,a.w,a.h,a.steps),"client_id":"tide"}).encode(),headers={"Content-Type":"application/json"})
    pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]
    t0=time.time()
    while time.time()-t0<2400:
        h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
        if pid in h:
            st=h[pid].get("status",{})
            if st.get("status_str")=="error": raise SystemExit("ERROR "+json.dumps(st)[:400])
            for node in h[pid].get("outputs",{}).values():
                for img in node.get("images",[]):
                    q=urllib.parse.urlencode({"filename":img["filename"],"subfolder":img.get("subfolder",""),"type":img.get("type","output")})
                    open(a.out,"wb").write(urllib.request.urlopen(f"{HOST}/view?{q}",timeout=120).read())
                    print("saved",a.out,f"{time.time()-t0:.0f}s"); return
        time.sleep(2)
    print("TIMEOUT")

if __name__=="__main__": main()
