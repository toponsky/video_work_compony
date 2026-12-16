#!/usr/bin/env python3
"""长口播/试点 装配（WAV 源音频 + 重编码视频 + 左下「AI 生成」角标）
用法：python3 scripts/finish_longform.py <V> <spec.json> <ass> <bed.wav>
步骤：① 按 clips 实测回填 spec ② 跑 <V>/build/make_subs.py（v2）重生成 ass ③ 音频 WAV 源 + bed + loudnorm + limiter ④ 视频 concat→ass+左下角标重编码 ⑤ mux ⑥ 自检 gap
"""
import json, os, re, subprocess, sys
V, SPEC, ASS, BED = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
def d(p):
    return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],capture_output=True,text=True).stdout.strip())
s=json.load(open(SPEC,encoding="utf-8"))
os.makedirs(f"{V}/build/audios",exist_ok=True)
lines=[]; t=0.0; clips=[]
for i,x in enumerate(s["shots"]):
    n=x["n"]; kind=x.get("kind")
    p=f"{V}/clips_hd/{n}.mp4" if (kind=="dh" and os.path.exists(f"{V}/clips_hd/{n}.mp4")) else f"{V}/clips/{n}.mp4"
    cd=d(p); x["dur"]=round(cd,3); x["frames"]=round(cd*24); x["start"]=round(t,3); t+=cd; x["end"]=round(t,3)
    src=f"{V}/drv/{n}.wav" if kind=="dh" else (f"{V}/{x['audio']}" if x.get("audio") else None)
    out=f"{V}/build/audios/{i:02d}_{n}.wav"
    if src and os.path.exists(src):
        subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",src,"-af",f"apad,atrim=0:{cd:.4f}","-ar","48000","-ac","2","-c:a","pcm_s16le",out],check=True)
    else:
        subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-f","lavfi","-t",f"{cd:.4f}","-i","anullsrc=r=48000:cl=stereo","-c:a","pcm_s16le",out],check=True)
    lines.append(f"file '{os.path.abspath(out)}'"); clips.append(os.path.abspath(p))
s["duration_target"]=round(t,3)
dh=sum(x["dur"] for x in s["shots"] if x.get("kind")=="dh"); s["dh_seconds"]=round(dh,3); s["dh_ratio"]=round(dh/t,4)
json.dump(s,open(SPEC,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("backfill total",round(t,2),"DH",round(dh,2))
_ms=os.path.join(V,"build","make_subs.py")
if os.path.exists(_ms):
    r=subprocess.run([sys.executable,_ms],capture_output=True,text=True)
    print("make_subs:", (r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr).strip() else "ok")
open(f"{V}/build/audiocat.txt","w").write("\n".join(lines)+"\n")
subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-f","concat","-safe","0","-i",f"{V}/build/audiocat.txt","-ar","48000","-ac","2","-c:a","pcm_s16le",f"{V}/build/audio_clean.wav"],check=True)
subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",f"{V}/build/audio_clean.wav","-i",BED,"-filter_complex","[0:a][1:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16.0:TP=-1.5:LRA=11,alimiter=limit=0.78:level=disabled","-c:a","aac","-b:a","192k",f"{V}/build/audio_mix.m4a"],check=True)
open(f"{V}/build/concat.txt","w").write("\n".join(f"file '{c}'" for c in clips)+"\n")
subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-f","concat","-safe","0","-i",f"{V}/build/concat.txt","-c","copy",f"{V}/build/raw.mp4"],check=True)
subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",f"{V}/build/raw.mp4","-vf",f"ass={os.path.abspath(ASS)},drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='AI 生成':fontcolor=white@0.85:fontsize=30:box=1:boxcolor=black@0.38:boxborderw=8:x=40:y=H-96","-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-r","24",f"{V}/build/v.mp4"],check=True)
subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",f"{V}/build/v.mp4","-i",f"{V}/build/audio_mix.m4a","-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","copy","-shortest","-movflags","+faststart",f"{V}/final.mp4"],check=True)
print("done final")
