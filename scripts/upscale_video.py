#!/usr/bin/env python3
"""用 ComfyUI 超分模型放大视频（4x-UltraSharp → 1080x1920）。
用法：python3 scripts/upscale_video.py --in a.mp4 --out b.mp4 [--w 1080 --h 1920] [--fps 24]
"""
import argparse, json, os, subprocess, time, urllib.request, urllib.parse, uuid

HOST="http://192.168.178.104:8188"

def upload(path):
    boundary="----dshv"+uuid.uuid4().hex
    data=open(path,"rb").read(); name=uuid.uuid4().hex[:10]+"_"+os.path.basename(path)  # 唯一名，避免并发超分撞名（2026-12-03 实测 raw.mp4 被覆盖）
    body=(f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          + f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: video/mp4\r\n\r\n".encode()
          + data + b"\r\n" + f"--{boundary}--\r\n".encode())
    req=urllib.request.Request(HOST+"/upload/image", data=body,
        headers={"Content-Type":f"multipart/form-data; boundary={boundary}"})
    return json.load(urllib.request.urlopen(req, timeout=300))["name"]

def graph(video, w, h, fps, model, cap, skip=0):
    return {
      "1":{"class_type":"VHS_LoadVideo","inputs":{"video":video,"force_rate":fps,"custom_width":0,"custom_height":0,
            "frame_load_cap":cap,"skip_first_frames":skip,"select_every_nth":1}},
      "2":{"class_type":"UpscaleModelLoader","inputs":{"model_name":model}},
      "3":{"class_type":"ImageUpscaleWithModel","inputs":{"upscale_model":["2",0],"image":["1",0]}},
      "4":{"class_type":"ImageScale","inputs":{"image":["3",0],"upscale_method":"lanczos","width":w,"height":h,"crop":"disabled"}},
      "5":{"class_type":"VHS_VideoCombine","inputs":{"images":["4",0],"frame_rate":fps,"loop_count":0,
            "filename_prefix":"upscaled","format":"video/h264-mp4","pingpong":False,"save_output":True,
            "audio":["1",2]}},
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--in",dest="src",required=True); ap.add_argument("--out",required=True)
    ap.add_argument("--w",type=int,default=1080); ap.add_argument("--h",type=int,default=1920)
    ap.add_argument("--fps",type=int,default=24); ap.add_argument("--timeout",type=int,default=3600)
    ap.add_argument("--model",default="RealESRGAN_x2plus.pth")
    ap.add_argument("--cap",type=int,default=0)
    ap.add_argument("--skip",type=int,default=0)
    a=ap.parse_args()
    src=a.src
    has_audio=subprocess.run(["ffprobe","-v","error","-select_streams","a","-show_entries","stream=codec_name","-of","csv=p=0",src],
                             capture_output=True,text=True).stdout.strip()
    if not has_audio:
        tmp="/tmp/up_silent.mp4"
        subprocess.run(["ffmpeg","-y","-i",src,"-f","lavfi","-i","anullsrc=r=48000:cl=stereo",
                        "-shortest","-c:v","copy","-c:a","aac",tmp,"-loglevel","error"])
        src=tmp; print("added silent audio",flush=True)
    name=upload(src); print("uploaded",name,flush=True)
    g=graph(name,a.w,a.h,a.fps,a.model,a.cap,a.skip)
    req=urllib.request.Request(HOST+"/prompt", data=json.dumps({"prompt":g,"client_id":"dsh"}).encode(),
                               headers={"Content-Type":"application/json"})
    pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]
    print("submitted",pid,flush=True)
    t0=time.time(); out=None
    while time.time()-t0<a.timeout:
        h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
        if pid in h:
            st=h[pid].get("status",{})
            if st.get("status_str")=="error":
                print("ERROR", json.dumps(st.get("messages",[]),ensure_ascii=False)[:300]); return
            for node in h[pid].get("outputs",{}).values():
                for k,v in node.items():
                    for it in (v if isinstance(v,list) else []):
                        if isinstance(it,dict) and it.get("filename"): out=it
            if out: break
        time.sleep(5)
    if not out: print("TIMEOUT"); return
    q=urllib.parse.urlencode({"filename":out["filename"],"subfolder":out.get("subfolder",""),"type":out.get("type","output")})
    open(a.out,"wb").write(urllib.request.urlopen(f"{HOST}/view?{q}",timeout=900).read())
    print("saved",a.out,f"{time.time()-t0:.0f}s")

if __name__=="__main__": main()
