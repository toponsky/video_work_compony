#!/usr/bin/env python3
"""逐帧审查：抽帧 → 每帧一个 ComfyUI 任务（批量入队）→ 汇总结论。
用法：python3 scripts/frame_review.py --video a.mp4 [--fps 2] [--model Qwen3-VL-4B-Instruct]
"""
import argparse, json, os, subprocess, time, urllib.request, urllib.error, urllib.parse, uuid

HOST="http://192.168.178.104:8188"
PROMPT=("严格审这一帧（竖屏短剧画面）：①有没有人脸，几位，是否清晰 ②手部/手指是否正常，有无穿模 "
 "③画面里有没有多余的人或不该出现的物体 ④字幕是否可读、有没有被遮挡 ⑤有无明显 AI 瑕疵。"
 "只写观察到的事实，最后一行给 0-10 的画面分。")

def upload(path, mime="image/png"):
    b="----f"+uuid.uuid4().hex; d=open(path,"rb").read(); n=os.path.basename(path)
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          +f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{n}\"\r\nContent-Type: {mime}\r\n\r\n".encode()
          +d+b"\r\n"+f"--{b}--\r\n".encode())
    r=urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(r,timeout=300))["name"]

def submit(frame, idx, model):
    g={"1":{"class_type":"LoadImage","inputs":{"image":frame}},
       "2":{"class_type":"AILab_QwenVL","inputs":{"model_name":model,"quantization":"4-bit (VRAM-friendly)",
            "attention_mode":"auto","preset_prompt":"🖼️ Detailed Analysis","custom_prompt":PROMPT,
            "max_tokens":300,"keep_model_loaded":True,"seed":42,"image":["1",0]}},
       "3":{"class_type":"SaveText","inputs":{"text":["2",0],"filename_prefix":f"fr{idx:03d}","format":"txt"}}}
    req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":g,"client_id":"fr"}).encode(),
                               headers={"Content-Type":"application/json"})
    try:
        return json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]
    except urllib.error.HTTPError as e:
        print("submit fail", idx, e.read().decode()[:200]); return None

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--video",required=True)
    ap.add_argument("--fps",type=float,default=2); ap.add_argument("--model",default="Qwen3-VL-4B-Instruct")
    ap.add_argument("--max",type=int,default=40); ap.add_argument("--timeout",type=int,default=1800)
    a=ap.parse_args()
    outdir="/tmp/frames_"+uuid.uuid4().hex[:6]; os.makedirs(outdir,exist_ok=True)
    subprocess.run(["ffmpeg","-y","-i",a.video,"-vf",f"fps={a.fps}","-frames:v",str(a.max),
                    f"{outdir}/f%03d.png","-loglevel","error"],check=True)
    frames=sorted(os.listdir(outdir))
    print(f"抽帧 {len(frames)}（{a.fps}fps）", flush=True)
    ids=[]
    for i,f in enumerate(frames):
        name=upload(os.path.join(outdir,f))
        pid=submit(name, i, a.model)
        if pid: ids.append((i,pid))
        print(f"  frame {i+1}/{len(frames)} -> {pid}", flush=True)
    print(f"已入队 {len(ids)} 个任务，等待结果…", flush=True)
    t0=time.time(); results={}
    while len(results)<len(ids) and time.time()-t0<a.timeout:
        for i,pid in ids:
            if i in results: continue
            h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
            if pid in h:
                st=h[pid].get("status",{})
                if st.get("status_str")=="error": results[i]="ERROR"; continue
                out=None
                for node in h[pid].get("outputs",{}).values():
                    for k,v in node.items():
                        for it in (v if isinstance(v,list) else []):
                            if isinstance(it,dict) and it.get("filename"): out=it
                if out:
                    q=urllib.parse.urlencode({"filename":out["filename"],"subfolder":out.get("subfolder",""),"type":out.get("type","output")})
                    results[i]=urllib.request.urlopen(f"{HOST}/view?{q}",timeout=120).read().decode("utf-8","ignore")
        time.sleep(3)
    print(f"\n完成 {len(results)}/{len(ids)}，用时 {time.time()-t0:.0f}s\n")
    for i in sorted(results):
        print(f"=== 帧 {i+1}（{i/a.fps:.1f}s）===")
        print(results[i][:500].strip())
        print()

if __name__=="__main__": main()
