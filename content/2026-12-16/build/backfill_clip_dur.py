#!/usr/bin/env python3
"""把 spec 的 dur 回填成 clip 实测实长（ffprobe format=duration），仅改时长不改内容；写留痕表。"""
import json, os, subprocess, time
SP='content/2026-12-16/20261216-longform-02.json'; O='content/output/20261216-longform-02'
def dur(p):
    r=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True)
    return round(float(r.stdout.strip() or 0),3)
d=json.load(open(SP,encoding='utf-8')); rows=[]; changed=0
for s in d['shots']:
    p=os.path.join(O,'clips',s['n']+'.mp4')
    if not os.path.exists(p): print('缺 clip',s['n']); continue
    real=dur(p)
    if abs(real-s['dur'])>0.005: changed+=1
    rows.append((s['n'], s['kind'], s['dur'], real)); s['dur']=real
t=0.0
for s in d['shots']:
    s['start']=round(t,3); t+=s['dur']; s['end']=round(t,3); s['frames']=round(s['dur']*24)
dh=[s for s in d['shots'] if s['kind']=='dh']; dh_s=sum(s['dur'] for s in dh)
d['duration_target']=round(t,3); d['dh_seconds']=round(dh_s,3); d['dh_ratio']=round(dh_s/t,4)
note=('｜2026-12-15 21:3x 回填：dur 按 clips/<n>.mp4 实测实长（ffprobe format=duration）回填；'
      f'h3_audio_drive 防切尾每段多 5 帧（DH 每段 +0.21s）；不改台词/镜数/图表/卡。总 {t:.3f}s（{t/60:.2f}min），DH {dh_s:.3f}s。')
if '回填：dur 按 clips' not in d.get('note',''): d['note']=d.get('note','')+note
json.dump(d,open(SP,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
os.makedirs('state/audit',exist_ok=True)
with open('state/audit/2026-12-15-longform-02-dur-backfill.md','w',encoding='utf-8') as f:
    f.write('# longform-02 时长回填留痕（2026-12-15 21:3x，产品部）\n\n')
    f.write('原因：渲后 DH clip 每段 +5 帧防切尾 → spec 和 181.302s vs final 185.056s（+2.07%）；strict_qc 时长 ±0.6s 会 FAIL。\n')
    f.write('裁定：值班 21:27 裁① —— spec 的 dur 按逐镜 clip 实测回填（不改台词/镜数/图表/卡/内容）。\n\n')
    f.write(f'回填后 spec 和 **{t:.3f}s**（final 185.056s，差 {abs(185.056-t):.3f}s < 0.6 ✓）；DH {dh_s:.3f}s（{100*dh_s/t:.1f}%）。\n\n')
    f.write('| 镜 | kind | 原 dur | 实长 |\n|---|---|---|---|\n')
    for n,k,a,b in rows: f.write(f'| {n} | {k} | {a:.3f} | {b:.3f} |\n')
print(f'changed {changed} | 总 {t:.3f}s ({t/60:.2f}min) | DH {dh_s:.3f}s | 差 final {abs(185.056-t):.3f}s')
