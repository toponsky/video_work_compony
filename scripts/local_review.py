#!/usr/bin/env python3
"""本地审片：ComfyUI 的 VHS_LoadVideo + Qwen3-VL 分析视频，输出文字结论（不消耗我的视觉 token）。
用法：python3 scripts/local_review.py --video a.mp4 [--prompt "..."]
"""
import argparse, json, os, subprocess, time, urllib.request, urllib.error, urllib.parse, uuid

HOST="http://192.168.178.104:8188"
DEFAULT_PROMPT=("严格审片，按下面 6 条逐条判定，每条给出「通过/不通过 + 具体证据（第几秒看到了什么）」，"
 "任何一条不通过就明确写出来，不要客套：\n"
 "1. 跨镜头是否是同一个人（脸型/发型/衣服），出现换脸即不通过\n"
 "2. 手部与肢体：手指数量、关节方向、有无穿模\n"
 "3. 画面里是否出现多余的人或不该有的物体\n"
 "4. 背景是否始终是同一个房间，有没有换景\n"
 "5. 字幕是否清晰、有无遮挡人脸、有无错字\n"
 "6. 前 1 秒是否有人脸和冲突信息（没有就不通过）\n"
 "最后一行：通过 / 不通过，并写一句话理由。")

def upload(path):
    boundary="----rv"+uuid.uuid4().hex
    data=open(path,"rb").read(); name=os.path.basename(path)
    body=(f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          + f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: video/mp4\r\n\r\n".encode()
          + data + b"\r\n" + f"--{boundary}--\r\n".encode())
    req=urllib.request.Request(HOST+"/upload/image", data=body,
        headers={"Content-Type":f"multipart/form-data; boundary={boundary}"})
    return json.load(urllib.request.urlopen(req, timeout=300))["name"]

def graph(video, prompt, fps, cap, model):
    return {
      "1":{"class_type":"VHS_LoadVideo","inputs":{"video":video,"force_rate":fps,"custom_width":0,
            "custom_height":0,"frame_load_cap":cap,"skip_first_frames":0,"select_every_nth":1,"format":"AnimateDiff"}},
      "2":{"class_type":"AILab_QwenVL","inputs":{"model_name":model,
            "quantization":"4-bit (VRAM-friendly)","attention_mode":"auto",
            "preset_prompt":"📹 Video Summary","custom_prompt":prompt,"max_tokens":500,
            "seed":42,"keep_model_loaded":True,"video":["1",0]}},
      "3":{"class_type":"SaveText","inputs":{"text":["2",0],"filename_prefix":"review","format":"txt"}},
    }

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--video",required=True); ap.add_argument("--prompt",default=DEFAULT_PROMPT)
    ap.add_argument("--timeout",type=int,default=900); ap.add_argument("--fps",type=int,default=2); ap.add_argument("--model",default="Qwen3-VL-4B-Instruct"); a=ap.parse_args()
    name=upload(a.video); print("uploaded",name,flush=True)
    dur=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",a.video]).decode().strip() or 0)
    cap=min(120, max(8, int(dur*a.fps)))
    print(f"时长 {dur:.1f}s → {a.fps}fps → {cap} 帧", flush=True)
    g=json.dumps({"prompt":graph(name,a.prompt,a.fps,cap,a.model),"client_id":"dsh"}).encode()
    req=urllib.request.Request(HOST+"/prompt",data=g,
                               headers={"Content-Type":"application/json"})
    try:
        pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]
    except urllib.error.HTTPError as e:
        print("VALIDATION", e.code, e.read().decode()[:800]); return
    print("submitted",pid,flush=True)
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
        time.sleep(4)
    if not out: print("TIMEOUT"); return
    q=urllib.parse.urlencode({"filename":out["filename"],"subfolder":out.get("subfolder",""),"type":out.get("type","output")})
    txt=urllib.request.urlopen(f"{HOST}/view?{q}",timeout=120).read().decode("utf-8","ignore")
    print("--- 本地审片结论 ---")
    print(txt[:1500])
    print(f"[{time.time()-t0:.0f}s]")

if __name__=="__main__": main()
