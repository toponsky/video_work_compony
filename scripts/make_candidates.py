#!/usr/bin/env python3
"""一题多版：同一 spec 出 N 个版本，按客观分挑最好的。
用法：python3 scripts/make_candidates.py content/day17/x.json [--variants 3]
评分：动作强度(motion) 40% + 完播估算(时长贴合) 20% + 音频达标 20% + QC 通过 20%
"""
import argparse, json, os, re, subprocess, sys, time

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def sh(c): 
    r=subprocess.run(c,shell=True,capture_output=True,text=True)
    return (r.stdout or "")+(r.stderr or "")

def motion(path):
    out=sh(f"python3 {ROOT}/scripts/motion_check.py {path!r}")
    m=re.search(r"动作强度\s+([0-9.]+)", out)
    return float(m.group(1)) if m else 0.0

def mean_db(path):
    out=sh(f"ffmpeg -hide_banner -i {path!r} -af volumedetect -f null -")
    m=re.search(r"mean_volume: (-?[0-9.]+) dB", out)
    return float(m.group(1)) if m else -99.0

def dur(path):
    out=sh(f"ffprobe -v error -show_entries format=duration -of csv=p=0 {path!r}")
    try: return float(out.strip())
    except Exception: return 0.0

def logic(path, spec):
    if not spec: return None
    out=sh(f"python3 {ROOT}/scripts/logic_review.py --video {path!r} --spec {spec!r}")
    m=re.search(r"合理性\s*([0-9.]+)\s*/\s*10", out)
    d=re.search(r"缺陷[：:]\s*([0-9]+)", out)
    return (float(m.group(1)) if m else None, int(d.group(1)) if d else 0)

def final_of(outdir):
    """预览模式产出 preview.mp4；交付模式产出 final.mp4。两个都要认。"""
    for name in ("final.mp4","preview.mp4"):
        p=os.path.join(outdir,name)
        if os.path.exists(p): return p
    return os.path.join(outdir,"final.mp4")

def score(path, spec=None, target=14.5, use_logic=True):
    mo=motion(path); md=mean_db(path); d=dur(path)
    lg,defects=logic(path,spec) if (spec and use_logic) else (None,0)
    s_mo=min(mo/8.0,1.0)*35                      # 动作强度 35
    s_lg=(lg/10.0)*15 if lg is not None else 7.5 # 合理性 15（没算出来给一半）
    s_d= max(0,1-abs(d-target)/6)*20             # 时长贴合 20
    s_a= 15 if -30<md<-8 else 0                  # 电平 15
    total=s_mo+s_lg+s_d+s_a-defects*2   # 每个缺陷扣 2 分（Owner 规则）
    return round(max(0,total),1), {"motion":mo,"logic":lg,"defects":defects,"mean_db":md,"dur":round(d,1)}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("spec"); ap.add_argument("--variants",type=int,default=3)
    ap.add_argument("--target",type=float,default=14.5,help="时长贴合目标（秒）")
    ap.add_argument("--no-logic",action="store_true",help="跳过 VLM 合理性审查（省 GPU；选版后再单独跑）")
    a=ap.parse_args()
    spec=json.load(open(a.spec,encoding="utf-8")); slug=spec["slug"]
    results=[]
    for v in range(1,a.variants+1):
        outdir=os.path.join(ROOT,"content","output",slug+(f"-v{v}" if v>1 else ""))
        final=final_of(outdir)
        if not os.path.exists(final):
            print(f"=== 生成 v{v} ===", flush=True)
            r=sh(f"python3 {ROOT}/scripts/h3_drama4.py {a.spec!r} --preview --variant {v} --seed-offset {(v-1)*777}")
            print(r[-200:], flush=True)
            final=final_of(outdir)
        if not os.path.exists(final):
            print(f"v{v} 失败，跳过", flush=True); continue
        sc,detail=score(final,a.spec,target=a.target,use_logic=not a.no_logic)
        results.append({"v":v,"path":final,"score":sc,**detail})
        print(f"v{v} 得分 {sc} {detail}", flush=True)
    if not results: print("全部失败"); return
    results.sort(key=lambda x:-x["score"])
    best=results[0]
    print("\n=== 排名 ===")
    for r in results: print(f"  v{r['v']}  {r['score']:>5}  motion={r['motion']:.1f} dur={r['dur']}s")
    print(f"\n选中 v{best['v']} -> {best['path']}")
    report={
      "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
      "versions":[{"label":f"v{r['v']}","scores":{"motion":r["motion"],"logic":r["logic"],
                   "dur":r["dur"],"mean_db":r["mean_db"],"total":r["score"]}} for r in results],
      "chosen": f"v{best['v']}",
      "reason": f"动作强度 {best['motion']:.1f}（越高越好）、合理性 {best['logic'] or '—'}/10、时长 {best['dur']}s、电平 {best['mean_db']}dB，综合分 {best['score']} 为最高",
      "summary": f"{len(results)} 个版本对比：最高 {results[0]['score']} 分（v{results[0]['v']}），最低 {results[-1]['score']} 分（v{results[-1]['v']}），相差 {round(results[0]['score']-results[-1]['score'],1)} 分",
    }
    json.dump({"slug":slug,"best":best,"all":results,"report":report},
              open(os.path.join(ROOT,"content","output",f"{slug}-picked.json"),"w"), ensure_ascii=False, indent=1)
    # 写回中台
    try:
        import urllib.request as _u
        body=json.dumps({"selection_json": json.dumps(report,ensure_ascii=False), "variant": f"v{best['v']}"}).encode()
        rq=_u.Request(f"http://192.168.178.132:8080/api/company/{slug}",data=body,
                      headers={"Content-Type":"application/json"},method="PATCH")
        _u.urlopen(rq,timeout=20).read(); print("selection report saved to 中台")
    except Exception as e:
        print("中台写入失败:", str(e)[:80])
    print(json.dumps(report,ensure_ascii=False,indent=1)[:400])

if __name__=="__main__": main()
