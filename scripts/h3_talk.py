#!/usr/bin/env python3
"""H3 音频/对白驱动：一张静帧 + 一句台词 → 5–15 秒真人短剧片段（H3 自带语音）。
用法：python3 scripts/h3_talk.py --image in.png --prompt-file p.txt --duration 5 --out out.mp4
"""
import argparse, json, os, sys, time, urllib.request, uuid, mimetypes

COMFY = "http://192.168.178.104:8188"

def upload_image(path):
    boundary = "----dsh" + uuid.uuid4().hex
    name = os.path.basename(path)
    with open(path, "rb") as f:
        data = f.read()
    body = b""
    body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
    body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: image/png\r\n\r\n".encode()
    body += data + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"{COMFY}/upload/image", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["name"]

def build(image_name, prompt, duration, seed, prefix, w=None, h=None):
    return {
      "92":  {"class_type":"SaveVideo","inputs":{"filename_prefix":prefix,"format":"auto","codec":"auto","video":["129",0]}},
      "114": {"class_type":"LoadImage","inputs":{"image":image_name}},
      "115": {"class_type":"ResolutionSelector","inputs":{"aspect_ratio":"9:16 (Portrait Widescreen)","megapixels":1.0,"multiple":32}},
      "118": {"class_type":"VAELoader","inputs":{"vae_name":"minimax_h3\\minimax_h3_video_vae_fp16.safetensors"}},
      "119": {"class_type":"VAELoader","inputs":{"vae_name":"minimax_h3\\minimax_h3_audio_vae_fp32.safetensors"}},
      "120": {"class_type":"VAEDecodeAudio","inputs":{"samples":["124",0],"vae":["119",0]}},
      "121": {"class_type":"VAEDecode","inputs":{"samples":["124",0],"vae":["118",0]}},
      "122": {"class_type":"KSamplerSelect","inputs":{"sampler_name":"res_multistep"}},
      "123": {"class_type":"BasicScheduler","inputs":{"scheduler":"simple","steps":25,"denoise":1,"model":["126",0]}},
      "124": {"class_type":"SamplerCustomAdvanced","inputs":{"noise":["128",0],"guider":["125",0],"sampler":["122",0],"sigmas":["123",0],"latent_image":["132",1]}},
      "125": {"class_type":"BasicGuider","inputs":{"model":["126",0],"conditioning":["132",0]}},
      "126": {"class_type":"UNETLoader","inputs":{"unet_name":"minimax_h3\\minimax_h3_fl2va_pruned_int8_convrot.safetensors","weight_dtype":"default"}},
      "127": {"class_type":"CLIPLoader","inputs":{"clip_name":"minimax_h3\\qwen3vl_32b_minimax_h3_int8_convrot.safetensors","type":"minimax","device":"default"}},
      "128": {"class_type":"RandomNoise","inputs":{"noise_seed":seed}},
      "129": {"class_type":"CreateVideo","inputs":{"fps":24,"bit_depth":8,"images":["121",0],"audio":["120",0]}},
      "130": {"class_type":"ComfyMathExpression","inputs":{"expression":"max(5, round(a * 24)) + (5 - (max(5, round(a * 24)) % 17)) % 17","values.a":["131",0]}},
      "131": {"class_type":"PrimitiveFloat","inputs":{"value":duration}},
      "132": {"class_type":"MiniMaxH3ImageToVideo","inputs":{"clip":["127",0],"vae":["118",0],"prompt":prompt,
              "width": (w if w else ["115",0]), "height": (h if h else ["115",1]),
              "length":["130",1],"first_frame":["114",0]}},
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
    ap.add_argument("--image",required=True); ap.add_argument("--prompt-file",required=True)
    ap.add_argument("--duration",type=float,default=5); ap.add_argument("--seed",type=int,default=20261126)
    ap.add_argument("--out",required=True); ap.add_argument("--timeout",type=int,default=5400)
    ap.add_argument("--w",type=int,default=None); ap.add_argument("--h",type=int,default=None)
    a=ap.parse_args()
    img=upload_image(a.image); print("uploaded",img,flush=True)
    prompt=open(a.prompt_file,encoding="utf-8").read()
    prefix="dsh/h3_"+uuid.uuid4().hex[:8]
    g=build(img,prompt,a.duration,a.seed,prefix,a.w,a.h)
    req=urllib.request.Request(COMFY+"/prompt",data=json.dumps({"prompt":g,"client_id":"dsh"}).encode(),
                               headers={"Content-Type":"application/json"})
    pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]
    print("submitted",pid,flush=True)
    t0=time.time(); out=None
    while time.time()-t0<a.timeout:
        h=json.load(urllib.request.urlopen(f"{COMFY}/history/{pid}",timeout=30))
        if pid in h:
            st=h[pid].get("status",{})
            if st.get("status_str")=="error" or st.get("completed") is False and st.get("status_str")=="error":
                print("ERROR", json.dumps(st,ensure_ascii=False)[:600]); return
            outs=h[pid].get("outputs",{})
            for node in outs.values():
                for k,v in node.items():
                    for it in (v if isinstance(v,list) else []):
                        if isinstance(it,dict) and it.get("filename"):
                            out=it; break
            if out: break
        time.sleep(5)
    if not out:
        print("TIMEOUT"); return
    q=urllib.parse.urlencode({"filename":out["filename"],"subfolder":out.get("subfolder",""),"type":out.get("type","output")})
    data=urllib.request.urlopen(f"{COMFY}/view?{q}",timeout=600).read()
    open(a.out,"wb").write(data)
    print("saved",a.out,len(data)//1024,"KB",f"{time.time()-t0:.0f}s")

if __name__=="__main__":
    import urllib.parse
    main()
