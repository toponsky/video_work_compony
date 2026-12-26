#!/usr/bin/env python3
# 集4 v2 VO：全女声 woman-tight；s01/s03/s04/s05 用 执行 f2 整句（trim+atempo）；s02 拆 6 段 f 重出（整句 6.46s 太长）
import json, os, subprocess, time, urllib.request, urllib.parse, uuid, shutil
ROOT="/Users/yimingliu/视频翻拍公司"; HOST="http://192.168.178.104:8188"
D=os.path.join(ROOT,"content/output/20261227-remake-lovevs15/vo/f2"); SEG=os.path.join(D,"seg"); os.makedirs(SEG,exist_ok=True)
REF=os.path.join(ROOT,"assets/voices/woman-tight.wav"); TRIM="silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse"
S02=[("房有吗？",52),("有。",42),("车呢？",42),("有。",42),("存款？",42),("有。",42)]
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode().strip())
def upload(path,name):
    b="----f2"+uuid.uuid4().hex; data=open(path,"rb").read()
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: audio/wav\r\n\r\n".encode()+data+b"\r\n"+f"--{b}\r\nContent-Disposition: form-data; name=\"type\"\r\n\r\ninput\r\n".encode()+f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()+f"--{b}--\r\n".encode())
    return json.load(urllib.request.urlopen(urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"}),timeout=120)).get("name") or name
def graph(ref,text,seed,prefix):
    return {"1":{"class_type":"LoadAudio","inputs":{"audio":ref}},"2":{"class_type":"VoxCPM_VoiceCloning","inputs":{"trim_silence":True,"reference_audio":["1",0]}},"3":{"class_type":"VoxCPM_TTS","inputs":{"model_name":"VoxCPM2","lora_name":"None","text":text,"voice_design":"","cfg":2.0,"steps":10,"normalize_text":True,"seed":seed,"force_offload":False,"device":"cuda","dtype":"auto","voice_config":["2",0]}},"4":{"class_type":"SaveAudio","inputs":{"audio":["3",0],"filename_prefix":prefix}}}
# --- 1) 等 s05 整句出
t0=time.time()
while time.time()-t0<300 and (not os.path.exists(D+"/s05.wav") or os.path.getsize(D+"/s05.wav")<50000):
    time.sleep(3)
print("s05 ready",os.path.exists(D+"/s05.wav"),flush=True)
# --- 2) s02 6 段 f 重出（并行提交）
ref=upload(REF,"lv4f2-f.wav"); jobs={}
for i,(text,seed) in enumerate(S02):
    p=os.path.join(SEG,f"s02-{i+1:02d}-f.wav")
    if os.path.exists(p) and os.path.getsize(p)>1000: continue
    pid=json.load(urllib.request.urlopen(urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":graph(ref,text,seed,f"rd-voxcpm/lv4f2_{i}"),"client_id":"lv4f2"}).encode(),headers={"Content-Type":"application/json"}),timeout=60))["prompt_id"]
    jobs[pid]=(p,text)
print("s02 submitted",len(jobs),flush=True)
pending=dict(jobs); t1=time.time()
while pending and time.time()-t1<900:
    for pid in list(pending):
        try: h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
        except Exception: continue
        if pid not in h: continue
        auds=h[pid].get("outputs",{}).get("4",{}).get("audio",[])
        if not auds:
            if h[pid].get("status",{}).get("status_str") in ("error","failed"): print("ERR",pending[pid]); pending.pop(pid)
            continue
        it=auds[0]; q=urllib.parse.urlencode({"filename":it["filename"],"subfolder":it.get("subfolder",""),"type":it.get("type","output")})
        raw=urllib.request.urlopen(f"{HOST}/view?{q}",timeout=120).read(); p,text=pending.pop(pid)
        tmp=p+".flac"; open(tmp,"wb").write(raw)
        subprocess.run(["ffmpeg","-v","error","-y","-i",tmp,"-ar","48000","-ac","1","-c:a","pcm_s16le",p],check=True); os.remove(tmp)
        print("s02 seg",os.path.basename(p),round(dur(p),2),text,flush=True)
    if pending: time.sleep(2)
if pending: raise SystemExit("s02 TTS timeout")
# --- 3) 归一：s01/s03/s04/s05 整句 trim+atempo；s02 逐段 trim+gap+atempo
SIL="/tmp/lv4f2_sil.wav"; subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t","0.07","-c:a","pcm_s16le",SIL],check=True)
def trim(src,dst):
    subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-af",TRIM,"-ar","48000","-ac","1","-c:a","pcm_s16le",dst],check=True)
def fit(src,out):
    d=dur(src); at=1.0
    if d>2.95:
        at=min(1.45,d/2.90)
        subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-filter:a",f"atempo={at:.4f}","-ar","48000","-ac","1","-c:a","pcm_s16le",out],check=True)
    else:
        subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-ar","48000","-ac","1","-c:a","pcm_s16le",out],check=True)
    return d,at,dur(out)
log={}
for n in ["01","03","04","05"]:
    src=os.path.join(D,f"s{n}.wav"); raw=os.path.join(D,f"s{n}.raw.wav")
    if not os.path.exists(raw): shutil.copy(src,raw)
    tmp=os.path.join(D,f"s{n}.trim.wav"); trim(raw,tmp)
    d,at,d2=fit(tmp,os.path.join(D,f"s{n}.wav")); log[n]={"raw":round(dur(raw),3),"trim":round(d,3),"atempo":round(at,3),"final":round(d2,3)}; print(f"s{n}: {log[n]}",flush=True)
# s02
segs=[os.path.join(SEG,f"s02-{i+1:02d}-f.wav") for i in range(6)]
trimmed=[]
for i,p in enumerate(segs):
    tp=p.replace(".wav",".trim.wav"); trim(p,tp); trimmed.append(tp)
lst=os.path.join(SEG,"s02.list.txt")
with open(lst,"w") as f:
    for k,p in enumerate(trimmed):
        if k: f.write(f"file '{SIL}'\n")
        f.write(f"file '{p}'\n")
mix=os.path.join(SEG,"s02.mix.wav")
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-ar","48000","-ac","1","-c:a","pcm_s16le",mix],check=True)
d,at,d2=fit(mix,os.path.join(D,"s02.wav")); log["02"]={"trim":round(d,3),"atempo":round(at,3),"final":round(d2,3)}; print("s02:",log["02"],flush=True)
# --- 4) drives 3.7s 24k mono
DR=os.path.join(D,"drive"); os.makedirs(DR,exist_ok=True)
for n in ["01","02","03","04","05"]:
    subprocess.run(["ffmpeg","-v","error","-y","-i",os.path.join(D,f"s{n}.wav"),"-af","apad","-t","3.7","-ar","24000","-ac","1","-c:a","pcm_s16le",os.path.join(DR,f"vo{n}.wav")],check=True)
json.dump(log,open(os.path.join(ROOT,"state/audit/2026-12-26-0130-lv4-f2-vo.json"),"w"),ensure_ascii=False,indent=1)
print("LV4F2_VO_DONE",flush=True)
