#!/usr/bin/env python3
"""本地单镜 15 秒：一张首帧 + 三段式动作描述 → H3 一次生成 15 秒（不拼镜，无接缝漂移）。
用法：python3 scripts/h3_single.py --scene assets/scenes/living-room-v2.png --char assets/characters/woman.png \
        --beat "..." --out content/output/xxx/single15.mp4 [--duration 15]
"""
import argparse, json, os, subprocess, sys

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--scene",required=True); ap.add_argument("--char",required=True)
    ap.add_argument("--beat",required=True,help="三段式动作描述（0-5s… 5-10s… 10-15s…）")
    ap.add_argument("--out",required=True); ap.add_argument("--duration",type=int,default=15)
    ap.add_argument("--seed",type=int,default=76000101); ap.add_argument("--prop")
    a=ap.parse_args()
    outdir=os.path.dirname(a.out); os.makedirs(outdir,exist_ok=True)
    still=os.path.join(outdir,"single_still.png")
    if not os.path.exists(still):
        cmd=[sys.executable,os.path.join(ROOT,"scripts","qwen_compose.py"),
             "--scene",os.path.join(ROOT,a.scene),"--char",os.path.join(ROOT,a.char),
             "--prompt","Cinematic film still, vertical 9:16, full body visible, wearing dark leather shoes. "+a.beat[:180],
             "--out",still,"--seed",str(a.seed)]
        if a.prop: cmd+=["--prop",os.path.join(ROOT,a.prop)]
        r=subprocess.run(cmd,capture_output=True,text=True)
        print("still:",r.returncode, (r.stdout or r.stderr)[-120:], flush=True)
        if not os.path.exists(still): sys.exit("静帧失败")
    pf=os.path.join(outdir,"single15.txt")
    open(pf,"w",encoding="utf-8").write(
        "Vertical 9:16 cinematic short drama, one continuous take, no cuts, photorealistic.\n"
        "Full body visible, she is wearing dark leather shoes. Keep the room and her clothes exactly as the first frame.\n"
        + a.beat + "\n"
        "Fast decisive movements, no slow motion, no talking to camera without action, no text.")
    r=subprocess.run([sys.executable,os.path.join(ROOT,"scripts","h3_talk.py"),
        "--image",still,"--prompt-file",pf,"--duration",str(a.duration),
        "--out",a.out,"--seed",str(a.seed),"--w","640","--h","1152"],capture_output=True,text=True)
    print((r.stdout or r.stderr)[-200:])
    print("exists", os.path.exists(a.out))

if __name__=="__main__": main()
