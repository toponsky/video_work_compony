#!/usr/bin/env python3
# 季可 s7 VO 重修：8×「季可？」(mm-lively, seeds 61–68 微变) 分散到 8.0s（gap 0.50s；原 8 遍挤在 3.57s + 4.43s 静音 → 后 4.4s 姐 干张嘴 + strict_qc ASR 幻觉 40+ 遍 sim 0.15）
import json, os, subprocess, time, urllib.request, urllib.parse, uuid
ROOT="/Users/yimingliu/视频翻拍公司"; HOST="http://192.168.178.104:8188"
J=os.path.join(ROOT,"content/output/20261228-remake-jike-ep1"); OUT=os.path.join(J,"vo/final2"); os.makedirs(OUT,exist_ok=True)
REF=os.path.join(ROOT,"assets/voices/mm-lively.mp3"); TRIM="silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse"
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode().strip())
def upload(path,name):
    b="----s7"+uuid.uuid4().hex; data=open(path,"rb").read()
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: audio/mpeg\r\n\r\n".encode()+data+b"\r\n"+f"--{b}\r\nContent-Disposition: form-data; name=\"type\"\r\n\r\ninput\r\n".encode()+f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()+f"--{b}--\r\n".encode())
    return json.load(urllib.request.urlopen(urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"}),timeout=120)).get("name") or name
def graph(ref,text,seed,prefix):
    return {"1":{"class_type":"LoadAudio","inputs":{"audio":ref}},"2":{"class_type":"VoxCPM_VoiceCloning","inputs":{"trim_silence":True,"reference_audio":["1",0]}},"3":{"class_type":"VoxCPM_TTS","inputs":{"model_name":"VoxCPM2","lora_name":"None","text":text,"voice_design":"","cfg":2.0,"steps":10,"normalize_text":True,"seed":seed,"force_offload":False,"device":"cuda","dtype":"auto","voice_config":["2",0]}},"4":{"class_type":"SaveAudio","inputs":{"audio":["3",0],"filename_prefix":prefix}}}
seeds=[61,62,63,64,65,66,67,68]; texts=["季可？"]*8
ref=upload(REF,"jk-s7-mm.wav"); jobs={}; paths={}
for i,(text,seed) in enumerate(zip(texts,seeds)):
    p=os.path.join(OUT,f"s07-r{i+1}.wav"); paths[i]=p
    if os.path.exists(p) and os.path.getsize(p)>1000: continue
    pid=json.load(urllib.request.urlopen(urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":graph(ref,text,seed,f"rd-voxcpm/jks7_{i}"),"client_id":"jks7"}).encode(),headers={"Content-Type":"application/json"}),timeout=60))["prompt_id"]
    jobs[pid]=i
print("submitted",len(jobs),flush=True)
pending=dict(jobs); t0=time.time()
while pending and time.time()-t0<900:
    for pid in list(pending):
        try: h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
        except Exception: continue
        if pid not in h: continue
        auds=h[pid].get("outputs",{}).get("4",{}).get("audio",[])
        if not auds:
            if h[pid].get("status",{}).get("status_str") in ("error","failed"): pending.pop(pid)
            continue
        it=auds[0]; q=urllib.parse.urlencode({"filename":it["filename"],"subfolder":it.get("subfolder",""),"type":it.get("type","output")})
        raw=urllib.request.urlopen(f"{HOST}/view?{q}",timeout=120).read(); i=pending.pop(pid)
        tmp=paths[i]+".flac"; open(tmp,"wb").write(raw)
        subprocess.run(["ffmpeg","-v","error","-y","-i",tmp,"-ar","48000","-ac","1","-c:a","pcm_s16le",paths[i]],check=True); os.remove(tmp)
        print("r",i+1,round(dur(paths[i]),2),flush=True)
    if pending: time.sleep(2)
if pending: raise SystemExit("TTS timeout")
# trim each
tr=[]
for i in range(8):
    src=paths[i]; dst=os.path.join(OUT,f"s07-r{i+1}.trim.wav")
    subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-af",TRIM,"-ar","48000","-ac","1","-c:a","pcm_s16le",dst],check=True); tr.append(dst)
print("trim",[round(dur(x),2) for x in tr],flush=True)
# arrange: start 0.12, gap 0.50, total ≤ 7.7
body=0.0
for k,x in enumerate(tr):
    body+=dur(x)+ (0.50 if k<7 else 0)
print("body",round(body,2),flush=True)
target_end=7.7
sil0=0.12; gap=max(0.35, (target_end - sil0 - sum(dur(x) for x in tr))/7.0)
print("gap used",round(gap,3),flush=True)
parts=[]; cur=0.0
def mksil(sec,path):
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t",f"{sec:.4f}","-c:a","pcm_s16le",path],check=True)
lst=os.path.join(OUT,"s07.list.txt")
with open(lst,"w") as f:
    mksil(sil0,os.path.join(OUT,"sil0.wav")); f.write(f"file '{os.path.join(OUT,'sil0.wav')}'\n"); cur=sil0
    for k,x in enumerate(tr):
        f.write(f"file '{x}'\n"); cur+=dur(x)
        if k<7:
            sp=os.path.join(OUT,f"gap{k}.wav"); mksil(gap,sp); f.write(f"file '{sp}'\n"); cur+=gap
    rem=8.0-cur
    if rem>0.01:
        sp=os.path.join(OUT,"tail.wav"); mksil(rem,sp); f.write(f"file '{sp}'\n")
mixed=os.path.join(OUT,"s07.spread.wav")
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-ar","48000","-ac","1","-c:a","pcm_s16le",mixed],check=True)
print("s07 spread dur",round(dur(mixed),3),flush=True)
subprocess.run(["ffmpeg","-v","error","-y","-i",mixed,"-af","apad","-t","8.7","-ar","24000","-ac","1","-c:a","pcm_s16le",os.path.join(OUT,"drive_vo07.wav")],check=True)
print("drive dur",round(dur(os.path.join(OUT,"drive_vo07.wav")),3))
print("JK_S07_SPREAD_DONE",flush=True)
