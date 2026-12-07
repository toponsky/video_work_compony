#!/usr/bin/env python3
"""60 秒连载单集（本地版）：台词音频 → 静帧 → H3 音频驱动口型 → 拼接。
用法：python3 scripts/make_serial_ep.py --ep 1 --slug 20261205-serial-ep1
"""
import argparse, json, os, subprocess, sys

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOICE={"woman":"assets/lines/nianhuo/voices/woman.wav","mother":"assets/lines/nianhuo/voices/mother.wav"}
SCENE="assets/lines/nianhuo/scenes/living-room.png"
CHAR={"woman":"assets/lines/nianhuo/characters/woman.png","mother":"assets/lines/nianhuo/characters/mother.png"}

SEGS={
 1:[("mother","你小叔子说没收到钱"),
    ("woman","他昨天下午三点签收的，签收单我这儿有"),
    ("mother","那你去找他，我不管"),
    ("woman","东西是您送走的，我找您")],
 2:[("mother","我哪知道钱在里头，谁让你往里塞钱"),
    ("woman","塞钱是给我妈的，您凭什么转手送人"),
    ("mother","我不识字，我看不见"),
    ("woman","那这五万转账记录，也是您看不见的？")],
 3:[("mother","行，我先替你收着，过两天还你"),
    ("woman","不用过两天，现在就转"),
    ("mother","你这孩子怎么这么急"),
    ("woman","我妈等着这钱做手术")],
 4:[("mother","两万，转过去了，你看着"),
    ("woman","我说的是五万，怎么只有两万"),
    ("mother","剩下三万……被你小叔子拿走了"),
    ("woman","那是谁同意的？")],
}
BEAT={
 1:"她站在客厅里等，婆婆推门进来，两人面对面质问，镜头从全景推到中景",
 2:"婆婆摆手狡辩，儿媳举起手机怼到她面前，镜头快速推近手机屏幕",
 3:"婆婆想去抢手机，儿媳后退一步，两人拉扯，镜头横移跟随",
 4:"婆婆低头转账，把手机递给儿媳看，儿媳盯着屏幕质问，镜头推到她脸上",
}

def tts(text, voice, out):
    subprocess.run([sys.executable, os.path.join(ROOT,"scripts","indextts_tts.py"),
                    "--text",text,"--ref",os.path.join(ROOT,VOICE[voice]),"--out",out],check=True)

def build_audio(ep, outdir):
    parts=[]
    for i,(who,line) in enumerate(SEGS[ep],1):
        p=os.path.join(outdir,f"vo{ep}_{i}.wav"); tts(line,who,p); parts.append(p)
    # 拼接：句间 0.45s 静音
    lst=os.path.join(outdir,f"vo{ep}.txt")
    with open(lst,"w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    merged=os.path.join(outdir,f"vo{ep}_merged.wav")
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-c","copy",merged,"-loglevel","error"],check=True)
    return merged

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--ep",type=int,required=True)
    ap.add_argument("--slug",required=True); a=ap.parse_args()
    outdir=os.path.join(ROOT,"content","output",a.slug); os.makedirs(outdir,exist_ok=True)
    audio=build_audio(a.ep,outdir)
    dur=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",audio]).decode())
    print(f"ep{a.ep} 台词音频 {dur:.1f}s", flush=True)
    # 角色：本集两段以谁为主就用谁做静帧
    who=SEGS[a.ep][0][0]
    still=os.path.join(outdir,f"still_ep{a.ep}.png")
    if not os.path.exists(still):
        subprocess.run([sys.executable,os.path.join(ROOT,"scripts","qwen_compose.py"),
            "--scene",os.path.join(ROOT,SCENE),"--char",os.path.join(ROOT,CHAR[who]),
            "--prompt","保持这个人物的脸、发型、服装完全不变，站在客厅里，全身或七分身，自然站姿，傍晚暖光，真实摄影",
            "--denoise","0.55","--out",still,"--w","704","--h","1280"],check=True)
    clip=os.path.join(outdir,f"clip_ep{a.ep}.mp4")
    pfile=os.path.join(outdir,f"beat_ep{a.ep}.txt"); open(pfile,"w",encoding="utf-8").write(BEAT[a.ep])
    subprocess.run([sys.executable,os.path.join(ROOT,"scripts","h3_audio_drive.py"),
        "--image",still,"--audio",audio,"--prompt",pfile,
        "--out",clip,"--w","704","--h","1280","--exact"],check=True)
    print("clip",clip)

if __name__=="__main__": main()
