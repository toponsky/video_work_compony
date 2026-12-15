#!/usr/bin/env python3
"""longform-03 后处理：DH dur=引擎实长 5.167/段（142 帧含防切尾）+ 减载 1 段 DH→图表旁白（DH 17 段）。"""
import json, re
p='content/2026-12-17/20261217-longform-03.json'; d=json.load(open(p,encoding='utf-8'))
def c(s): return len(re.sub(r'[，。、；：？！\s]','',s))
# 减载：取“原因2 收束句”或最后一段 DH 改图表
dh=[s for s in d['shots'] if s['kind']=='dh']
if len(dh) > 17:
    tgt=dh[12] if '不专业' in dh[12]['line'] else dh[-1]
    ch=[s['n'] for s in d['shots'] if s['kind']=='chart']
    tgt['kind']='chart'; tgt['seg']=f"ch{len(ch)+1:02d}"; tgt['n']=tgt['seg']
    tgt['audio']=f"vo/{tgt['seg']}.wav"; tgt['card']='cards/s3-prop.png'; tgt.pop('first_frame',None)
    tgt['dur']=round(c(tgt['line'])/4.6,2)
for s in d['shots']:
    if s['kind']=='dh': s['dur']=5.167
t=0.0
for s in d['shots']:
    s['start']=round(t,3); t+=s['dur']; s['end']=round(t,3); s['frames']=round(s['dur']*24)
dh=[s for s in d['shots'] if s['kind']=='dh']; dhs=sum(s['dur'] for s in dh)
d['duration_target']=round(t,3); d['dh_seconds']=round(dhs,3); d['dh_ratio']=round(dhs/t,4)
json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(f'DH {len(dh)} 段 {dhs:.1f}s (≈{dhs*24*3.79/3600:.2f}h) | 总 {t:.2f}s ({t/60:.2f}min)')
