#!/usr/bin/env python3
"""《潮汐站》长片渲染：分镜表 → 静帧 → H3 出片 → 逐镜响度归一化。
用法：python3 scripts/tide_render.py [--from 1 --to 20] [--until 06:00] [--resume]
"""
import argparse, json, os, re, subprocess, time, urllib.request

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SB=os.path.join(ROOT,"projects/tide-atlas/storyboard.md")
OUT=os.path.join(ROOT,"projects/tide-atlas/render")
STATE=os.path.join(OUT,"state.json")

STYLE=("cinematic film still, 16:9, photorealistic, 35mm anamorphic, natural film grain, "
       "cold desaturated palette with a single warm orange accent light, no text, no watermark")

def parse():
    shots=[]
    for line in open(SB,encoding="utf-8"):
        m=re.match(r"\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]*)\|", line)
        if not m: continue
        n=int(m.group(1)); dur=int(m.group(2))
        shots.append({"n":n,"dur":dur,"size":m.group(3).strip(),"move":m.group(4).strip(),
                      "desc":m.group(5).strip(),"sound":m.group(6).strip()})
    return shots

def still_prompt(s):
    return f"{STYLE}. {s['size']}, {s['move']}. {s['desc']}"

def free_vram():
    """只在卡空闲时清显存；有任务在跑就直接排队（2026-12-01 规则，见 comfy_queue.py）。"""
    try:
        from comfy_queue import free_gpu as _free
        return _free() == "freed"
    except Exception:
        return False

def run(cmd, timeout=None):
    r=subprocess.run(cmd,shell=True,capture_output=True,text=True,timeout=timeout)
    return r.returncode, (r.stdout or "")+(r.stderr or "")

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--from",dest="frm",type=int,default=1)
    ap.add_argument("--to",type=int,default=99); ap.add_argument("--until",default=None)
    ap.add_argument("--resume",action="store_true")
    ap.add_argument("--w",type=int,default=1344); ap.add_argument("--h",type=int,default=768)
    a=ap.parse_args()
    print(f"出片分辨率 {a.w}x{a.h}", flush=True)
    os.makedirs(OUT,exist_ok=True)
    print("释放显存（卸载 27B）:", free_vram(), flush=True)
    shots=parse(); print(f"分镜 {len(shots)} 条", flush=True)
    st=json.load(open(STATE)) if os.path.exists(STATE) else {"done":[]}
    done=set(st["done"])
    for s in shots:
        if s["n"]<a.frm or s["n"]>a.to: continue
        if s["n"] in done: continue
        if a.until and time.strftime("%H:%M")>=a.until:
            print(f"到达截止 {a.until}，停在第 {s['n']} 镜", flush=True); break
        still=os.path.join(OUT,f"s{s['n']:03d}.png"); clip=os.path.join(OUT,f"s{s['n']:03d}.mp4")
        t0=time.time()
        if not os.path.exists(still):
            rc,out=run(f'python3 scripts/tide_still.py --prompt {json.dumps(still_prompt(s),ensure_ascii=False)!r} --out {still!r}',timeout=1800)
            if rc!=0 or not os.path.exists(still):
                print(f"  [{s['n']}] 静帧失败，释放显存后重试: {out[-120:]}", flush=True)
                free_vram()
                rc,out=run(f'python3 scripts/tide_still.py --prompt {json.dumps(still_prompt(s),ensure_ascii=False)!r} --out {still!r}',timeout=1800)
                if rc!=0 or not os.path.exists(still):
                    print(f"  [{s['n']}] 再次失败，跳过", flush=True); continue
        pf=os.path.join(OUT,f"s{s['n']:03d}.txt")
        open(pf,"w",encoding="utf-8").write(
            f"cinematic 16:9 shot, {s['move']}, {s['desc']}. No talking, mouths closed, no text, no subtitles. "
            f"Photorealistic, natural motion, camera {s['move']}. Ambient sound: {s['sound']}.")
        rc,out=run(f'python3 scripts/h3_talk.py --image {still!r} --prompt-file {pf!r} --duration {s["dur"]} '
                   f'--out {clip!r} --w {a.w} --h {a.h} --seed {20261128+s["n"]}',timeout=3600)
        if rc!=0 or not os.path.exists(clip):
            print(f"  [{s['n']}] 出片失败: {out[-200:]}", flush=True); continue
        norm=os.path.join(OUT,f"s{s['n']:03d}_norm.mp4")
        run(f'ffmpeg -y -i {clip!r} -af "loudnorm=I=-16:TP=-1.5:LRA=11" -c:v copy {norm!r} -loglevel error')
        if os.path.exists(norm): os.replace(norm,clip)
        done.add(s["n"]); st["done"]=sorted(done); json.dump(st,open(STATE,"w"))
        print(f"  [{s['n']}] ok {time.time()-t0:.0f}s", flush=True)
    print(f"完成 {len(done)} 镜", flush=True)

if __name__=="__main__": main()
