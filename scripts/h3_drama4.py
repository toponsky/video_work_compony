#!/usr/bin/env python3
"""B 线 v4：素材合成静帧 → IndexTTS(按角色音色) → H3 音频驱动(嘴跟着说) → 超分 → 字幕。
用法：python3 scripts/h3_drama4.py content/dayXX/spec.json
"""
import json, os, re, subprocess, sys, time, urllib.request, uuid
VARIANT="1"   # 版本号：候选 v1/v2/v3，修改 v1.1/v1.2（见 company/10-h3-prompt.md §13）
SEED_OFF=0
SKIP_SPEC_CHECK=False
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def sh(cmd, **kw): return subprocess.run(cmd, shell=isinstance(cmd,str), capture_output=True, text=True, **kw)
def dur(p): return float(sh(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).stdout.strip() or 0)

def compose(scene, char, prompt, dest, seed, denoise=0.9, neg="", prop=None):
    cmd=[sys.executable, os.path.join(ROOT,"scripts","qwen_compose.py"),
         "--scene",scene,"--char",char,"--prompt",prompt,"--seed",str(seed),
         "--denoise",str(denoise),"--neg",neg,"--out",dest]
    if prop: cmd += ["--prop", prop]   # 第三张参考图：双人戏（第 3 人/另一角色）
    r=sh(cmd, timeout=1800)
    return os.path.exists(dest)

def free_gpu():
    """出图前清显存：Qwen 连续出图会把 20G 模型换出到内存，速度从 4s/it 掉到 110s/it。

    2026-12-01 Owner 规则（见 roles/rd-manager.md §队列）：
    ComfyUI 在跑任务时**不等**——直接把任务 POST 进队列；但这时也**不要 /free**，
    否则会把正在跑的那条 job 的模型挤掉。所以只在队列空的时候清显存。
    """
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from comfy_queue import free_gpu as _free
        r=_free()
        if r=="skipped-busy":
            print("free skipped：卡上有任务在跑（排队即提交，不打断别人）", flush=True)
    except Exception as e:
        print("free warn", e, flush=True)

def tts(text, dest, ref):
    from indextts_tts import synth
    synth(text, ref, dest)

def static_clip(image, audio, out, w=640, h=1152):
    d=dur(audio)+0.5
    r=sh(["ffmpeg","-y","-loop","1","-i",image,"-i",audio,"-t",str(d),
          "-vf",f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
                f"zoompan=z='min(1.12,1+0.12*on/{int(d*24)})':d=1:s={w}x{h}:fps=24,format=yuv420p",
          "-c:v","libx264","-crf","18","-c:a","aac","-b:a","192k","-shortest",out], timeout=300)
    return os.path.exists(out)

def drive(image, audio, action, out, seed, w=640, h=1152, camera="Camera holds a static medium close-up.", two=False, note="", people=None, last=None, silent=False, native=False, line="", seconds=4.5):
    pf=out+".prompt.txt"
    if native:
        # 2026-12-03：新线主持人没有审定音色，也不许 TTS。本地版让 H3 自己出声（原生音轨），
        # 台词按 10-h3-prompt §3 写成 (S1) + 时间锚 + 语速，成片保留这条原声轨。
        body=("the person in <Picture 1> remains in the same room, preserving face, hair, clothing, room and lighting. "
              +camera+" "+action+" She looks at the camera and says in a clear young female voice with a measured "
              "speaking rate (S1): <d>[Chinese] "+line+"</d> Natural blinking, subtle head movement, no other people.")
    elif two:
        who=people or "Chinese women"
        body=(f"the two {who} in <Picture 1> remain in the same room, preserving both faces, hair, clothing, room and "
              "lighting. "+camera+" "+action+" "+note+" Natural blinking, subtle head movement, no other people.")
    else:
        lips=("Her lips stay closed and she does not speak. " if silent
              else "Their lips move naturally as they speak. ")
        body=("the person in <Picture 1> remains in the same room, preserving face, hair, clothing, room and lighting. "
              +camera+" "+action+" "+lips+"Natural blinking, subtle head movement, no other people.")
    p=("For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n"
       "integrated_multimodal_description: [Shot 1] Live-action cinematic vertical short-drama style, "+body+"\n\n"
       "overall_soundscape: quiet room tone only.\nnon_diegetic_music: none.")
    open(pf,"w",encoding="utf-8").write(p)
    extra = ["--last", last] if last else []
    if native:
        inargs=["--audio","none","--seconds",str(seconds),"--exact"]
    else:
        inargs=["--audio",audio]
    r=sh([sys.executable, os.path.join(ROOT,"scripts","h3_audio_drive.py"),
          "--image",image,"--prompt",pf,"--out",out,"--seed",str(seed),"--w",str(w),"--h",str(h)]+inargs+extra, timeout=3600)
    return os.path.exists(out)

def person_present(scene_path, still_path, thresh=0.25):
    """静帧里到底有没有人。

    2026-12-01 新增：denoise 0.82 时 Qwen 会原样吐出空场景（s01.png 变成空厨房），
    后面的 H3 白跑一镜。这里拿合成图和原场景做像素差——空镜只有 10% 像素变，
    有人时 50–60% 变，用 25% 分线足够稳，且不花 GPU。
    """
    try:
        from PIL import Image
        import numpy as np
        a = Image.open(scene_path).convert("RGB").resize((432, 768))
        b = Image.open(still_path).convert("RGB").resize((432, 768))
        x = np.asarray(a, dtype=np.float32); y = np.asarray(b, dtype=np.float32)
        frac = (np.abs(x - y).max(axis=2) > 40).mean()
        print(f"person_check {os.path.basename(still_path)} changed={frac*100:.1f}%", flush=True)
        return bool(frac >= thresh)
    except Exception as e:
        print("person_check warn", e, flush=True)
        return True

def _speech_end(clip):
    """返回最后一段人声结束的时间（用于原生出声按人声裁，不切字）。"""
    r = sh(["ffmpeg","-hide_banner","-i",clip,"-af","silencedetect=noise=-32dB:d=0.25","-f","null","-"])
    err = r.stderr or ""
    starts = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", err)]
    d = dur(clip)
    if starts and (not ends or ends[-1] <= starts[-1]):
        return min(starts[-1], d)
    return d


def _wrap(line, n=16):
    """ASS 一行最多 n 个汉字（1080 宽、46 号），超长在标点处断两行；否则两边会被切掉。"""
    if len(line) <= n:
        return line
    cut = None
    for i in range(min(len(line), n), max(0, n - 6), -1):
        if line[i-1] in "，。！？；：、,.!?;:":
            cut = i
            break
    if cut is None:
        cut = n
    head, tail = line[:cut], line[cut:]
    if len(tail) > n:
        return head + "\\N" + "…"
    return head + "\\N" + tail


# --- GPU 互斥闸（2026-12-07 Owner 批方案 A；见 scripts/gpu_gate.py）---
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gpu_gate
except Exception:
    gpu_gate = None

def main(spec_path, preview=False, stills_only=False):
    if gpu_gate and not gpu_gate.acquire("comfy"):
        sys.exit(9)
    # 出片前 spec 闸门（2026-11-30 Owner 规则）：音色未登记 / 角色与音色性别不符 /
    # 双人镜缺三参考图 prop —— 一律不许开始出片。规则见 company/10-h3-prompt.md §10–§12。
    if not SKIP_SPEC_CHECK:
        r=sh([sys.executable, os.path.join(ROOT,"scripts","check_spec.py"), spec_path])
        print((r.stdout or r.stderr).strip(), flush=True)
        if r.returncode!=0:
            print("spec 校验未通过，停止出片（--skip-spec-check 可绕过，但不得用于交付）", flush=True)
            sys.exit(4)
    spec=json.load(open(spec_path,encoding="utf-8"))
    native=bool(spec.get("native_audio"))
    slug=spec["slug"]; outdir=os.path.join(ROOT,"content","output",slug)
    if str(VARIANT) != "1": outdir=outdir+f"-v{VARIANT}"
    # 版本纪律（10-h3-prompt §13）：不许在同目录覆盖重出，旧成片先挪成 final-v<旧版>.mp4 留档
    archive_done=False
    old=os.path.join(outdir,"final.mp4")
    if os.path.exists(old) and not preview and not stills_only:
        keep=os.path.join(outdir,f"final-v{VARIANT}.mp4")
        if os.path.exists(keep):
            keep=os.path.join(outdir,f"final-v{VARIANT}-{uuid.uuid4().hex[:4]}.mp4")
        os.replace(old,keep); archive_done=True; print("ARCHIVE",os.path.relpath(keep,ROOT),flush=True)
    for s in ("stills","vo","clips"): os.makedirs(os.path.join(outdir,s),exist_ok=True)
    # 制作工时（中台「制作生产」列）：记录本轮开始/结束，供 upload_assets 回填
    prodp=os.path.join(outdir,"prod.json")
    prod={}
    if os.path.exists(prodp):
        try: prod=json.load(open(prodp,encoding="utf-8"))
        except Exception: prod={}
    if archive_done: prod["started_at"]=time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
    prod.setdefault("started_at", time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()))
    prod.pop("finished_at", None)
    json.dump(prod, open(prodp,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
    clips=[]; lines=[]
    for i,shot in enumerate(spec["shots"],1):
        still=os.path.join(outdir,"stills",f"s{i:02d}.png")
        if not os.path.exists(still):
            free_gpu()
            c=shot["compose"]
            scene_p=os.path.join(ROOT,c["scene"])
            for attempt in range(3):
                seed=(shot.get("seed",71000000+i)+SEED_OFF)+attempt*101
                ok=compose(scene_p, os.path.join(ROOT,c["char"]), c["prompt"], still,
                           seed, c.get("denoise",0.9), c.get("neg",""),
                           os.path.join(ROOT,c["prop"]) if c.get("prop") else None)
                if not ok:
                    continue
                if person_present(scene_p, still):
                    break
                print(f"still {i} 空镜（无人），换 seed {seed} 重出", flush=True)
                os.remove(still)
            print("still",i,ok,flush=True)
            if not ok or not os.path.exists(still): continue
        if stills_only:
            continue
        end_still=None
        if shot.get("end_prompt"):
            end_still=os.path.join(outdir,"stills",f"s{i:02d}_end.png")
            if not os.path.exists(end_still):
                free_gpu()
                c=shot["compose"]
                compose(os.path.join(ROOT,c["scene"]), os.path.join(ROOT,c["char"]), shot["end_prompt"], end_still,
                        (shot.get("seed",71000000+i)+SEED_OFF)+777, c.get("denoise",0.9), c.get("neg",""),
                        os.path.join(ROOT,c["prop"]) if c.get("prop") else None)
                print("end still",i,os.path.exists(end_still),flush=True)
            if not os.path.exists(end_still):
                end_still=None
        vo=os.path.join(outdir,"vo",f"v{i:02d}.wav")
        silent=bool(shot.get("silent"))
        if native:
            pass
        elif not os.path.exists(vo):
            if silent:
                # 静默镜：用等长静音当驱动音轨，口型闭合；成片只留 BGM/环境音 + 字幕
                d_sil=float(shot.get("dur") or 4.2)
                sh(["ffmpeg","-y","-v","error","-f","lavfi","-i","anullsrc=r=24000:cl=mono",
                    "-t",f"{d_sil:.2f}","-c:a","pcm_s16le",vo])
                print("vo",i,round(dur(vo),2),"SILENT",flush=True)
            else:
                ref=os.path.join(ROOT, shot["voice"]) if shot.get("voice") else os.path.join(ROOT,"assets/voices/mother.wav")
                tts(shot["line"], vo, ref); print("vo",i,round(dur(vo),2),"ref",os.path.basename(ref),flush=True)
        clip=os.path.join(outdir,"clips",f"c{i:02d}.mp4")
        if not os.path.exists(clip):
            if shot.get("static"):
                ok=static_clip(still, vo, clip)
            else:
                ok=drive(still, vo, shot.get("action","She looks at the camera."), clip, (shot.get("seed",81000000+i)+SEED_OFF),
                         camera=shot.get("camera","Camera holds a static medium close-up."),
                         two=bool(shot.get("two_shot")), note=shot.get("drive_note",""), people=shot.get("people"),
                         last=end_still, silent=silent, native=native, line=shot.get("line",""),
                         seconds=float(shot.get("dur") or 4.5))
            print("clip",i,ok,flush=True)
            if not ok: continue
        clips.append(clip); lines.append(shot["line"])
    if stills_only:
        print(f"stills-only done -> {outdir}/stills（先过 G0 再开 H3）", flush=True)
        return
    if not clips: print("no clips"); return
    # 按 VO 长度裁掉静音尾巴（company/03-sop-video.md §3.2 / 10-h3-prompt §10.1）：
    # H3 单镜有 5 秒下限，短台词会被撑到 5.17 秒，空转 >15% 不过闸。
    # 镜长 = 台词 + 0.3 秒；已有片段也裁（幂等），这样预览/终版空转都能过。
    for k, clip in enumerate(clips):
        vo = os.path.join(outdir, "vo", f"v{k+1:02d}.wav")
        if native:
            # 原生出声按 spec 的 dur 裁齐（H3 会按 +0.5s 并凑 17 帧倍数，容易到 7s）
            try:
                target = float((spec.get("shots") or [])[k].get("dur") or 5.0)
            except Exception:
                target = 5.0
            # 只裁尾巴静音，不切人声
            target = min(dur(clip), max(target, _speech_end(clip) + 0.35))
            if dur(clip) > target + 0.08:
                tmp = clip + ".trim.mp4"
                sh(["ffmpeg", "-y", "-v", "error", "-i", clip, "-t", f"{target:.3f}",
                    "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-c:a", "aac", "-b:a", "192k", tmp])
                if os.path.exists(tmp):
                    os.replace(tmp, clip)
                    print(f"trim native {os.path.basename(clip)} -> {target:.2f}s", flush=True)
            continue
        if not os.path.exists(vo):
            continue
        target = dur(vo) + 0.30
        if dur(clip) > target + 0.05:
            tmp = clip + ".trim.mp4"
            sh(["ffmpeg", "-y", "-v", "error", "-i", clip, "-t", f"{target:.3f}",
                "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-an", tmp])
            if os.path.exists(tmp):
                os.replace(tmp, clip)
                print(f"trim {os.path.basename(clip)} -> {target:.2f}s (VO {dur(vo):.2f}s)", flush=True)
    lst=os.path.join(outdir,"v.txt"); open(lst,"w").write("\n".join(f"file '{c}'" for c in clips))
    raw=os.path.join(outdir,"raw.mp4")
    if native:
        # 保留 H3 原生音轨（不替换、不叠第二层人声）
        sh(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-c:v","copy","-c:a","aac","-ar","48000",raw])
    else:
        sh(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-an","-c:v","copy",raw])
    print("concat done",round(dur(raw),1),"s",flush=True)
    if preview:
        base = raw
        print("preview mode: skip upscale", flush=True)
    else:
        up=os.path.join(outdir,"upscaled.mp4")
        # 断点续跑：已有比全部片段新的超分文件就不再重跑（2026-11-30 夜间批次被中断时补的）
        newest_clip=max((os.path.getmtime(c) for c in clips), default=0)
        if os.path.exists(up) and os.path.getmtime(up) > newest_clip:
            print("upscale reused", up, flush=True)
        else:
            r=sh([sys.executable, os.path.join(ROOT,"scripts","upscale_video.py"),"--in",raw,"--out",up,
                  "--w","1080","--h","1920","--fps","24"], timeout=3600)
            print("upscale", os.path.exists(up), r.stdout[-150:], flush=True)
        base = up if os.path.exists(up) else raw
    if native:
        # 原生出声：画面与音轨都在 clips/raw 里，不再做 VO 混音
        print("native audio: keep H3 original track", flush=True)
    if not native:
        # 用我们自己的 TTS 音轨替换 H3 生成的音轨（H3 只会念我们给的那段，其余是噪音）
        inputs=[]; filt=[]; acc=0.0
        for k,(c) in enumerate(clips):
            vo=os.path.join(outdir,"vo",f"v{k+1:02d}.wav")
            if native or not os.path.exists(vo):
                continue
            inputs+=["-i",vo]; d=int(acc*1000); filt.append(f"[{k}:a]adelay={d}|{d}[a{k}]"); acc+=dur(c)
        total_video=sum(dur(c) for c in clips)
        amix="".join(f"[a{k}]" for k in range(len(clips)))+f"amix=inputs={len(clips)}:normalize=0,apad[aout]"
        mixed=os.path.join(outdir,"mixed.wav")
        # 台词比镜头短时必须 apad 补静音到画面长度，否则 -shortest 会把最后一镜尾巴切掉（2026-11-30 b14 实测少了 2.7s）
        sh(["ffmpeg","-y"]+inputs+["-filter_complex",";".join(filt)+";"+amix,"-map","[aout]","-ar","48000",
            "-t",f"{total_video:.3f}",mixed])
        # BGM：按场景生成纯器乐，压在配音下面
        tags=spec.get("bgm_tags","sad solo piano, slow, sparse, melancholic, no drums")
        total=dur(mixed)
        bgm=os.path.join(outdir,"bgm.wav")
        if spec.get("bgm", True) and not (os.path.exists(bgm) and dur(bgm) >= total-0.5):
            sh([sys.executable, os.path.join(ROOT,"scripts","make_bgm.py"),"--tags",tags,
                "--seconds",str(min(30,max(6,round(total+1)))),"--out",bgm], timeout=900)
        # 室内底噪：H3 的原声被丢弃后，纯 BGM 会显得「太干净」，补一层低音量棕色噪声
        room=os.path.join(outdir,"room.wav")
        sh(["ffmpeg","-y","-v","error","-f","lavfi","-i",
            f"anoisesrc=color=brown:amplitude=0.25:duration={round(total+1,2)}",
            "-af","lowpass=f=900,highpass=f=60",room])
        if os.path.exists(bgm):
            bed=os.path.join(outdir,"mixed_bgm.wav")
            fc=("[1:a]acompressor=threshold=0.05:ratio=3:attack=8:release=180,volume=0.50,"
                f"afade=t=in:st=0:d=1.2,afade=t=out:st={max(0.0,total-1.0):.2f}:d=1.0[bgm];"
                "[2:a]volume=0.08[room];[0:a][bgm][room]amix=inputs=3:duration=first:normalize=0,"
                "alimiter=limit=0.95[out]")
            sh(["ffmpeg","-y","-i",mixed,"-i",bgm,"-i",room,"-filter_complex",fc,
                "-map","[out]","-ar","48000",bed])
            mixed=bed
        withaudio=os.path.join(outdir,"withaudio.mp4")
        # 显式映射：base（超分后可能带静音轨）只取视频，mixed 取音频，避免默认选到静音轨
        sh(["ffmpeg","-y","-i",base,"-i",mixed,"-map","0:v:0","-map","1:a:0",
            "-c:v","copy","-c:a","aac","-b:a","192k","-shortest",withaudio])
        base=withaudio
    # 字幕
    def ts(t):
        h=int(t//3600); m=int(t%3600//60); s=t%60; return f"{h}:{m:02d}:{s:05.2f}"
    ev=[]; acc=0.0
    for ln,c in zip(lines,clips):
        ev.append(f"Dialogue: 0,{ts(acc)},{ts(acc+dur(c)-0.1)},S,,0,0,0,,{_wrap(ln)}"); acc+=dur(c)
    subs=os.path.join(outdir,"subs.ass")
    hdr="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S, Songti SC, 46, &H00FFFFFF, &H00000000, &H00000000, 1, 1, 4, 0, 2, 50, 50, 220, 1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open(subs,"w",encoding="utf-8").write(hdr+"\n".join(ev)+"\n")
    hook=spec.get("hook","").replace(":","\\:").replace("'","")
    vf=(f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,ass={subs},"
        f"drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='{hook}':"
        f"fontcolor=white:fontsize=56:bordercolor=black@0.9:borderw=4:"
        f"x=(w-text_w)/2:y=150:enable='lt(t,1.6)',"
        # 09-qc 第 8 项：左下角常驻「AI 生成」标识（2026-11-30 夜间批次补）
        f"drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='AI 生成':"
        f"fontcolor=white@0.85:fontsize=32:box=1:boxcolor=black@0.45:boxborderw=10:"
        f"x=40:y=h-80")
    final=os.path.join(outdir,"preview.mp4" if preview else "final.mp4")
    sh(["ffmpeg","-y","-i",base,"-vf",vf,"-c:v","libx264","-crf","19","-preset","medium",
        "-c:a","aac","-b:a","192k","-movflags","+faststart",final])
    # 2026-12-03：end_hook 已按 check_spec 要求写进末镜台词/字幕，不再叠一层黑底勾子
    # （Owner 口径：字幕只描边、无底衬；叠加会重复且带黑框）
    # 交付前守门：静音成片直接报错（2026-11-27 出过 -91dB 的静音片）
    r=sh(["ffmpeg","-hide_banner","-i",final,"-af","volumedetect","-f","null","-"])
    m=re.search(r"mean_volume: (-?[0-9.]+) dB", r.stderr or "")
    if m and float(m.group(1)) < -45:
        print(f"SILENT_FINAL mean={m.group(1)}dB 请检查音轨映射", flush=True)
        sys.exit(3)
    prod["finished_at"]=time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
    json.dump(prod, open(prodp,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
    print("done",final)

if __name__=="__main__":
    import argparse as _ap
    p=_ap.ArgumentParser(); p.add_argument("spec"); p.add_argument("--preview",action="store_true")
    p.add_argument("--variant",type=str,default="1",help="版本号：候选 1/2/3，修改 1.1/1.2（10-h3-prompt §13）")
    p.add_argument("--seed-offset",type=int,default=0)
    p.add_argument("--skip-spec-check",action="store_true",help="绕过出片前 spec 闸门（仅供排查，不得用于交付）")
    p.add_argument("--stills-only",action="store_true",help="只出静帧，供 G0 预审；不出 H3")
    a=p.parse_args()
    VARIANT=str(a.variant).strip()
    if VARIANT[:1] in ("v","V"): VARIANT=VARIANT[1:]   # 允许 --variant v1.1 与 --variant 1.1
    if not VARIANT: VARIANT="1"
    SEED_OFF=a.seed_offset
    globals()["SKIP_SPEC_CHECK"]=a.skip_spec_check
    main(a.spec, preview=a.preview, stills_only=a.stills_only)
