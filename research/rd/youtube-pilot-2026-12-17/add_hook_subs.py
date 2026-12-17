#!/usr/bin/env python3
"""给 subs_wrap 生成的 build/pilot.ass 补标题卡 hook 字幕（2 句，来自 spec s0 hook_text1/2 + hook wav 时长）。
用法：python3 add_hook_subs.py <slug>"""
import json, sys, subprocess, re
slug=sys.argv[1]; spec=f'content/{slug}.json'; O=f'content/output/{slug}'
s=json.load(open(spec,encoding='utf-8')); s0=s['shots'][0]
t1=s0.get('hook_text1'); t2=s0.get('hook_text2')
if not (t1 and t2): print('no hook texts'); sys.exit(0)
ass=f'{O}/build/pilot.ass'; txt=open(ass,encoding='utf-8').read()
if t1 in txt or t2 in txt: print('hook already in ass'); sys.exit(0)
def dur(p):
    return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout.strip())
d1=dur(f'{O}/vo/hook1.wav'); d2=dur(f'{O}/vo/hook2.wav'); s0dur=s0['dur']
def ts(t):
    h=int(t//3600); m=int((t%3600)//60); sec=t%60
    return f"{h}:{m:02d}:{sec:05.2f}"
a=0.70; b=min(a+d1, s0dur-0.2); c=b+0.35; e=min(c+d2, s0dur-0.1)
lines=[f"Dialogue: 0,{ts(a)},{ts(b)},Default,,0,0,0,,{t1}", f"Dialogue: 0,{ts(c)},{ts(e)},Default,,0,0,0,,{t2}"]
if not txt.endswith('\n'): txt+='\n'
open(ass,'w',encoding='utf-8').write(txt+'\n'.join(lines)+'\n')
print('HOOK_SUBS_ADDED',t1,'/',t2)
