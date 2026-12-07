#!/usr/bin/env python3
"""H3 音频驱动：静帧 + 我们的配音 → 口型跟着配音动的视频。
用法：python3 scripts/h3_audio_drive.py --image a.png --audio b.wav --prompt p.txt --out c.mp4 [--w 640 --h 1152]
"""
import argparse, json, os, sys, time, urllib.request, urllib.parse, uuid

HOST="http://192.168.178.104:8188"

def upload(path, mime="image/png"):
    boundary="----dsh"+uuid.uuid4().hex
    data=open(path,"rb").read(); name=uuid.uuid4().hex[:10]+"_"+os.path.basename(path)  # 唯一名，避免多会话在同一 ComfyUI input 目录撞名
    body=(f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          + f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: {mime}\r\n\r\n".encode()
          + data + b"\r\n" + f"--{boundary}--\r\n".encode())
    req=urllib.request.Request(HOST+"/upload/image", data=body,
        headers={"Content-Type":f"multipart/form-data; boundary={boundary}"})
    r=json.load(urllib.request.urlopen(req, timeout=300))
    return r.get("name") or r.get("subfolder","")

def graph(img, aud, prompt, w, h, seed, prefix, last=None):
    native = aud is None      # True = 不挂 AudioDrive，H3 自己出声
    return {
      "92": {"class_type":"SaveVideo","inputs":{"filename_prefix":prefix,"format":"auto","codec":"auto","video":["129",0]}},
      "114": {"class_type":"LoadImage","inputs":{"image":img}},
      **({"115": {"class_type":"LoadImage","inputs":{"image":last}}} if last else {}),
      "119": {"class_type":"VAELoader","inputs":{"vae_name":"minimax_h3\\minimax_h3_audio_vae_fp32.safetensors"}},
      "118": {"class_type":"VAELoader","inputs":{"vae_name":"minimax_h3\\minimax_h3_video_vae_fp16.safetensors"}},
      "126": {"class_type":"UNETLoader","inputs":{"unet_name":"minimax_h3\\minimax_h3_fl2va_pruned_int8_convrot.safetensors","weight_dtype":"default"}},
      "127": {"class_type":"CLIPLoader","inputs":{"clip_name":"minimax_h3\\qwen3vl_32b_minimax_h3_int8_convrot.safetensors","type":"minimax","device":"default"}},
      "128": {"class_type":"RandomNoise","inputs":{"noise_seed":seed}},
      "122": {"class_type":"KSamplerSelect","inputs":{"sampler_name":"res_multistep"}},
      "123": {"class_type":"BasicScheduler","inputs":{"scheduler":"simple","steps":25,"denoise":1,"model":["126",0]}},
      "132": {"class_type":"MiniMaxH3ImageToVideo","inputs":{"clip":["127",0],"vae":["118",0],"prompt":prompt,
              "width":w,"height":h,"length":["130",1],"first_frame":["114",0],
              **({"last_frame":["115",0]} if last else {})}},
      **({} if native else {
        "140": {"class_type":"LoadAudio","inputs":{"audio":aud}},
        "141": {"class_type":"VRGDG_MiniMaxH3AudioDrive","inputs":{"av_latent":["132",1],"source_audio":["140",0],"audio_vae":["119",0]}},
      }),
      "125": {"class_type":"BasicGuider","inputs":{"model":["126",0],"conditioning":["132",0]}},
      "124": {"class_type":"SamplerCustomAdvanced","inputs":{"noise":["128",0],"guider":["125",0],"sampler":["122",0],"sigmas":["123",0],"latent_image":(["132",1] if native else ["141",0])}},
      "121": {"class_type":"VAEDecode","inputs":{"samples":["124",0],"vae":["118",0]}},
      "120": {"class_type":"VAEDecodeAudio","inputs":{"samples":["124",0],"vae":["119",0]}},
      "129": {"class_type":"CreateVideo","inputs":{"fps":24,"bit_depth":8,"images":["121",0],"audio":["120",0]}},
      "130": {"class_type":"ComfyMathExpression","inputs":{"expression":"max(5, round(a * 24)) + (5 - (max(5, round(a * 24)) % 17)) % 17","values.a":["131",0]}},
      "131": {"class_type":"PrimitiveFloat","inputs":{"value":6}},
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
    ap.add_argument("--image",required=True)
    # --audio none：不注入驱动音频，让 H3 自己按 prompt 生成人声与环境音（"H3 自带声音"）
    ap.add_argument("--audio",required=True)
    ap.add_argument("--prompt",required=True); ap.add_argument("--out",required=True)
    ap.add_argument("--w",type=int,default=640); ap.add_argument("--h",type=int,default=1152)
    ap.add_argument("--seed",type=int,default=20261126); ap.add_argument("--timeout",type=int,default=3600)
    ap.add_argument("--last",default=None,help="尾帧图（H3 支持 first_frame + last_frame，首尾帧约束运动落点）")
    ap.add_argument("--seconds",type=float,default=8.0, help="--audio none 时的目标时长")
    ap.add_argument("--exact",action="store_true", help="严格按音频实际时长出片：帧数向下取 17 的整数倍，不补 +0.5 秒、不补静音尾巴（避免尾段杂音）")
    a=ap.parse_args()
    native = a.audio.lower() in ("none","-","")
    if native:
        img=upload(a.image,"image/png"); aud=None; dur=a.seconds
        print("uploaded",img,"| 原生出声模式，无驱动音频",flush=True)
    else:
        img=upload(a.image,"image/png"); aud=upload(a.audio,"audio/wav"); print("uploaded",img,aud,flush=True)
        dur=float(__import__("subprocess").check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",a.audio]).decode().strip())
    last_img = upload(a.last,"image/png") if getattr(a,"last",None) else None
    if last_img: print("last_frame uploaded", last_img, flush=True)
    g=graph(img,aud,open(a.prompt,encoding="utf-8").read(),a.w,a.h,a.seed,"dsh/ad_"+uuid.uuid4().hex[:8],last=last_img)
    if getattr(a,"exact",False):
        frames=max(119,min(357,(int(round(dur*24))//17)*17))
        g["131"]["inputs"]["value"]=frames/24.0
        g["130"]["inputs"]["expression"]="max(5, round(a * 24))"
        print(f"exact mode: {frames} frames = {frames/24:.3f}s (audio {dur:.3f}s)",flush=True)
    else:
        g["131"]["inputs"]["value"]=max(5,min(15,round(dur+0.5)))
    req=urllib.request.Request(HOST+"/prompt", data=json.dumps({"prompt":g,"client_id":"dsh"}).encode(),
                               headers={"Content-Type":"application/json"})
    pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]; print("submitted",pid,flush=True)
    t0=time.time(); out=None
    while time.time()-t0<a.timeout:
        h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
        if pid in h:
            st=h[pid].get("status",{})
            if st.get("status_str")=="error":
                print("ERROR", json.dumps(st.get("messages",[]),ensure_ascii=False)[:400]); return
            for node in h[pid].get("outputs",{}).values():
                for k,v in node.items():
                    for it in (v if isinstance(v,list) else []):
                        if isinstance(it,dict) and it.get("filename"): out=it
            if out: break
        time.sleep(5)
    if not out: print("TIMEOUT"); return
    q=urllib.parse.urlencode({"filename":out["filename"],"subfolder":out.get("subfolder",""),"type":out.get("type","output")})
    open(a.out,"wb").write(urllib.request.urlopen(f"{HOST}/view?{q}",timeout=600).read())
    print("saved",a.out,f"{time.time()-t0:.0f}s")

if __name__=="__main__": main()
