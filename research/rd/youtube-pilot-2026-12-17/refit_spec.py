#!/usr/bin/env python3
"""按实际 clip 时长回填 spec 时间轴（DH 实际 124/119 帧 ≠ build_spec 估算）。
用法：python3 refit_spec.py <slug>"""
import json, sys, subprocess, pathlib
slug=sys.argv[1]; spec=f'content/{slug}.json'; O=f'content/output/{slug}'
s=json.load(open(spec,encoding='utf-8'))
def dur(p):
    r=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout.strip()
    return float(r)
t=0.0; dh_s=0.0; ch_s=0.0; parts=[]
for sh in s['shots']:
    n=sh['n']
    p=f"{O}/clips_hd/{n}.mp4" if sh['kind']=='dh' else f"{O}/clips/{n}.mp4"
    d=dur(p)
    frames=sh['frames'] if sh['kind'] in ('card',) else int(round(d*24))
    sh['dur']=round(d,3); sh['frames']=frames; sh['start']=round(t,3); sh['end']=round(t+d,3); t+=d
    if sh['kind']=='dh': dh_s+=d
    elif sh['kind']=='chart': ch_s+=d
    parts.append((n,round(d,2)))
s['duration_target']=round(t,3); s['dh_seconds']=round(dh_s,3); s['dh_ratio']=round(dh_s/t,4)
est=s.get('backfill',{}).get('orig_est')
s['backfill']={'final':round(t,3),'dh_actual':round(dh_s,3),'dh_ratio':round(dh_s/t,4),'chart_actual':round(ch_s,3),'note':'按实际 clip 时长回填（含 h3 exact 最小 119/124 帧）','dh_parts':[p for p in parts if p[0].startswith('dh')]}
json.dump(s,open(spec,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(f'REFIT {slug}: total {t:.2f}s ({t/60:.2f}min) DH {dh_s:.2f}s ({dh_s/t*100:.1f}%) CH {ch_s:.2f}s'); print(' '.join(f'{n}:{d}' for n,d in parts))
