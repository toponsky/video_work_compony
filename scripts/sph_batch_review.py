#!/usr/bin/env python3
"""批量逐帧审查（27B）：抽帧→分批上传→分批入队→增量存盘→可断点续跑。
用法：python3 scripts/sph_batch_review.py --video a.mp4 --out /tmp/review.jsonl [--fps 1] [--chunk 40]
"""
import argparse, json, os, subprocess, time, urllib.request, urllib.error, urllib.parse, uuid

HOST="http://192.168.178.104:8188"
MODEL="Qwen3.5\\Qwen3.5-27B-Q6_K.gguf"
MMPROJ="Qwen3.5\\mmproj-F32.gguf"
SYSTEM=("你是严格的短视频/长片审片员，只写事实。看到不同的人必须分别描述。输出格式：\n"
 "人物：几位，分别是谁\n手部：手指数量、有无穿模\n物体：有无多余的人或物\n"
 "场景：这是什么地方，与前帧是否同一处\n字幕：写了什么，是否被挡\n瑕疵：AI 痕迹\n评分：0-10\n"
 "只输出最终结论，禁止输出思考过程。")
CUSTOM="用中文审这一帧，按格式输出，每项一句。"

def upload(path):
    b="----b"+uuid.uuid4().hex; d=open(path,"rb").read(); n=os.path.basename(path)
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          +f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{n}\"\r\nContent-Type: image/png\r\n\r\n".encode()
          +d+b"\r\n"+f"--{b}--\r\n".encode())
    r=urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(r,timeout=300))["name"]

def graph(img, seed):
    return {
      "1":{"class_type":"LoadImage","inputs":{"image":img}},
      "2":{"class_type":"llama_cpp_model_loader","inputs":{"model":MODEL,"mmproj":MMPROJ,"chat_handler":"Qwen3.5",
            "n_ctx":8192,"vram_limit":-1,"image_min_tokens":0,"image_max_tokens":0}},
      "3":{"class_type":"llama_cpp_parameters","inputs":{"max_tokens":700,"top_k":30,"top_p":0.9,"min_p":0.05,
            "typical_p":1,"temperature":0.2,"repeat_penalty":1,"frequency_penalty":0,"present_penalty":0,
            "mirostat_mode":0,"mirostat_eta":0.1,"mirostat_tau":5,"state_uid":-1}},
      "4":{"class_type":"llama_cpp_instruct_adv","inputs":{"llama_model":["2",0],"preset_prompt":"Empty - Nothing",
            "custom_prompt":CUSTOM,"system_prompt":SYSTEM,"inference_mode":"one by one","max_frames":2,
            "max_size":1024,"seed":seed,"force_offload":False,"save_states":False,
            "parameters":["3",0],"images":["1",0]}},
      "5":{"class_type":"PreviewAny","inputs":{"source":["4",0]}},
    }

def submit(name, seed):
    req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":graph(name,seed),"client_id":"batch"}).encode(),
                               headers={"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]

def done_set(out):
    s=set()
    if os.path.exists(out):
        for line in open(out,encoding="utf-8"):
            try: s.add(json.loads(line)["i"])
            except Exception: pass
    return s

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--video",required=True); ap.add_argument("--out",required=True)
    ap.add_argument("--fps",type=float,default=1); ap.add_argument("--chunk",type=int,default=40)
    ap.add_argument("--dir",default="/tmp/batchframes"); ap.add_argument("--maxto",type=int,default=0)
    a=ap.parse_args()
    os.makedirs(a.dir,exist_ok=True)
    if not os.listdir(a.dir):
        subprocess.run(["ffmpeg","-y","-i",a.video,"-vf",f"fps={a.fps}","-q:v","3",f"{a.dir}/f%04d.png","-loglevel","error"],check=True)
    frames=sorted(f for f in os.listdir(a.dir) if f.endswith(".png"))
    if a.maxto: frames=frames[:a.maxto]
    print(f"帧数 {len(frames)}", flush=True)
    finished=done_set(a.out); print(f"已完成 {len(finished)}，续跑", flush=True)
    t0=time.time()
    for s in range(0,len(frames),a.chunk):
        chunk=frames[s:s+a.chunk]
        ids=[]
        for f in chunk:
            i=int(f[1:5])
            if i in finished: continue
            name=upload(os.path.join(a.dir,f))
            pid=submit(name,i); ids.append((i,pid))
        print(f"  批次 {s//a.chunk+1}: 入队 {len(ids)}", flush=True)
        pending=dict(ids)
        while pending:
            for i,pid in list(pending.items()):
                try:
                    h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
                except Exception: continue
                if pid not in h: continue
                st=h[pid].get("status",{})
                txt=""
                if st.get("status_str")!="error":
                    for n in h[pid].get("outputs",{}).values():
                        if isinstance(n,dict) and n.get("text"):
                            txt=str(n["text"][0] if isinstance(n["text"],list) else n["text"]); break
                with open(a.out,"a",encoding="utf-8") as fh:
                    fh.write(json.dumps({"i":i,"sec":round(i/a.fps,1),"text":txt},ensure_ascii=False)+"\n")
                pending.pop(i)
            time.sleep(3)
        print(f"  批次完成，累计 {len(done_set(a.out))}/{len(frames)}  用时 {(time.time()-t0)/60:.1f} 分钟", flush=True)
    print("全部完成", flush=True)

if __name__=="__main__": main()
