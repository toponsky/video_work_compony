#!/usr/bin/env python3
"""B 线 v3：素材库合成静帧 → H3 出画面 → IndexTTS 配音 → 字幕。
spec 的 shots 用 compose 字段（scene/char/prompt），不再直接文生图。
"""
import json, os, subprocess, sys, uuid
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def sh(cmd, **kw): return subprocess.run(cmd, shell=isinstance(cmd,str), capture_output=True, text=True, **kw)
def dur(p): return float(sh(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).stdout.strip() or 0)

def compose(scene, char, prompt, dest, seed, denoise=0.85, neg=""):
    r=sh([sys.executable, os.path.join(ROOT,"scripts","qwen_compose.py"),
          "--scene",scene,"--char",char,"--prompt",prompt,"--seed",str(seed),
          "--denoise",str(denoise),"--neg",neg,"--out",dest], timeout=1800)
    return os.path.exists(dest)

def tts(text, dest, ref):
    from indextts_tts import synth
    synth(text, ref, dest)

def h3_silent(image, action, seconds, seed, out):
    pf=out+".prompt.txt"
    p=("For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n"
       "integrated_multimodal_description: [Shot 1] Live-action cinematic vertical short-drama style, the Chinese person in "
       "<Picture 1> remains in the same setting, preserving face, hair, clothing, room and lighting. "+action+" "
       "No speech, mouth stays closed, natural breathing, subtle micro-expression, no other people, camera static.\n\n"
       "overall_soundscape: quiet room tone only.\nnon_diegetic_music: none.")
    open(pf,"w",encoding="utf-8").write(p)
    r=sh([sys.executable, os.path.join(ROOT,"scripts","h3_talk.py"),
          "--image",image,"--prompt-file",pf,"--duration",str(seconds),
          "--seed",str(seed),"--out",out], timeout=3600)
    return os.path.exists(out)

def main(spec_path):
    spec=json.load(open(spec_path,encoding="utf-8"))
    slug=spec["slug"]; outdir=os.path.join(ROOT,"content","output",slug)
    for s in ("stills","clips","vo"): os.makedirs(os.path.join(outdir,s),exist_ok=True)
    default_ref=spec.get("voice_ref", os.path.join(ROOT,"content/voices/ref-zh.wav"))
    clips=[]; vos=[]; lines=[]
    for i,shot in enumerate(spec["shots"],1):
        still=os.path.join(outdir,"stills",f"s{i:02d}.png")
        if not os.path.exists(still):
            c=shot["compose"]
            ok=compose(os.path.join(ROOT,c["scene"]), os.path.join(ROOT,c["char"]), c["prompt"], still,
                       shot.get("seed",51000000+i), c.get("denoise",0.85), c.get("neg",""))
            print("still",i,ok,flush=True)
            if not ok: continue
        vo=os.path.join(outdir,"vo",f"v{i:02d}.wav")
        if not os.path.exists(vo):
            vref = os.path.join(ROOT, shot["voice"]) if shot.get("voice") else default_ref
            tts(shot["line"], vo, vref); print("vo",i,round(dur(vo),2),"ref=",os.path.basename(vref),flush=True)
        d=dur(vo); sec=max(5,min(15,round(d+0.8)))
        clip=os.path.join(outdir,"clips",f"c{i:02d}.mp4")
        if not os.path.exists(clip):
            ok=h3_silent(still, shot.get("action","She stands still and breathes quietly."), sec, shot.get("seed",61000000+i), clip)
            print("clip",i,ok,flush=True)
            if not ok: continue
        clips.append(clip); vos.append(vo); lines.append(shot["line"])
    if not clips: print("no clips"); return
    lst=os.path.join(outdir,"v.txt"); open(lst,"w").write("\n".join(f"file '{c}'" for c in clips))
    silent=os.path.join(outdir,"silent.mp4")
    sh(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-an","-c:v","copy",silent])
    inputs=[]; filt=[]; acc=0.0
    for k,(vo,c) in enumerate(zip(vos,clips)):
        inputs+=["-i",vo]; d=int(acc*1000); filt.append(f"[{k}:a]adelay={d}|{d}[a{k}]"); acc+=dur(c)
    amix="".join(f"[a{k}]" for k in range(len(vos)))+f"amix=inputs={len(vos)}:normalize=0[aout]"
    mixed=os.path.join(outdir,"mixed.wav")
    sh(["ffmpeg","-y"]+inputs+["-filter_complex",";".join(filt)+";"+amix,"-map","[aout]","-ar","48000",mixed])
    wv=os.path.join(outdir,"withvoice.mp4")
    sh(["ffmpeg","-y","-i",silent,"-i",mixed,"-c:v","copy","-c:a","aac","-b:a","192k","-shortest",wv])
    def ts(t):
        h=int(t//3600); m=int(t%3600//60); s=t%60; return f"{h}:{m:02d}:{s:05.2f}"
    ev=[]; acc=0.0
    for ln,c in zip(lines,clips):
        ev.append(f"Dialogue: 0,{ts(acc)},{ts(acc+dur(c)-0.15)},S,,0,0,0,,{ln}"); acc+=dur(c)
    subs=os.path.join(outdir,"subs.ass")
    hdr="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S, PingFang SC, 56, &H00FFFFFF, &H00000000, &H00000000, 1, 3, 0, 0, 2, 50, 50, 210, 1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open(subs,"w",encoding="utf-8").write(hdr+"\n".join(ev)+"\n")
    hook=spec.get("hook","").replace(":","\\:").replace("'","")
    vf=(f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,ass={subs},"
        f"drawtext=text='{hook}':fontcolor=white:fontsize=58:box=1:boxcolor=black@0.75:boxborderw=22:"
        f"x=(w-text_w)/2:y=150:enable='lt(t,1.6)'")
    final=os.path.join(outdir,"final.mp4")
    sh(["ffmpeg","-y","-i",wv,"-vf",vf,"-c:v","libx264","-crf","19","-preset","medium","-c:a","aac","-b:a","192k","-movflags","+faststart",final])
    print("done",final)

if __name__=="__main__": main(sys.argv[1])
