#!/usr/bin/env python3
"""按镜头分析参考片：切点检测 → 每镜抽首/中/尾 3 帧 → 27B 逐帧审 → 汇总。
用法：python3 scripts/ref_shot_analysis.py --video a.mp4 [--threshold 0.2] [--limit 5]
"""
import argparse, json, os, re, subprocess, time, urllib.request, urllib.parse, uuid

HOST="http://192.168.178.104:8188"
MODEL="Qwen3.5\\Qwen3.5-27B-Q6_K.gguf"; MMPROJ="Qwen3.5\\mmproj-F32.gguf"
BASE="/tmp/ref_shots"; MANIFEST=f"{BASE}/manifest.json"; OUT=f"{BASE}/out.jsonl"; PIDS=f"{BASE}/pids.json"
SYSTEM=("你是严格的影片审片员，只写事实。看到不同的人/物必须分别描述。输出：\n"
 "人物或主体：是谁/什么，几位\n动作：在做什么\n场景：何处，什么时间/天气\n镜头：景别与运镜\n"
 "瑕疵：AI 痕迹或穿帮\n评分：0-10\n只输出结论，禁止输出思考过程。")

def sh(c):
    r=subprocess.run(c,shell=isinstance(c,str),capture_output=True,text=True)
    return (r.stdout or "")+(r.stderr or "")

def cuts(video, th):
    out=sh(["ffmpeg","-i",video,"-vf",f"select='gt(scene,{th})',showinfo","-f","null","-"])
    ts=[float(m.group(1)) for m in re.finditer(r"pts_time:([0-9.]+)", out)]
    return ts

def cuts_sd(video, th=15.0, adaptive=False):
    """PySceneDetect：同机位/同色温的剪辑 ffmpeg 的 scene 分数只有 0.15，会漏切。
    本片（修械厂段落）实测：ffmpeg@0.2 只切出 31 镜，画面里实际约 5 秒一镜。"""
    from scenedetect import open_video, SceneManager, ContentDetector, AdaptiveDetector
    det=(AdaptiveDetector(adaptive_threshold=max(1.0,th/6.0),min_scene_len=15,window_width=2)
         if adaptive else ContentDetector(threshold=th,min_scene_len=15))
    sm=SceneManager(); sm.add_detector(det)
    sm.detect_scenes(open_video(video), show_progress=False)
    return [s.seconds for s,_ in sm.get_scene_list()][1:]

def merge_bursts(ts, gap=1.0):
    """溶解/闪白会让一次转场连续命中多帧（24fps 下相隔 0.16s）。
    保留每串的第一个，丢掉同一串的后续帧；否则会切出 0.16s 的假镜头。"""
    out=[]
    for t in sorted(ts):
        if out and t-out[-1]<gap: continue
        out.append(t)
    return out

def frame_times(sh_):
    """每镜首/中/尾 3 帧；超过 20 秒的长镜（长摇/溶解段）每 15 秒补帧，
    否则 236 秒的段落只有 3 帧，审出来的结论没有代表性。"""
    d,s=sh_["dur"],sh_["start"]
    ts=[(tag, s+d*frac) for tag,frac in (("h",0.12),("m",0.5),("t",0.85))]
    if d>20:
        t=s+15.0; i=0
        while t < sh_["end"]-3:
            if all(abs(t-x)>1.5 for _,x in ts):
                i+=1; ts.append((f"x{i:02d}",t))
            t+=15.0
    return ts

def upload(path):
    b="----s"+uuid.uuid4().hex; d=open(path,"rb").read(); n=os.path.basename(path)
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          +f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{n}\"\r\nContent-Type: image/png\r\n\r\n".encode()
          +d+b"\r\n"+f"--{b}--\r\n".encode())
    r=urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(r,timeout=300))["name"]

def graph(img, seed):
    return {"1":{"class_type":"LoadImage","inputs":{"image":img}},
      "2":{"class_type":"llama_cpp_model_loader","inputs":{"model":MODEL,"mmproj":MMPROJ,"chat_handler":"Qwen3.5","n_ctx":8192,"vram_limit":-1,"image_min_tokens":0,"image_max_tokens":0}},
      "3":{"class_type":"llama_cpp_parameters","inputs":{"max_tokens":600,"top_k":30,"top_p":0.9,"min_p":0.05,"typical_p":1,"temperature":0.2,"repeat_penalty":1,"frequency_penalty":0,"present_penalty":0,"mirostat_mode":0,"mirostat_eta":0.1,"mirostat_tau":5,"state_uid":-1}},
      "4":{"class_type":"llama_cpp_instruct_adv","inputs":{"llama_model":["2",0],"preset_prompt":"Empty - Nothing","custom_prompt":"审这一帧","system_prompt":SYSTEM,"inference_mode":"one by one","max_frames":2,"max_size":1024,"seed":seed,"force_offload":False,"save_states":False,"parameters":["3",0],"images":["1",0]}},
      "5":{"class_type":"PreviewAny","inputs":{"source":["4",0]}}}

def submit(img,seed):
    req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":graph(img,seed),"client_id":"ref"}).encode(),headers={"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]

def clean(t):
    t=(t or "").replace("**","")
    for m in ("分析图片内容：","分析图片内容:","图片内容分析：","主体："):
        i=t.rfind(m)
        if i>=0:
            t=t[i+len(m):].strip()
            break
    out=[]
    skip_keys=("描述是谁","在做什么","在做什么","什么时间/天气","景别与运镜","AI 痕迹或穿帮","只输出结论","Constraint","Role:","思考","Thinking")
    for line in t.splitlines():
        ln=line.strip(" -*\t")
        if not ln: continue
        if any(k in ln for k in skip_keys): continue
        out.append(ln)
    return "\n".join(out)[:1200].strip()

def queue_state():
    """返回 (running, pending)；连不上返回 None（绝不能当成空队列）。"""
    try:
        q=json.load(urllib.request.urlopen(f"{HOST}/queue",timeout=10))
        return (len(q.get("queue_running",[]) or []),len(q.get("queue_pending",[]) or []))
    except Exception:
        return None

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--video",required=True)
    ap.add_argument("--threshold",type=float,default=0.2); ap.add_argument("--limit",type=int,default=0)
    ap.add_argument("--until",default=None); ap.add_argument("--harvest-only",action="store_true")
    ap.add_argument("--detector",default="content",choices=["content","adaptive","ffmpeg"])
    ap.add_argument("--content-threshold",type=float,default=15.0)
    ap.add_argument("--sample",type=int,default=0,help="只保留 N 个均匀分布的镜头（0=全部）")
    a=ap.parse_args()
    os.makedirs(BASE,exist_ok=True)
    if not os.path.exists(MANIFEST):
        dur=float(sh(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",a.video]).strip() or 0)
        if a.detector=="ffmpeg": raw=[t for t in cuts(a.video,a.threshold) if 0.5<t<dur-0.5]
        else: raw=[t for t in cuts_sd(a.video,a.content_threshold,a.detector=="adaptive") if 0.5<t<dur-0.5]
        cs=[0.0]+merge_bursts(raw,gap=1.5)+[dur]
        cs=sorted(set(round(x,2) for x in cs))
        shots=[]
        for k in range(len(cs)-1):
            s,e=cs[k],cs[k+1]
            if e-s<1.0: continue
            shots.append({"shot":len(shots)+1,"start":s,"end":e,"dur":round(e-s,2)})
        if a.limit: shots=shots[:a.limit]
        if a.sample and len(shots)>a.sample:
            step=len(shots)/a.sample
            keep=sorted({int(i*step) for i in range(a.sample)})
            shots=[shots[i] for i in keep]
            for k,x in enumerate(shots): x["shot"]=k+1
        frames=[]
        for sh_ in shots:
            for tag,t in frame_times(sh_):
                p=f"{BASE}/s{sh_['shot']:03d}_{tag}.png"
                subprocess.run(["ffmpeg","-y","-ss",f"{t:.2f}","-i",a.video,"-frames:v","1",p,"-loglevel","error"])
                if os.path.exists(p): frames.append({"file":p,"shot":sh_["shot"],"t":round(t,2)})
        json.dump({"video":a.video,"duration":dur,"shots":shots,"frames":frames},open(MANIFEST,"w"),ensure_ascii=False,indent=1)
        print(f"镜头 {len(shots)}，抽帧 {len(frames)}", flush=True)
    man=json.load(open(MANIFEST))
    pids=json.load(open(PIDS)) if os.path.exists(PIDS) else {}
    if not a.harvest_only:
        for f in man["frames"]:
            key=os.path.basename(f["file"])
            if key in pids: continue
            if a.until and time.strftime("%H:%M")>=a.until:
                print("到达截止时间", a.until); break
            name=upload(f["file"]); pids[key]=submit(name,int(f["t"]*10)+1)
            if len(pids)%10==0: json.dump(pids,open(PIDS,"w")); print(f"  已提交 {len(pids)}", flush=True)
        json.dump(pids,open(PIDS,"w")); print(f"入队 {len(pids)}", flush=True)
    done=set()
    if os.path.exists(OUT):
        for line in open(OUT,encoding="utf-8"):
            try: done.add(json.loads(line)["file"])
            except Exception: pass
    pending_since={}; retries={}
    while len(done)<len(pids):
        q=queue_state()
        for key,pid in list(pids.items()):
            if key in done: continue
            meta=next((f for f in man["frames"] if os.path.basename(f["file"])==key),{})
            try: h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=20))
            except Exception:
                h=None
            if h is not None and pid in h:
                txt=""
                for n in h[pid].get("outputs",{}).values():
                    if isinstance(n,dict) and n.get("text"):
                        txt=str(n["text"][0] if isinstance(n["text"],list) else n["text"]); break
                txt=clean(txt)
                if txt:
                    with open(OUT,"a",encoding="utf-8") as fh:
                        fh.write(json.dumps({"file":key,"shot":meta.get("shot"),"t":meta.get("t"),"text":txt},ensure_ascii=False)+"\n")
                    done.add(key); pending_since.pop(key,None)
                    continue
            # 未出结果：ComfyUI 重启会吞掉队列（history 清空），队列空且等了 3 分钟就重提
            t0=pending_since.setdefault(key,time.time())
            if q==(0,0) and time.time()-t0>180 and meta.get("file"):
                retries[key]=retries.get(key,0)+1
                if retries[key]>3:
                    print(f"  放弃 {key}（连续 3 次无输出，记失败）", flush=True)
                    with open(OUT,"a",encoding="utf-8") as fh:
                        fh.write(json.dumps({"file":key,"shot":meta.get("shot"),"t":meta.get("t"),
                                             "text":"【审片失败：连续 3 次无输出】"},ensure_ascii=False)+"\n")
                    done.add(key); pending_since.pop(key,None); continue
                print(f"  重提 {key}（第 {retries[key]} 次，队列空、history 无结果）", flush=True)
                pids[key]=submit(upload(meta["file"]),int(meta.get("t",0)*10)+1)
                pending_since[key]=time.time()
                json.dump(pids,open(PIDS,"w"))
        print(f"  已收 {len(done)}/{len(pids)}", flush=True)
        if len(done)<len(pids): time.sleep(10)
    print("全部完成", flush=True)

if __name__=="__main__": main()
