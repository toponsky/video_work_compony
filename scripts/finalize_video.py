#!/usr/bin/env python3
"""审查通过后再出正式版：超分 raw → 混音 → 烧字幕。
用法：python3 scripts/finalize_video.py --slug day14-ep01-drama
"""
import argparse, json, os, subprocess, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sh(c,**k): return subprocess.run(c,shell=isinstance(c,str),capture_output=True,text=True,**k)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--slug",required=True)
    ap.add_argument("--spec",default=None); ap.add_argument("--w",type=int,default=1080); ap.add_argument("--h",type=int,default=1920)
    a=ap.parse_args()
    d=os.path.join(ROOT,"content","output",a.slug)
    raw=os.path.join(d,"raw.mp4"); mixed=os.path.join(d,"mixed.wav"); subs=os.path.join(d,"subs.ass")
    for f in (raw,mixed,subs):
        if not os.path.exists(f): print("missing",f); return
    # 分块超分：每块 200 帧（约 8 秒），逐块超分后拼接，避免显存爆掉
    total=float(sh(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",raw]).stdout.strip() or 0)
    fps=24; frames=int(total*fps)+1; chunk=200
    parts=[]
    for k,skip in enumerate(range(0,frames,chunk)):
        part=os.path.join(d,f"hd_{k}.mp4")
        cap=min(chunk, frames-skip)
        r=sh([sys.executable,os.path.join(ROOT,"scripts","upscale_video.py"),"--in",raw,"--out",part,
              "--w",str(a.w),"--h",str(a.h),"--fps",str(fps),"--cap",str(cap),"--skip",str(skip)],timeout=3600)
        if os.path.exists(part) and os.path.getsize(part)>1000:
            parts.append(part); print("chunk",k,"ok",flush=True)
        else:
            print("chunk",k,"fail",r.stdout[-120:],flush=True)
    hd=os.path.join(d,"hd.mp4")
    if parts:
        lst=os.path.join(d,"hd.txt"); open(lst,"w").write("\n".join(f"file '{p}'" for p in parts))
        sh(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-c","copy",hd])
    print("upscale",os.path.exists(hd),flush=True)
    base = hd if os.path.exists(hd) else raw
    wv=os.path.join(d,"withaudio.mp4")
    sh(["ffmpeg","-y","-i",base,"-i",mixed,"-map","0:v:0","-map","1:a:0",
        "-c:v","copy","-c:a","aac","-b:a","192k","-shortest",wv])
    spec=json.load(open(a.spec,encoding="utf-8")) if a.spec else None
    hook=(spec or {}).get("hook","").replace(":","\\:").replace("'","")
    vf=f"ass={subs}"
    if hook:
        vf+=f",drawtext=text='{hook}':fontcolor=white:fontsize=58:box=1:boxcolor=black@0.75:boxborderw=22:x=(w-text_w)/2:y=150:enable='lt(t,1.6)'"
    final=os.path.join(d,"final.mp4")
    r=sh(["ffmpeg","-y","-i",wv,"-vf",vf,"-c:v","libx264","-crf","19","-preset","medium","-c:a","copy","-movflags","+faststart",final])
    print("done",final, "ok" if r.returncode==0 else r.stderr[-200:])

if __name__=="__main__": main()
