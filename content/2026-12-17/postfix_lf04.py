import json, re
p='content/2026-12-17/20261217-longform-04.json'; d=json.load(open(p,encoding='utf-8'))
def c(s): return len(re.sub(r'[，。、；：？！\s]','',s))
dh=[s for s in d['shots'] if s['kind']=='dh']
if len(dh)>17:
    tgt=dh[-1]
    ch=[s['n'] for s in d['shots'] if s['kind']=='chart']
    tgt['kind']='chart'; tgt['seg']='ch%02d'%(len(ch)+1); tgt['n']=tgt['seg']; tgt['audio']='vo/%s.wav'%tgt['seg']
    tgt['card']='cards/s6-license.png' if 'cards/s6-license.png' in [x.get('card') for x in d['shots']] else 'cards/s1-open.png'
    tgt.pop('first_frame',None); tgt['dur']=round(c(tgt['line'])/4.6,2)
for s in d['shots']:
    if s['kind']=='dh': s['dur']=5.167
t=0.0
for s in d['shots']:
    s['start']=round(t,3); t+=s['dur']; s['end']=round(t,3); s['frames']=round(s['dur']*24)
dh=[s for s in d['shots'] if s['kind']=='dh']; dhs=sum(s['dur'] for s in dh)
d['duration_target']=round(t,3); d['dh_seconds']=round(dhs,3); d['dh_ratio']=round(dhs/t,4)
json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('DH %d 段 %.1fs (%.2fh) | 总 %.2fs (%.2fmin)'%(len(dh),dhs,dhs*24*3.79/3600,t,t/60))
