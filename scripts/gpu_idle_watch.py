#!/usr/bin/env python3
"""GPU 空闲看门狗：空闲超过 N 分钟就提示该去 pulse 找段子翻拍。
只读，不自己渲染（渲染交给生产任务）。
用法：python3 scripts/gpu_idle_watch.py --idle-min 30
退出码 0=忙或刚忙过；3=已空闲超阈值（建议触发翻拍）
"""
import argparse, json, os, subprocess, sys, time, urllib.request

HOST="http://192.168.178.104:8188"
STATE="/Users/yimingliu/视频翻拍公司/state/gpu_last_busy.txt"

def queue():
    try:
        with urllib.request.urlopen(HOST+"/queue", timeout=8) as r:
            d=json.load(r)
        return len(d.get("queue_running",[])), len(d.get("queue_pending",[]))
    except Exception:
        return None, None

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--idle-min", type=float, default=30.0)
    a=ap.parse_args()
    run, pend = queue()
    now=time.time()
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    busy = (run is None) or (run>0) or (pend>0)
    if busy:
        open(STATE,"w").write(str(int(now)))
        print(f"GPU 忙（run={run} pend={pend}）"); sys.exit(0)
    last = int(open(STATE).read()) if os.path.exists(STATE) else int(now - a.idle_min*60 - 1)
    idle_min = (now-last)/60
    print(f"GPU 空闲 {idle_min:.0f} 分钟（阈值 {a.idle_min:.0f}）")
    if idle_min >= a.idle_min:
        print("IDLE_TRIGGER：该去 pulse 找 30–90 秒搞笑段子翻拍了")
        sys.exit(3)
    sys.exit(0)

if __name__=="__main__": main()
