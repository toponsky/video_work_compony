#!/usr/bin/env python3
"""通用短视频生产：spec.json → mp4（TTS + 渲染 + BGM + 字幕）"""
import json, os, subprocess, sys, math, urllib.request, urllib.parse, time

W,H,FPS=1080,1920,30
PI="pi5@192.168.178.132"
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT="/System/Library/Fonts/STHeiti Medium.ttc"

PALETTES={
 "comedy":{"bg":(255,243,214),"ink":(28,26,22),"accent":(230,90,40),"sub":(120,100,60)},
 "news":{"bg":(248,246,242),"ink":(26,26,30),"accent":(196,40,40),"sub":(110,106,100)},
 "music":{"bg":(24,22,30),"ink":(240,236,230),"accent":(220,120,200),"sub":(170,160,180)},
 "drama":{"bg":(246,240,230),"ink":(40,34,28),"accent":(180,90,60),"sub":(120,104,88)},
}

def sh(cmd, **kw):
    r=subprocess.run(cmd,shell=isinstance(cmd,str),capture_output=True,text=True,**kw)
    if r.returncode!=0: raise RuntimeError(r.stderr[-800:])
    return r.stdout

def tts(lines, voice, workdir):
    """在 Pi 上逐句合成，回传 wav，返回 [(file,dur)]。lines 可为 str 或 {"text","voice"}"""
    os.makedirs(workdir,exist_ok=True)
    norm=[]
    for ln in lines:
        if isinstance(ln,dict): norm.append({"text":ln["text"],"voice":ln.get("voice",voice)})
        else: norm.append({"text":ln,"voice":voice})
    payload=json.dumps({"lines":norm,"voice":voice})
    remote=f"~/ttsjob/{os.path.basename(workdir)}"
    sh(f"ssh -o BatchMode=yes {PI} 'mkdir -p {remote}'")
    with open("/tmp/ttsjob.json","w") as f: f.write(payload)
    sh(f"scp -q /tmp/ttsjob.json {PI}:{remote}/job.json")
    remote_py=r'''
import asyncio, edge_tts, json, subprocess, sys, os
job=json.load(open("job.json"))
os.makedirs("wav",exist_ok=True)
meta=[]
async def run():
    for i,item in enumerate(job["lines"],1):
        text=item["text"]; voice=item.get("voice", job["voice"])
        p=f"wav/{i:02d}.mp3"
        await edge_tts.Communicate(text, voice, rate=job.get("rate","+0%")).save(p)
        d=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode().strip())
        meta.append({"i":i,"file":p,"dur":d,"text":text})
    json.dump(meta,open("meta.json","w"),ensure_ascii=False)
asyncio.run(run())
'''
    with open("/tmp/ttsjob.py","w") as f: f.write(remote_py)
    sh(f"scp -q /tmp/ttsjob.py {PI}:{remote}/run.py")
    sh(f"ssh -o BatchMode=yes {PI} 'cd {remote} && python3 run.py'")
    sh(f"scp -q {PI}:{remote}/meta.json {workdir}/meta.json")
    sh(f"scp -q -r {PI}:{remote}/wav/. {workdir}/")
    meta=json.load(open(os.path.join(workdir,"meta.json")))
    return [(os.path.join(workdir,os.path.basename(m["file"])),m["dur"],m["text"]) for m in meta]

def build_audio(items, workdir, bgm=None, bgm_gain=0.08):
    """items: [(file,dur,text)] -> voice.wav（按顺序拼接，句间 0.25s）"""
    inputs=[]; filters=[]; parts=[]
    t=0.0; starts=[]
    for idx,(f,d,_) in enumerate(items):
        inputs+=["-i",f]
        ms=int(t*1000)
        filters.append(f"[{idx}:a]aresample=48000,adelay={ms}|{ms}[a{idx}]")
        parts.append(f"[a{idx}]")
        starts.append(t); t+=d+0.25
    total=t
    mix="".join(parts)+f"amix=inputs={len(items)}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[v]"
    filters.append(mix)
    out=os.path.join(workdir,"voice.wav")
    subprocess.run(["ffmpeg","-y"]+inputs+["-filter_complex",";".join(filters),"-map","[v]","-ar","48000",out],capture_output=True)
    if bgm and os.path.exists(bgm):
        out2=os.path.join(workdir,"mix.wav")
        subprocess.run(["ffmpeg","-y","-i",out,"-i",bgm,"-filter_complex",
            f"[1:a]volume={bgm_gain},afade=t=in:st=0:d=1.2[a1];[0:a][a1]amix=inputs=2:duration=first:normalize=0[out]",
            "-map","[out]","-ar","48000",out2],capture_output=True)
        out=out2
    return out, starts, total

def main(spec_path):
    spec=json.load(open(spec_path,encoding="utf-8"))
    slug=spec["slug"]; ttype=spec["type"]; pal=PALETTES[ttype]
    outdir=os.path.join(ROOT,"content","output",slug)
    work=os.path.join(outdir,"work"); os.makedirs(work,exist_ok=True)
    scenes=spec.get("scenes") or []
    scene_files=[]
    if scenes:
        sys.path.insert(0,os.path.join(ROOT,"scripts"))
        from comfy_gen import graph, run, download, P as CP, N as CN
        imgdir=os.path.join(outdir,"scenes"); os.makedirs(imgdir,exist_ok=True)
        for i,sc in enumerate(scenes,1):
            dest=os.path.join(imgdir,f"scene-{i:02d}.png")
            if not os.path.exists(dest):
                pos=sc["prompt"]+", "+spec.get("style",CP)
                neg=spec.get("negative",CN)+", "+sc.get("neg","")
                g=graph(pos, neg, sc.get("seed",20261123+i), f"d1-{slug}-{i}", 1080,1920)
                outs=run(g, timeout=600)
                download(outs[0], dest)
            scene_files.append(dest)
            print("scene",i,"ok",flush=True)

    if spec.get("audio"):
        audio_path=spec["audio"] if os.path.isabs(spec["audio"]) else os.path.join(ROOT,spec["audio"])
        durs=spec.get("line_durs")
        total=float(__import__("subprocess").check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",audio_path]).decode().strip())
        lines=spec["lines"]
        if not durs:
            durs=[total/len(lines)]*len(lines)
        items=[]; acc=0.0
        for ln,dur in zip(lines,durs):
            items.append((audio_path,dur,ln)); acc+=dur
        voice=audio_path
        starts=[]; t=0.0
        for _,dur,_ in items: starts.append(t); t+=dur
        print("song mode", total, flush=True)
    else:
        print("TTS...",flush=True)
        items=tts(spec["lines"], spec.get("voice","zh-CN-XiaoxiaoNeural"), work)
    if not spec.get("audio"):
        print("audio...",flush=True)
        voice,starts,total=build_audio(items, work, spec.get("bgm"), spec.get("bgm_gain",0.08))
    print(f"总时长 {total:.2f}s",flush=True)
    # 渲染
    from PIL import Image, ImageDraw, ImageFont
    def F(s): return ImageFont.truetype(FONT,s)
    bg=tuple(pal["bg"]); ink=tuple(pal["ink"]); acc=tuple(pal["accent"]); sub=tuple(pal["sub"])
    # 背景纹理
    import random
    rnd=random.Random(hash(slug)%1000)
    base=Image.new("RGB",(W,H),bg); d=ImageDraw.Draw(base)
    for _ in range(90):
        x,y=rnd.randint(0,W),rnd.randint(0,H); r=rnd.randint(8,60)
        c=tuple(max(0,min(255,int(v+rnd.randint(-10,10)))) for v in bg)
        d.ellipse([x-r,y-r,x+r,y+r],fill=c)
    bg_img=base

    def wrap(text,font,maxw):
        out=[];cur=""
        for ch in text:
            if d.textlength(cur+ch,font=font)<=maxw: cur+=ch
            else: out.append(cur); cur=ch
        if cur: out.append(cur)
        return out

    n_sc=len(scene_files)
    per_scene=max(1,math.ceil(len(items)/n_sc)) if n_sc else 1
    scene_imgs=[Image.open(f).convert("RGB").resize((W,H)) for f in scene_files]

    def frame(t):
        im=bg_img.copy(); d=ImageDraw.Draw(im)
        idx=0
        for i,s in enumerate(starts):
            e=s+items[i][1]+0.25
            if s<=t<e: idx=i; break
            if s<=t: idx=i
        if scene_imgs:
            si=min(n_sc-1, idx//per_scene)
            # Ken Burns：按该场景内进度缓慢推近 6%
            seg_start=si*per_scene
            seg_len=min(per_scene, len(items)-seg_start)
            local_t=(idx-seg_start+min(1,max(0,(t-starts[idx])/(items[idx][1]+0.25))))
            prog_sc=min(1.0, max(0.0, local_t/max(1,seg_len)))
            z=1.0+0.06*prog_sc
            # 反 PPT 门：每镜开头 0.35 秒做一次「入画冲击」，制造状态变化
            if prog_sc < 0.35:
                k=max(0.0, 1.0-(prog_sc/0.35))
                z += 0.09*k
            # 最后一句（笑点）快速推近
            is_last = (idx == len(items)-1)
            if is_last and prog_sc > 0.35:
                z += 0.10*min(1.0,(prog_sc-0.35)/0.4)
            cw,ch=int(W/z),int(H/z)
            base=scene_imgs[si]
            left=int((W-cw)*0.5); top=int((H-ch)*0.45)
            im=base.crop((left,top,left+cw,top+ch)).resize((W,H)); d=ImageDraw.Draw(im)
            ov=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
            od.rectangle([0,H*0.55,W,H],fill=(0,0,0,120))
            im=Image.alpha_composite(im.convert("RGBA"),ov).convert("RGB"); d=ImageDraw.Draw(im)
        s=starts[idx]; prog=(t-s)/(items[idx][1]+0.25)
        text=items[idx][2]
        # 系列标签（右上角）
        if spec.get("series"):
            stxt = f"第 {spec['series'].get('ep','1')} 集"
            tw = d.textlength(stxt, font=F(30))
            d.rounded_rectangle([(W-tw-80, 96), (W-50, 152)], radius=24, fill=(0, 0, 0))
            d.text((W-tw-65, 106), stxt, font=F(30), fill=(255, 255, 255))

        # 类型标签（移到右下角，避免与顶部大字钩子/人脸抢位；2026-11-29 改）
        bw=d.textlength(spec.get("badge",ttype),font=F(30))+56
        d.rounded_rectangle([(W-bw-60,H-214),(W-60,H-158)],radius=28,fill=acc)
        d.text((W-bw-32,H-206),spec.get("badge",ttype),font=F(30),fill=(255,255,255))
        # 主文本（场景模式：底部深色带；纯文字模式：屏幕中央）
        if scene_imgs:
            band_top=int(H*0.70); band_bot=H-150
            # 半透明底框（09-qc 第 6 项），不要纯黑大块（首帧纯黑 ≤10%；2026-11-29 改）
            ovb=Image.new("RGBA",(W,H),(0,0,0,0)); odb=ImageDraw.Draw(ovb)
            odb.rectangle([0,band_top,W,band_bot],fill=(0,0,0,110))
            im=Image.alpha_composite(im.convert("RGBA"),ovb).convert("RGB"); d=ImageDraw.Draw(im)
            if spec.get("hook") and t < 1.6:
                text = ""
            maxw=W-120
            font=F(78); lines=[]
            for size in ((78,70,64,58,52,46) if text else (78,)):
                fnt=F(size); ls=wrap(text,fnt,maxw)
                if len(ls)==1:
                    font,lines=fnt,ls; break
                if len(ls)==2 and d.textlength(ls[-1],font=fnt)>=0.35*maxw:
                    font,lines=fnt,ls; break
                font,lines=fnt,ls
            lines=lines[:3]
            lh=font.size+24
            y0=band_top+(band_bot-band_top-len(lines)*lh)//2
            for li,ln in enumerate(lines):
                appear=int(len(ln)*min(1,max(0,(t-s)/0.30)))
                shown=ln[:appear]
                segs=[]; rest=shown
                for kw in spec.get("keywords",[]):
                    if kw and kw in rest:
                        pre,rest=rest.split(kw,1)
                        segs.append((pre,(255,255,255))); segs.append((kw,acc))
                segs.append((rest,(255,255,255)))
                seg_total=sum(d.textlength(x,font=font) for x,_ in segs)
                x=(W-seg_total)/2
                for seg,col in segs:
                    if not seg: continue
                    d.text((x,y0+li*lh),seg,font=font,fill=col)
                    x+=d.textlength(seg,font=font)
        else:
            maxw=W-160
            font=None; lines=None
            for size in (78,70,64,58,52,46):
                fnt=F(size); ls=wrap(text,fnt,maxw)
                if len(ls)==1:
                    font,lines=fnt,ls; break
                # 两行时要求第二行不能太短（避免「的。」单独成行）
                if len(ls)==2 and d.textlength(ls[1],font=fnt) >= 0.35*maxw:
                    font,lines=fnt,ls; break
                font,lines=fnt,ls
            total_h=len(lines)*(font.size+22)
            y0=(H-total_h)//2
            for li,ln in enumerate(lines):
                appear=int(len(ln)*min(1,max(0,(t-s)/0.35)))
                shown=ln[:appear]
                w=d.textlength(shown,font=font)
                d.text(((W-w)/2,y0+li*(font.size+22)),shown,font=font,fill=ink)
        # 前 1.6 秒：大字钩子
        if spec.get("hook") and t < 1.6:
            ovh=Image.new("RGBA",(W,H),(0,0,0,0)); odh=ImageDraw.Draw(ovh)
            odh.rectangle([0,H*0.03,W,H*0.15],fill=(0,0,0,175))
            im=Image.alpha_composite(im.convert("RGBA"),ovh).convert("RGB"); d=ImageDraw.Draw(im)
            hf=None; hlines=[]
            for size in (84,76,68,60,54,48):
                fnt=F(size); ls=wrap(spec["hook"],fnt,W-150)
                if len(ls)==1: hf, hlines = fnt, ls; break
            if hf is None:
                for size in (68,60):
                    fnt=F(size); ls=wrap(spec["hook"],fnt,W-150)
                    if len(ls)<=2: hf, hlines = fnt, ls; break
            if hf is None: hf=F(56); hlines=wrap(spec["hook"],hf,W-150)[:2]
            hh=len(hlines)*(hf.size+16)
            hy=H*0.03+((H*0.12)-hh)//2
            for li,ln in enumerate(hlines):
                tw=d.textlength(ln,font=hf)
                d.text(((W-tw)/2,hy+li*(hf.size+16)),ln,font=hf,fill=(255,255,255))

        # 结尾引导
        if t>total-1.2:
            ov2=Image.new("RGBA",(W,H),(0,0,0,0)); od2=ImageDraw.Draw(ov2)
            od2.rectangle([0,H*0.42,W,H*0.58],fill=(0,0,0,150))
            im=Image.alpha_composite(im.convert("RGBA"),ov2).convert("RGB"); d=ImageDraw.Draw(im)
            cta=spec.get("cta", "" if spec.get("end_hook") else "你怎么看？评论区聊聊")
            tw=d.textlength(cta,font=F(64))
            d.text(((W-tw)/2,H*0.47),cta,font=F(64),fill=(255,255,255))

        # 底部进度条
        d.rounded_rectangle([(80,H-120),(W-80,H-104)],radius=8,fill=tuple(min(255,v+30) for v in bg))
        d.rounded_rectangle([(80,H-120),(80+int((W-160)*min(1,t/total)),H-104)],radius=8,fill=acc)
        # AI 标识
        d.text((70,H-90),"AI 生成",font=F(24),fill=sub)
        return im

    n=int(total*FPS)
    proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),
        "-i","-","-i",voice,"-map","0:v","-map","1:a","-t",f"{total:.3f}",
        "-c:v","libx264","-crf","18","-preset","medium","-pix_fmt","yuv420p",
        "-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-movflags","+faststart",
        os.path.join(outdir,"final.mp4")],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    for i in range(n):
        proc.stdin.write(frame(i/FPS).tobytes())
    try:
        proc.stdin.close()
    except Exception:
        pass
    err=proc.stderr.read().decode()[-900:]
    proc.wait()
    if proc.returncode!=0: print("FFMPEG ERR:",err)
    print("done", os.path.join(outdir,"final.mp4"), proc.returncode, flush=True)
    if spec.get("end_hook"):
        sh([sys.executable, os.path.join(ROOT,"scripts","add_end_hook.py"),
            "--video",os.path.join(outdir,"final.mp4"),"--text",spec["end_hook"],
            "--hold",str(spec.get("end_hold",1.3)),"--y","0.58"])
        print("end_hook ok", flush=True)

if __name__=="__main__":
    main(sys.argv[1])
