#!/usr/bin/env python3
"""ACE-Step 生成贴合场景的 BGM（纯器乐）。用法：
python3 scripts/make_bgm.py --tags "sad piano, slow, minor key" --seconds 14 --out bgm.wav
"""
import argparse, json, os, time, urllib.request, urllib.parse

HOST="http://192.168.178.104:8188"
CKPT="Ace_Step_1.5\\ace_step_1.5_turbo_aio.safetensors"

def graph(tags, seconds, seed, prefix, bpm=72, LYRICS="[inst]", steps=8):
    return {
      "1":{"class_type":"CheckpointLoaderSimple","inputs":{"ckpt_name":CKPT}},
      "2":{"class_type":"TextEncodeAceStepAudio1.5","inputs":{"clip":["1",1],"tags":tags,
            "lyrics": LYRICS,"seed":seed,"bpm":bpm,"duration":float(seconds),"timesignature":"4",
            "language":"zh","keyscale":"D minor","generate_audio_codes":True,"cfg_scale":2.0,
            "temperature":0.85,"top_p":0.9,"top_k":0,"min_p":0.0}},
      "3":{"class_type":"ConditioningZeroOut","inputs":{"conditioning":["2",0]}},
      "4":{"class_type":"EmptyAceStep1.5LatentAudio","inputs":{"seconds":float(seconds),"batch_size":1}},
      "5":{"class_type":"KSampler","inputs":{"model":["1",0],"seed":seed,"steps":steps,"cfg":1.0,
            "sampler_name":"euler","scheduler":"simple","positive":["2",0],"negative":["3",0],
            "latent_image":["4",0],"denoise":1.0}},
      "6":{"class_type":"VAEDecodeAudio","inputs":{"samples":["5",0],"vae":["1",2]}},
      "7":{"class_type":"SaveAudio","inputs":{"audio":["6",0],"filename_prefix":prefix}},
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--tags",required=True); ap.add_argument("--seconds",type=float,default=15)
    ap.add_argument("--lyrics",default="[inst]",help="歌词；[inst]=纯器乐")
    ap.add_argument("--out",required=True); ap.add_argument("--seed",type=int,default=20261126)
    ap.add_argument("--bpm",type=int,default=72); ap.add_argument("--timeout",type=int,default=600)
    ap.add_argument("--steps",type=int,default=8,help="KSampler 步数；歌曲用 20（公司实测 8 步咬字糊）")
    a=ap.parse_args()
    g=graph(a.tags,a.seconds,a.seed,"dsh/bgm_"+uuid_str(),a.bpm,a.lyrics,a.steps)
    req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":g}).encode(),
                               headers={"Content-Type":"application/json"})
    pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]
    t0=time.time(); out=None
    while time.time()-t0<a.timeout:
        h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
        if pid in h:
            for node in h[pid].get("outputs",{}).values():
                for k,v in node.items():
                    for it in (v if isinstance(v,list) else []):
                        if isinstance(it,dict) and it.get("filename"): out=it
            if out: break
        time.sleep(3)
    if not out: print("TIMEOUT"); return
    q=urllib.parse.urlencode({"filename":out["filename"],"subfolder":out.get("subfolder",""),"type":out.get("type","output")})
    open(a.out,"wb").write(urllib.request.urlopen(f"{HOST}/view?{q}",timeout=300).read())
    print("saved",a.out)

def uuid_str():
    import uuid; return uuid.uuid4().hex[:8]

if __name__=="__main__": main()
