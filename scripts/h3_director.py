#!/usr/bin/env python3
"""本地 MiniMax H3「中控台」：首帧 / 首尾帧 / 首中尾帧（多关键帧）+ 音频驱动口型。

用法：
  # 首帧
  python3 scripts/h3_director.py --image a.png --audio v.wav --prompt p.txt --out o.mp4
  # 首尾帧
  python3 scripts/h3_director.py --image a.png --last b.png --audio v.wav ...
  # 首中尾帧（可多个中间帧）
  python3 scripts/h3_director.py --image a.png --last b.png --mid m.png --mid-at 96 --audio v.wav ...
"""
import argparse, json, os, subprocess, sys, time, urllib.request, uuid

HOST = "http://192.168.178.104:8188"

def upload(path, mime="image/png"):
    name = uuid.uuid4().hex[:10] + "_" + os.path.basename(path)
    boundary = "----dsh" + uuid.uuid4().hex
    data = open(path, "rb").read()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
            f"Content-Type: {mime}\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(HOST + "/upload/image", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    r = json.load(urllib.request.urlopen(req, timeout=120))
    return r.get("name") or name

def graph(img, aud, prompt, w, h, seed, prefix, last=None, mids=None):
    g = {
      "92": {"class_type":"SaveVideo","inputs":{"filename_prefix":prefix,"format":"auto","codec":"auto","video":["129",0]}},
      "114": {"class_type":"LoadImage","inputs":{"image":img}},
      "119": {"class_type":"VAELoader","inputs":{"vae_name":"minimax_h3\\minimax_h3_audio_vae_fp32.safetensors"}},
      "118": {"class_type":"VAELoader","inputs":{"vae_name":"minimax_h3\\minimax_h3_video_vae_fp16.safetensors"}},
      "126": {"class_type":"UNETLoader","inputs":{"unet_name":"minimax_h3\\minimax_h3_fl2va_pruned_int8_convrot.safetensors","weight_dtype":"default"}},
      "127": {"class_type":"CLIPLoader","inputs":{"clip_name":"minimax_h3\\qwen3vl_32b_minimax_h3_int8_convrot.safetensors","type":"minimax","device":"default"}},
      "128": {"class_type":"RandomNoise","inputs":{"noise_seed":seed}},
      "122": {"class_type":"KSamplerSelect","inputs":{"sampler_name":"res_multistep"}},
      "123": {"class_type":"BasicScheduler","inputs":{"scheduler":"simple","steps":25,"denoise":1,"model":["126",0]}},
      "132": {"class_type":"MiniMaxH3ImageToVideo","inputs":{"clip":["127",0],"vae":["118",0],"prompt":prompt,
              "width":w,"height":h,"length":["130",1],"first_frame":["114",0]}},
      "130": {"class_type":"ComfyMathExpression","inputs":{"expression":"max(5, round(a * 24)) + (5 - (max(5, round(a * 24)) % 17)) % 17","values.a":["131",0]}},
      "131": {"class_type":"PrimitiveFloat","inputs":{"value":6}},
    }
    if last:
        g["115"] = {"class_type":"LoadImage","inputs":{"image":last}}
        g["132"]["inputs"]["last_frame"] = ["115",0]
    if aud:
        g["140"] = {"class_type":"LoadAudio","inputs":{"audio":aud}}
        g["141"] = {"class_type":"VRGDG_MiniMaxH3AudioDrive","inputs":{"av_latent":["132",1],"source_audio":["140",0],"audio_vae":["119",0]}}
        latent = ["141",0]
    else:
        latent = ["132",1]
    positive = ["132",0]
    # 中间关键帧：AddGuide 逐帧锚定，输出新的 conditioning
    for i,(mid,frame_idx) in enumerate(mids or []):
        nid = f"15{i}"; iid = f"16{i}"
        g[iid] = {"class_type":"LoadImage","inputs":{"image":mid}}
        g[nid] = {"class_type":"MiniMaxH3AddGuide",
                  "inputs":{"positive":positive,"latent":["132",1],"frame_idx":frame_idx,
                            "vae":["118",0],"audio_vae":["119",0],"image":[iid,0]}}
        positive = [nid,0]
    g["125"] = {"class_type":"BasicGuider","inputs":{"model":["126",0],"conditioning":positive}}
    g["124"] = {"class_type":"SamplerCustomAdvanced","inputs":{"noise":["128",0],"guider":["125",0],"sampler":["122",0],"sigmas":["123",0],"latent_image":latent}}
    g["121"] = {"class_type":"VAEDecode","inputs":{"samples":["124",0],"vae":["118",0]}}
    g["120"] = {"class_type":"VAEDecodeAudio","inputs":{"samples":["124",0],"vae":["119",0]}}
    g["129"] = {"class_type":"CreateVideo","inputs":{"fps":24,"bit_depth":8,"images":["121",0],"audio":["120",0]}}
    return g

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
    ap.add_argument("--image",required=True); ap.add_argument("--prompt",required=True)
    ap.add_argument("--out",required=True); ap.add_argument("--audio",default="none")
    ap.add_argument("--last",default=None)
    ap.add_argument("--mid",action="append",default=[],help="中间关键帧图，可多次；配合 --mid-at")
    ap.add_argument("--mid-at",action="append",type=int,default=[],help="中间关键帧的帧号（24fps）")
    ap.add_argument("--w",type=int,default=704); ap.add_argument("--h",type=int,default=1280)
    ap.add_argument("--seed",type=int,default=20261205)
    ap.add_argument("--seconds",type=float,default=0, help="原生出声时的目标时长（秒）；0=按音频长度/默认8"); ap.add_argument("--exact",action="store_true")
    a=ap.parse_args()

    img=upload(a.image); last=upload(a.last) if a.last else None
    mids=[]
    for k,m in enumerate(a.mid):
        idx = a.mid_at[k] if k < len(a.mid_at) else 96
        mids.append((upload(m), idx))
    aud=None
    if a.audio.lower() not in ("none","-",""):
        aud=upload(a.audio,"audio/wav")
        dur=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",a.audio]).decode())
    else:
        dur=a.seconds if a.seconds>0 else 8.0
    g=graph(img,aud,open(a.prompt,encoding="utf-8").read(),a.w,a.h,a.seed,"dsh/dir_"+uuid.uuid4().hex[:8],last,mids)
    g["131"]["inputs"]["value"]=dur
    print(f"关键帧：首帧{'+尾帧' if last else ''}{'+中间%d' % len(mids) if mids else ''}；音频 {dur:.2f}s",flush=True)
    body=json.dumps({"prompt":g}).encode()
    req=urllib.request.Request(HOST+"/prompt",data=body,headers={"Content-Type":"application/json"})
    pid=json.load(urllib.request.urlopen(req))["prompt_id"]
    print("submitted",pid,flush=True)
    t0=time.time()
    while time.time()-t0<3600:
        h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}"))
        if pid in h:
            outs=h[pid].get("outputs",{})
            for node in outs.values():
                for f in node.get("videos",[]) + node.get("gifs",[]) + node.get("images",[]):
                    src=os.path.join(HOST.replace("http://","/"), "")  # placeholder
                    url=f"{HOST}/view?filename={urllib.parse.quote(f['filename'])}&subfolder={urllib.parse.quote(f.get('subfolder',''))}&type=output"
                    urllib.request.urlretrieve(url, a.out)
                    print("saved",a.out,int(time.time()-t0),"s",flush=True); return
            print("history 无输出",h[pid].get("status"),flush=True); sys.exit(1)
        time.sleep(5)
    sys.exit("超时")

if __name__=="__main__":
    import urllib.parse
    main()
