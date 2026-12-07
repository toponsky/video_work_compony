#!/usr/bin/env python3
"""27B 逐帧审查：抽帧 → 每帧一个 llama.cpp 任务 → 汇总。
用法：python3 scripts/review27_frames.py --video a.mp4 --frames 3 [--start 0]
"""
import argparse, json, os, subprocess, time, urllib.request, urllib.error, urllib.parse, uuid

HOST="http://192.168.178.104:8188"
MODEL="Qwen3.5\\Qwen3.5-27B-Q6_K.gguf"
MMPROJ="Qwen3.5\\mmproj-F32.gguf"

SYSTEM=("你是严格的短视频审片员。只写观察到的事实，不写客套话。\n"
 "看到两个不同的人（例如年轻女性与老年女性）时，必须分别描述，不得说成同一个人换了衣服。\n"
 "输出格式：\n"
 "人物：几位，分别是谁\n"
 "手部：手指数量是否正常，有无穿模\n"
 "物体：有无多余的人或不该出现的物件\n"
 "字幕：写了什么，是否被遮挡\n"
 "瑕疵：有无 AI 痕迹\n"
 "评分：0-10\n"
 "只输出最终结论，禁止输出思考过程、修正过程、Markdown 加粗符号。")

CUSTOM="用中文审这一帧，按系统格式输出，每项一句。"

def upload(path):
    b="----p"+uuid.uuid4().hex; d=open(path,"rb").read(); n=os.path.basename(path)
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          +f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{n}\"\r\nContent-Type: image/png\r\n\r\n".encode()
          +d+b"\r\n"+f"--{b}--\r\n".encode())
    r=urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(r,timeout=180))["name"]

def graph(img, seed):
    return {
      "1":{"class_type":"LoadImage","inputs":{"image":img}},
      "2":{"class_type":"llama_cpp_model_loader","inputs":{"model":MODEL,"mmproj":MMPROJ,"chat_handler":"Qwen3.5",
            "n_ctx":8192,"vram_limit":-1,"image_min_tokens":0,"image_max_tokens":0}},
      "3":{"class_type":"llama_cpp_parameters","inputs":{"max_tokens":1200,"top_k":30,"top_p":0.9,"min_p":0.05,
            "typical_p":1,"temperature":0.2,"repeat_penalty":1,"frequency_penalty":0,"present_penalty":0,
            "mirostat_mode":0,"mirostat_eta":0.1,"mirostat_tau":5,"state_uid":-1}},
      "4":{"class_type":"llama_cpp_instruct_adv","inputs":{"llama_model":["2",0],"preset_prompt":"Empty - Nothing",
            "custom_prompt":CUSTOM,"system_prompt":SYSTEM,"inference_mode":"one by one","max_frames":2,
            "max_size":1024,"seed":seed,"force_offload":False,"save_states":False,
            "parameters":["3",0],"images":["1",0]}},
      "5":{"class_type":"PreviewAny","inputs":{"source":["4",0]}},
    }

def submit(img, seed):
    req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":graph(img,seed),"client_id":"p27"}).encode(),
                               headers={"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--video",required=True)
    ap.add_argument("--frames",type=int,default=3); ap.add_argument("--start",type=float,default=0)
    ap.add_argument("--step",type=float,default=2.0); ap.add_argument("--timeout",type=int,default=3600)
    a=ap.parse_args()
    d="/tmp/p27_"+uuid.uuid4().hex[:6]; os.makedirs(d,exist_ok=True)
    imgs=[]
    for i in range(a.frames):
        t=a.start+i*a.step
        p=os.path.join(d,f"f{i:02d}.png")
        subprocess.run(["ffmpeg","-y","-ss",str(t),"-i",a.video,"-frames:v","1",p,"-loglevel","error"])
        if os.path.exists(p): imgs.append((t,p))
    print("帧:",[(round(t,1),os.path.basename(p)) for t,p in imgs], flush=True)
    ids=[]
    for t,p in imgs:
        name=upload(p); pid=submit(name,int(t*1000)%100000+1)
        ids.append((t,pid)); print(f"  提交 t={t:.1f}s -> {pid}", flush=True)
    t0=time.time(); res={}
    while len(res)<len(ids) and time.time()-t0<a.timeout:
        for t,pid in ids:
            if t in res: continue
            h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
            if pid in h:
                st=h[pid].get("status",{})
                if st.get("status_str")=="error":
                    res[t]="ERROR: "+json.dumps(st.get("messages",[]),ensure_ascii=False)[:200]; continue
                for node in h[pid].get("outputs",{}).values():
                    if isinstance(node,dict) and node.get("text"):
                        res[t]=node["text"][0] if isinstance(node["text"],list) else node["text"]
                        break
        time.sleep(3)
    print(f"\n完成 {len(res)}/{len(ids)}  用时 {time.time()-t0:.0f}s\n")
    for t in sorted(res):
        txt=str(res[t])
        for marker in ("人物：","1.  **人物分析**","**最终输出构建**"):
            if marker in txt: txt=txt.split(marker,1)[-1]; txt=(marker if marker.startswith("人物") else "人物：")+txt; break
        print(f"=== {t:.1f}s ===")
        print(txt[:700].strip()); print()

if __name__=="__main__": main()
