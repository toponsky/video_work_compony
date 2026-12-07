#!/usr/bin/env python3
"""一次性把全部帧提交进 ComfyUI 队列，存 pid 映射；然后按映射收结果（可随时重入）。
用法：
  python3 scripts/sph_submit_all.py --video a.mp4 --fps 1            # 抽帧+全部入队
  python3 scripts/sph_submit_all.py --harvest                        # 只收结果
"""
import argparse, json, os, subprocess, time, urllib.request, urllib.parse, uuid

HOST="http://192.168.178.104:8188"
MODEL="Qwen3.5\\Qwen3.5-27B-Q6_K.gguf"; MMPROJ="Qwen3.5\\mmproj-F32.gguf"
STATE="/tmp/batch_state.json"; OUT="/tmp/batch_out.jsonl"; FRAMES="/tmp/batchframes"
SYSTEM=("你是严格的影片审片员，只写事实。不同的人必须分别描述。输出：\n"
 "人物：几位，分别是谁\n手部：手指、穿模\n物体：多余的人或物\n场景：何处，与前帧是否同一处\n"
 "字幕：写了什么、是否被挡\n瑕疵：AI 痕迹\n评分：0-10\n只输出结论，禁止输出思考过程。")

def upload(path):
    b="----u"+uuid.uuid4().hex; d=open(path,"rb").read(); n=os.path.basename(path)
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          +f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{n}\"\r\nContent-Type: image/png\r\n\r\n".encode()
          +d+b"\r\n"+f"--{b}--\r\n".encode())
    r=urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(r,timeout=300))["name"]

def graph(img,i):
    return {"1":{"class_type":"LoadImage","inputs":{"image":img}},
      "2":{"class_type":"llama_cpp_model_loader","inputs":{"model":MODEL,"mmproj":MMPROJ,"chat_handler":"Qwen3.5","n_ctx":8192,"vram_limit":-1,"image_min_tokens":0,"image_max_tokens":0}},
      "3":{"class_type":"llama_cpp_parameters","inputs":{"max_tokens":600,"top_k":30,"top_p":0.9,"min_p":0.05,"typical_p":1,"temperature":0.2,"repeat_penalty":1,"frequency_penalty":0,"present_penalty":0,"mirostat_mode":0,"mirostat_eta":0.1,"mirostat_tau":5,"state_uid":-1}},
      "4":{"class_type":"llama_cpp_instruct_adv","inputs":{"llama_model":["2",0],"preset_prompt":"Empty - Nothing","custom_prompt":"用中文审这一帧","system_prompt":SYSTEM,"inference_mode":"one by one","max_frames":2,"max_size":1024,"seed":i,"force_offload":False,"save_states":False,"parameters":["3",0],"images":["1",0]}},
      "5":{"class_type":"PreviewAny","inputs":{"source":["4",0]}}}

def submit(img,i):
    req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":graph(img,i),"client_id":"all"}).encode(),headers={"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]

def makedirs():
    os.makedirs(FRAMES,exist_ok=True)

def load_state():
    return json.load(open(STATE,encoding="utf-8")) if os.path.exists(STATE) else {"items":{}}

def save_state(s):
    json.dump(s,open(STATE,"w",encoding="utf-8"),ensure_ascii=False)

def do_submit(video,fps,until=None):
    makedirs()
    if not os.listdir(FRAMES):
        subprocess.run(["ffmpeg","-y","-i",video,"-vf",f"fps={fps}",f"{FRAMES}/f%04d.png","-loglevel","error"],check=True)
    frames=sorted(f for f in os.listdir(FRAMES) if f.endswith(".png"))
    st=load_state(); n=0
    for f in frames:
        i=int(f[1:5])
        if until and time.strftime("%H:%M")>=until:
            print(f"到达截止时间 {until}，停止提交已入队 {len(st['items'])}", flush=True); break
        if str(i) in st["items"]: continue
        name=upload(os.path.join(FRAMES,f))
        pid=submit(name,i)
        st["items"][str(i)]={"pid":pid,"f":f}
        if n%20==0: save_state(st); print(f"  已入队 {len(st['items'])}/{len(frames)}", flush=True)
        n+=1
    save_state(st); print(f"全部入队 {len(st['items'])}", flush=True)

def do_harvest():
    st=load_state(); done=set()
    if os.path.exists(OUT):
        for line in open(OUT,encoding="utf-8"):
            try: done.add(int(json.loads(line)["i"]))
            except Exception: pass
    print(f"已收 {len(done)} / 队列 {len(st['items'])}", flush=True)
    while True:
        left=[k for k in st["items"] if int(k) not in done]
        if not left: print("全部收完", flush=True); return
        for k in left:
            try:
                h=json.load(urllib.request.urlopen(f"{HOST}/history/{st['items'][k]['pid']}",timeout=20))
            except Exception: continue
            pid=st["items"][k]["pid"]
            if pid not in h: continue
            txt=""
            for n in h[pid].get("outputs",{}).values():
                if isinstance(n,dict) and n.get("text"):
                    txt=str(n["text"][0] if isinstance(n["text"],list) else n["text"]); break
            with open(OUT,"a",encoding="utf-8") as fh:
                fh.write(json.dumps({"i":int(k),"sec":int(k),"text":txt},ensure_ascii=False)+"\n")
            done.add(int(k))
        print(f"  已收 {len(done)}/{len(st['items'])}", flush=True)
        time.sleep(10)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--video"); ap.add_argument("--fps",type=float,default=1)
    ap.add_argument("--harvest",action="store_true"); ap.add_argument("--until",default=None)
    a=ap.parse_args()
    if a.harvest: return do_harvest()
    if not a.video: ap.error("需要 --video 或 --harvest")
    do_submit(a.video,a.fps,a.until)

if __name__=="__main__": main()
