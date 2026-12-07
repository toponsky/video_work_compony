#!/usr/bin/env python3
"""B 线：H3 真人短剧。每镜一张静帧 → H3 i2v（自带语音）→ 拼接 → 字幕/钩子/AI标识。
用法：python3 scripts/h3_drama.py content/dayXX/xxx.json
"""
import json, os, subprocess, sys, math, uuid

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMFY="http://192.168.178.104:8188"
STYLE=("cinematic film still, 35mm photograph, natural window light, shallow depth of field, "
       "realistic skin texture, subtle film grain, muted warm color grade, Chinese people, "
       "modern Chinese apartment, vertical composition, no text")
NEG=("cartoon, illustration, anime, 3d render, cgi, plastic skin, deformed face, extra fingers, "
     "text, letters, watermark, logo, oversaturated, blurry")

def sh(cmd, **kw):
    return subprocess.run(cmd, shell=isinstance(cmd,str), capture_output=True, text=True, **kw)

def dur(p):
    o=sh(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).stdout.strip()
    return float(o or 0)

def gen_still(prompt, dest, seed):
    sys.path.insert(0,os.path.join(ROOT,"scripts"))
    from comfy_gen import graph, run, download
    g=graph(prompt+", "+STYLE, NEG, seed, "dsh-h3-"+uuid.uuid4().hex[:6], 1080,1920)
    outs=run(g, timeout=900)
    download(outs[0], dest)

def h3_shot(image, line, voice_desc, seconds, seed, out):
    pf=out+".prompt.txt"
    p=("For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n"
       "integrated_multimodal_description: [Shot 1] Live-action cinematic vertical short-drama style, the Chinese person in "
       "<Picture 1> remains in the same setting, preserving face, hair, clothing and lighting. The camera holds a static "
       "medium close-up at eye level. They speak naturally in "+voice_desc+" (S1), <d>[Chinese] "+line+"</d> "
       "Lips move with the line, subtle breathing, minimal head movement, no other people.\n\n"
       "overall_soundscape: Quiet room tone, faint distant traffic.\n"
       "non_diegetic_music: Sparse low piano, barely audible.")
    open(pf,"w",encoding="utf-8").write(p)
    r=sh([sys.executable, os.path.join(ROOT,"scripts","h3_talk.py"),
          "--image",image,"--prompt-file",pf,"--duration",str(seconds),
          "--seed",str(seed),"--out",out], timeout=3600)
    print(r.stdout[-300:], flush=True)
    return os.path.exists(out)

def build_subs(lines, durs, path, W=1080, H=1920):
    # 简单 ASS：底部黑带 + 白字 + 关键词橙色
    hdr=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S, PingFang SC, 62, &H00FFFFFF, &H00000000, &H00000000, 1, 3, 0, 0, 2, 60, 60, 210, 1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def ts(t):
        h=int(t//3600); m=int(t%3600//60); s=t%60
        return f"{h}:{m:02d}:{s:05.2f}"
    ev=[]; acc=0.0
    for ln,d in zip(lines,durs):
        ev.append(f"Dialogue: 0,{ts(acc)},{ts(acc+d)},S,,0,0,0,,{ln}")
        acc+=d
    open(path,"w",encoding="utf-8").write(hdr+"\n".join(ev)+"\n")
    return acc

# --- GPU 互斥闸（2026-12-07 Owner 批方案 A；见 scripts/gpu_gate.py）---
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gpu_gate
except Exception:
    gpu_gate = None

def main(spec_path):
    if gpu_gate and not gpu_gate.acquire("comfy"):
        sys.exit(9)
    spec=json.load(open(spec_path,encoding="utf-8"))
    slug=spec["slug"]; outdir=os.path.join(ROOT,"content","output",slug)
    os.makedirs(outdir,exist_ok=True)
    still_dir=os.path.join(outdir,"stills"); os.makedirs(still_dir,exist_ok=True)
    clip_dir=os.path.join(outdir,"clips"); os.makedirs(clip_dir,exist_ok=True)
    clips=[]; lines=[]; durs=[]
    for i,shot in enumerate(spec["shots"],1):
        still=os.path.join(still_dir,f"shot-{i:02d}.png")
        if not os.path.exists(still):
            gen_still(shot["still"], still, shot.get("seed", 30000000+i))
            print("still",i,"ok",flush=True)
        clip=os.path.join(clip_dir,f"shot-{i:02d}.mp4")
        if not os.path.exists(clip):
            ok=h3_shot(still, shot["line"], shot.get("voice","a quiet tired young female voice"),
                       shot.get("seconds",6), shot.get("seed",40000000+i), clip)
            if not ok: print("shot fail",i); continue
            print("clip",i,"ok",flush=True)
        clips.append(clip); lines.append(shot["line"]); durs.append(dur(clip))
    if not clips: print("no clips"); return
    # 拼接
    lst=os.path.join(outdir,"concat.txt")
    open(lst,"w").write("\n".join(f"file '{c}'" for c in clips))
    rough=os.path.join(outdir,"rough.mp4")
    sh(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-c","copy",rough])
    subs=os.path.join(outdir,"subs.ass")
    total=build_subs(lines,durs,subs)
    # 钩子 + AI 标识 + 字幕
    hook=spec.get("hook","").replace(":","\\:")
    vf=(f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"ass={subs},"
        f"drawtext=text='{hook}':fontcolor=white:fontsize=64:box=1:boxcolor=black@0.75:boxborderw=24:"
        f"x=(w-text_w)/2:y=140:enable='lt(t,1.6)'")
    final=os.path.join(outdir,"final.mp4")
    sh(["ffmpeg","-y","-i",rough,"-vf",vf,"-c:v","libx264","-crf","20","-preset","medium",
        "-c:a","aac","-b:a","160k","-movflags","+faststart",final])
    print("done",final,f"{total:.1f}s")

if __name__=="__main__":
    main(sys.argv[1])
