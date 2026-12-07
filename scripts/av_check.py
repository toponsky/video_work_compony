#!/usr/bin/env python3
"""检查视频/音频时长是否一致（H3 原生出声的坑：音轨比画面长会踩尾段静音/杂音）。"""
import subprocess, sys, json

def dur(p, sel="v:0"):
    out=subprocess.run(["ffprobe","-v","error","-select_streams",sel,"-show_entries","stream=duration",
                        "-of","default=nw=1:nk=1",p],capture_output=True,text=True).stdout.strip().splitlines()
    return float(out[0]) if out and out[0] not in ("N/A","") else None

def main():
    bad=0
    for p in sys.argv[1:]:
        v=dur(p,"v:0"); a=dur(p,"a:0")
        if v is None or a is None:
            print(f"{p}: 缺流 v={v} a={a}"); bad+=1; continue
        diff=abs(v-a)
        flag="OK" if diff<=0.15 else "MISMATCH"
        if diff>0.15: bad+=1
        print(f"{p}: 视频 {v:.2f}s 音频 {a:.2f}s 差 {diff:.2f}s  {flag}")
    sys.exit(1 if bad else 0)

if __name__=="__main__": main()
