import json, sys, os, urllib.request, urllib.parse, time, sys, os

HOST="http://192.168.178.104:8188"
P = "flat 2D minimal infographic, cream background #F5F2EC, dark gray 2px outlines, single accent color orange-red #E4572E, no text, no letters, no numbers, no watermark, centered composition, vertical 9:16"
N = "text, letters, numbers, typography, labels, captions, handwriting, watermark, logo, signature, hands, fingers, human face, skin tone, photo, photorealistic, 3D render, gradient, drop shadow, glow, glossy, noisy texture, grunge, clutter, blurry, low contrast, distorted shapes, extra objects, frame border, multiple panels cropped"

def graph(pos, neg, seed, prefix, w=1080, h=1920, steps=8, cfg=1.0):
    return {
      "1": {"class_type":"UNETLoader","inputs":{"unet_name":"Qwen\\z_image_turbo_bf16.safetensors","weight_dtype":"default"}},
      "2": {"class_type":"CLIPLoader","inputs":{"clip_name":"Qwen\\qwen_3_4b.safetensors","type":"qwen_image"}},
      "3": {"class_type":"VAELoader","inputs":{"vae_name":"Z-image-vae.safetensors"}},
      "4": {"class_type":"CLIPTextEncode","inputs":{"text":pos,"clip":["2",0]}},
      "5": {"class_type":"CLIPTextEncode","inputs":{"text":neg,"clip":["2",0]}},
      "6": {"class_type":"EmptySD3LatentImage","inputs":{"width":w,"height":h,"batch_size":1}},
      "7": {"class_type":"KSampler","inputs":{"model":["1",0],"seed":seed,"steps":steps,"cfg":cfg,"sampler_name":"euler","scheduler":"simple","positive":["4",0],"negative":["5",0],"latent_image":["6",0],"denoise":1.0}},
      "8": {"class_type":"VAEDecode","inputs":{"samples":["7",0],"vae":["3",0]}},
      "9": {"class_type":"SaveImage","inputs":{"images":["8",0],"filename_prefix":prefix}},
    }

def post(path, body):
    req=urllib.request.Request(HOST+path, data=json.dumps(body).encode(), headers={"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))

def run(g, timeout=600):
    r=post("/prompt", {"prompt":g})
    pid=r["prompt_id"]
    t0=time.time()
    while time.time()-t0<timeout:
        h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}", timeout=30))
        if pid in h:
            st=h[pid].get("status",{})
            if st.get("completed") or st.get("status_str")=="success":
                outs=[]
                for node in h[pid]["outputs"].values():
                    for img in node.get("images",[]):
                        outs.append(img)
                return outs
            if st.get("status_str")=="error":
                raise RuntimeError(json.dumps(st)[:800])
        time.sleep(2)
    raise TimeoutError(pid)

def download(img, dest):
    q=urllib.parse.urlencode({"filename":img["filename"],"subfolder":img.get("subfolder",""),"type":img.get("type","output")})
    with urllib.request.urlopen(f"{HOST}/view?{q}", timeout=60) as r, open(dest,"wb") as f:
        f.write(r.read())
    return dest


# --- GPU 互斥闸（2026-12-07 Owner 批方案 A）---
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gpu_gate as _gg
    _gg.acquire('comfy')
except SystemExit:
    raise
except Exception:
    pass
