#!/usr/bin/env python3
"""B 线 v2：静帧(锁脸描述) + H3 出画面(不说话) + IndexTTS 配音 + ASS 字幕。
用法：python3 scripts/h3_drama2.py content/dayXX/spec.json
"""
import json, os, subprocess, sys, uuid

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE=("cinematic film still, 35mm photograph, natural window light, shallow depth of field, "
       "realistic skin texture, subtle film grain, muted warm color grade, vertical composition, no text")
NEG=("cartoon, illustration, anime, 3d render, cgi, plastic skin, deformed face, extra fingers, "
     "text, letters, watermark, logo, oversaturated, blurry")

def sh(cmd, **kw):
    return subprocess.run(cmd, shell=isinstance(cmd,str), capture_output=True, text=True, **kw)

def dur(p):
    return float(sh(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).stdout.strip() or 0)

def gen_still(prompt, dest, seed):
    sys.path.insert(0,os.path.join(ROOT,"scripts"))
    from comfy_gen import graph, run, download
    g=graph(prompt+", "+STYLE, NEG, seed, "dsh-b2-"+uuid.uuid4().hex[:6], 1080,1920)
    outs=run(g, timeout=900); download(outs[0], dest)

def tts(text, dest, ref):
    from indextts_tts import synth
    synth(text, ref, dest)

def h3_silent(image, action, seconds, seed, out):
    pf=out+".prompt.txt"
    p=("For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n"
       "integrated_multimodal_description: [Shot 1] Live-action cinematic vertical short-drama style, the Chinese person in "
       "<Picture 1> remains in the same setting, preserving face, hair, clothing and lighting. "+action+" "
       "She does not speak, mouth stays closed, natural breathing, subtle micro-expression, no other people.\n\n"
       "overall_soundscape: quiet room tone only.\n"
       "non_diegetic_music: none.")
    open(pf,"w",encoding="utf-8").write(p)
    r=sh([sys.executable, os.path.join(ROOT,"scripts","h3_talk.py"),
          "--image",image,"--prompt-file",pf,"--duration",str(seconds),
          "--seed",str(seed),"--out",out], timeout=3600)
    print(r.stdout[-200:], flush=True)
    return os.path.exists(out)

def main(spec_path):
    spec=json.load(open(spec_path,encoding="utf-8"))
    slug=spec["slug"]; outdir=os.path.join(ROOT,"content","output",slug)
    for sub in ("stills","clips","vo"): os.makedirs(os.path.join(outdir,sub),exist_ok=True)
    ref=spec.get("voice_ref", os.path.join(ROOT,"content/voices/ref-zh.wav"))
    clips=[]; vos=[]; lines=[]; durs=[]
    for i,shot in enumerate(spec["shots"],1):
        still=os.path.join(outdir,"stills",f"s{i:02d}.png")
        if not os.path.exists(still):
            gen_still(shot["still"], still, shot.get("seed",31000000+i)); print("still",i,"ok",flush=True)
        vo=os.path.join(outdir,"vo",f"v{i:02d}.wav")
        if not os.path.exists(vo):
            tts(shot["line"], vo, ref); print("vo",i,"ok",round(dur(vo),2),"s",flush=True)
        d=dur(vo); sec=max(5,min(15, round(d+0.8)))
        clip=os.path.join(outdir,"clips",f"c{i:02d}.mp4")
        if not os.path.exists(clip):
            ok=h3_silent(still, shot.get("action","The camera holds a static shot as she breathes quietly."), sec, shot.get("seed",41000000+i), clip)
            if not ok: print("clip fail",i); continue
            print("clip",i,"ok",flush=True)
        clips.append(clip); vos.append(vo); lines.append(shot["line"]); durs.append(d)
    if not clips: print("no clips"); return
    # 视频拼接（静音）
    lst=os.path.join(outdir,"v.txt"); open(lst,"w").write("\n".join(f"file '{c}'" for c in clips))
    silent=os.path.join(outdir,"silent.mp4")
    sh(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-an","-c:v","copy",silent])
    # 音频拼接：每句放在对应片段起点
    aud=[]; acc=0.0; starts=[]
    for vo,c in zip(vos,clips):
        starts.append(acc); aud.append(vo); acc+=dur(c)
    inputs=[]; filt=[]
    for k,vo in enumerate(aud):
        inputs += ["-i", vo]
        delay=int(starts[k]*1000)
        filt.append(f"[{k}:a]adelay={delay}|{delay}[a{k}]")
    amix="".join(f"[a{k}]" for k in range(len(aud)))+f"amix=inputs={len(aud)}:normalize=0[aout]"
    mixed=os.path.join(outdir,"mixed.wav")
    sh(["ffmpeg","-y"]+inputs+["-filter_complex",";".join(filt)+";"+amix,"-map","[aout]","-ar","48000",mixed])
    withvoice=os.path.join(outdir,"withvoice.mp4")
    sh(["ffmpeg","-y","-i",silent,"-i",mixed,"-c:v","copy","-c:a","aac","-b:a","192k","-shortest",withvoice])
    # 字幕
    subs=os.path.join(outdir,"subs.ass")
    def ts(t):
        h=int(t//3600); m=int(t%3600//60); s=t%60
        return f"{h}:{m:02d}:{s:05.2f}"
    ev=[]; acc=0.0
    for ln,c in zip(lines,clips):
        ev.append(f"Dialogue: 0,{ts(acc)},{ts(acc+dur(c)-0.15)},S,,0,0,0,,{ln}")
        acc+=dur(c)
    hdr=f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S, PingFang SC, 58, &H00FFFFFF, &H00000000, &H00000000, 1, 3, 0, 0, 2, 50, 50, 200, 1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open(subs,"w",encoding="utf-8").write(hdr+"\n".join(ev)+"\n")
    hook=spec.get("hook","").replace(":","\\:").replace("'","")
    vf=(f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,ass={subs},"
        f"drawtext=text='{hook}':fontcolor=white:fontsize=60:box=1:boxcolor=black@0.75:boxborderw=22:"
        f"x=(w-text_w)/2:y=150:enable='lt(t,1.6)'")
    final=os.path.join(outdir,"final.mp4")
    sh(["ffmpeg","-y","-i",withvoice,"-vf",vf,"-c:v","libx264","-crf","19","-preset","medium",
        "-c:a","aac","-b:a","192k","-movflags","+faststart",final])
    print("done",final,round(sum(dur(c) for c in clips),1),"s")

if __name__=="__main__":
    main(sys.argv[1])
