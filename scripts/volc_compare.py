#!/usr/bin/env python3
"""对比本地多版与火山版的客观指标，写报告到 reviews/。

用法：python3 scripts/volc_compare.py [slug 前缀...]
不带参数时对比 content/output 下全部 day1* 产物；带参数时只对比对应前缀。
本地版优先取 final.mp4，没有则取 preview.mp4（--preview 模式下只产 preview）。
"""
import glob, json, os, re, subprocess, sys, datetime

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def sh(c):
    r=subprocess.run(c,shell=True,capture_output=True,text=True)
    return (r.stdout or "")+(r.stderr or "")

def mun(path):
    out=sh(f"python3 {ROOT}/scripts/motion_check.py {path}")
    m=re.search(r"动作强度\s+([0-9.]+)", out); return float(m.group(1)) if m else 0.0

def db(path):
    out=sh(f"ffmpeg -hide_banner -i {path} -af volumedetect -f null -")
    m=re.search(r"mean_volume: (-?[0-9.]+) dB", out); return float(m.group(1)) if m else -99

def dur(path):
    out=sh(f"ffprobe -v error -show_entries format=duration -of csv=p=0 {path}")
    try: return float(out.strip())
    except Exception: return 0.0

def match(name, only):
    return (not only) or any(name.startswith(o) for o in only)

def main():
    only=set(sys.argv[1:])
    files=[]
    for d in sorted(glob.glob(f"{ROOT}/content/output/day1*")):
        if not os.path.isdir(d): continue
        name=os.path.basename(d)
        if not match(name,only): continue
        for cand in ("final.mp4","preview.mp4"):
            p=os.path.join(d,cand)
            if os.path.exists(p):
                files.append((p, name, "local" if cand=="final.mp4" else "local-preview"))
                break
    for f in sorted(glob.glob(f"{ROOT}/content/output/day1*-volc.mp4")):
        name=os.path.basename(f).replace("-volc.mp4","")
        if not match(name,only): continue
        files.append((f, name+"-volc", "volc"))
    rows=[]
    for f,name,kind in files:
        rows.append({"name":name,"motion":mun(f),"db":db(f),"dur":round(dur(f),1),"kind":kind})
    if not rows: print("没有可对比的文件"); return
    rows.sort(key=lambda r:(r["name"],r["kind"]))
    lines=["# 本地 vs 火山 对照（自动生成）","",f"生成时间：{datetime.datetime.now():%Y-%m-%d %H:%M}","",
           "| 文件 | 来源 | 时长 | 动作强度 | 音量 |","|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['name']} | {r['kind']} | {r['dur']}s | {r['motion']} | {r['db']} dB |")
    out=os.path.join(ROOT,"reviews",f"compare-{datetime.date.today()}.md")
    open(out,"w",encoding="utf-8").write("\n".join(lines)+"\n")
    print("\n".join(lines))
    print("saved",out)

if __name__=="__main__": main()
