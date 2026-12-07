#!/usr/bin/env python3
"""动作强度检查：帧间差异低 = 画面几乎不动 = 动作慢。

用法：
  python3 scripts/motion_check.py video.mp4 [...]            # 只看分
  python3 scripts/motion_check.py --gate video.mp4 [...]     # 低于 state/production.yaml 的 action 阈值返回非 0（09-qc §11 G2 闸门）

口径：与 company/11-series.md 一致，4.0 为不达标线；4–8 记「偏慢」（算过闸但优先重出）。
"""
import subprocess, sys, json, os

def thresholds():
    """阈值来自 state/production.yaml（生产级口径），读不到就回退默认。"""
    d={"action":4.0,"dialogue":1.0,"emotion":0.5,"dead_frame":0.2}
    try:
        import yaml
        root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        c=yaml.safe_load(open(os.path.join(root,"state","production.yaml"),encoding="utf-8"))
        d.update((c.get("qc") or {}).get("motion") or {})
    except Exception:
        pass
    return d

def score(path, w=160, h=90):
    # 解码成灰度小图，算相邻帧平均绝对差
    cmd=f'ffmpeg -v error -i "{path}" -vf "scale={w}:{h},format=gray" -f rawvideo -'
    raw=subprocess.run(cmd,shell=True,capture_output=True).stdout
    n=len(raw)//(w*h)
    if n<2: return 0.0,0
    prev=raw[:w*h]; tot=0
    for i in range(1,n):
        cur=raw[i*w*h:(i+1)*w*h]
        s=0
        for a,b in zip(prev,cur):
            s+=abs(a-b)
        tot+=s/(w*h)
        prev=cur
    return tot/(n-1), n

GATE=thresholds()["action"]

def main():
    args=[a for a in sys.argv[1:] if a!="--gate"]
    gate="--gate" in sys.argv
    files=args
    bad=[]
    for f in files:
        sc,n=score(f)
        flag="慢" if sc<GATE else ("偏慢" if sc<8 else "OK")
        print(f"{f.split('/')[-1]:<24} 动作强度 {sc:5.1f}  {flag}")
        if sc<GATE: bad.append(f)
    if bad:
        print("\n需要重做（低于 %.1f，动作几乎不动）：" % GATE)
        for b in bad: print("  ", b)
    if gate and bad: sys.exit(1)

if __name__=="__main__": main()
