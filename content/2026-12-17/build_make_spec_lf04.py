#!/usr/bin/env python3
"""longform-02 A′ spec：3.0min / DH ≤18 段 / 每段 ≤24 字(≤5s) / DH 80–90s；其余图表旁白。"""
import json, re
SRC='content/2026-12-17/longform-04-3min-script-v2.md'; OUT='content/2026-12-17/20261217-longform-04.json'
FF='assets/characters/anchor-news-f.png'
CARD={'开场':'cards/s1-open.png','原因1':'cards/s2-face.png','原因2':'cards/s3-prop.png',
      '原因3':'cards/s4-digit.png','原因4':'cards/s5-text.png','原因5':'cards/s6-license.png'}
RATE_DH=4.6; RATE_CH=4.6; MAXDH=18; CAP=24
def cjk(s): return len(re.findall(r'[\u4e00-\u9fff]',s)) + len(re.findall(r'[0-9A-Za-z]',s))
body=re.sub(r'^# [^#].*$','',open(SRC,encoding='utf-8').read(),flags=re.M)
body=re.sub(r'^>.*$','',body,flags=re.M); body=re.sub(r'^\|.*$','',body,flags=re.M)
secs=[s for s in re.split(r'\n(?=## )',body) if s.strip().startswith('## ')]
items=[]  # (sec, sentence, is_dh_candidate_len)
for sec in secs:
    head=sec.split('\n')[0][2:].strip()
    key=next((k for k in CARD if head.startswith(k)),'开场')
    _body='\n'.join(sec.split('\n')[1:])
    for x in [x.strip() for x in re.findall(r'[^。！？]*[。！？]', _body) if x.strip()]:
        items.append([key,x,False])
# 1) 钩子（第一句）必进 DH
if items: items[0][2]=True
# 2) 18≤字≤24 的句子按顺序补进 DH，直到 18 段
for it in items:
    if sum(1 for a in items if a[2])>=MAXDH: break
    if not it[2] and 18<=cjk(it[1])<=CAP: it[2]=True
# 3) 若不足 18 段，用最长句补
if sum(1 for a in items if a[2])<MAXDH:
    for it in sorted([a for a in items if not a[2]], key=lambda a:-cjk(a[1])):
        if cjk(it[1])<=CAP:
            it[2]=True
            if sum(1 for a in items if a[2])>=MAXDH: break
# 打包：DH 一段=一句；图表旁白白 2 句一组（≤45 字）
events=[]; prev_key=None; chbuf=''
for key,x,dh in items:
    if dh:
        if chbuf: events.append(('ch',chbuf,prev_key)); chbuf=''
        events.append(('dh',x,key))
    else:
        if chbuf and (cjk(chbuf)+cjk(x)>45 or key!=prev_key):
            events.append(('ch',chbuf,prev_key)); chbuf=''
        chbuf+=x
    prev_key=key
if chbuf: events.append(('ch',chbuf,prev_key))
shots=[]; t=0.0
def add(**kw):
    global t
    kw['start']=round(t,3); t+=kw['dur']; kw['end']=round(t,3); kw['frames']=round(kw['dur']*24); shots.append(kw)
add(n='s0',seg='s0',dur=8.0,line='',sec='开场',kind='card',card='cards/s0-title.png')
dhi=chi=0
for kind,text,key in events:
    d=round(max(1.4, cjk(text)/(RATE_DH if kind=='dh' else RATE_CH)),2)
    if kind=='dh':
        dhi+=1
        add(n=f'dh{dhi:02d}',seg=f'dh{dhi:02d}',dur=d,line=text,sec=key,kind='dh',audio=f'vo/dh{dhi:02d}.wav',first_frame=FF)
    else:
        chi+=1
        add(n=f'ch{chi:02d}',seg=f'ch{chi:02d}',dur=d,line=text,sec=key,kind='chart',audio=f'vo/ch{chi:02d}.wav',card=CARD.get(key,'cards/s1-open.png'))
add(n='s9',seg='s9',dur=6.0,line='',sec='收尾',kind='card',card='cards/s9-end.png')
dh_s=sum(s['dur'] for s in shots if s['kind']=='dh')
dh_chars=sum(cjk(s['line']) for s in shots if s['kind']=='dh')
spec={'type':'news','slug':'20261217-longform-04','version':'v1',
 'title':'长口播 12-17《AI 视频为什么「一眼假」——我们踩过的 5 个坑》',
 'duration_target':round(t,3),'purpose':'长口播 3 分钟主力第一条（C 音源，A′：DH ≤18 段 / 每段 ≤24 字 ≤5s）',
 'dh_ratio':round(dh_s/t,4),'dh_seconds':round(dh_s,3),'shared_first_frame':FF,'render_first_frame':FF,'shared_seed':20261216,
 'demand':{'signal':'小红书「AI视频」搜索 161,560（30 日 +0.9%）、阅读 17.0 亿（+10.3%）','evidence':'L1：rnote 关键词指数，查询日 2026-12-14（research/market/longform-topics.md #4）','evidence_level':'L1','test_only':False},
 'source_script':'content/2026-12-17/longform-04-3min-script-v2.md',
 'charts':[{'file':'cards/c1-asr.png','name':'c23 补锚前后 ASR','labels':['v1镜1','v1镜2','v2镜1','v2镜2'],'values':[0.14,0.13,0.939,0.851],'note':'v1 0 锚→0.14/0.13 FAIL；v2 5/4 锚→0.939/0.851 PASS'}],
 'shots':shots,
 'note':(f'A′（主管 17:36）：3.0min / DH ≤18 段 / 每段 ≤24 字（≤5s）/ DH 80–90s；其余图表旁白。'
         f'本 spec：{len(shots)} 镜，片头 8s + DH {dhi} 段 {dh_s:.1f}s（{100*dh_s/t:.1f}%）/ {dh_chars} 字 + 图表旁白 {chi} 段 + 片尾 6s；'
         f'总 {t:.2f}s = {t/60:.2f} 分钟。时长按 DH {RATE_DH} 字/秒、图表 {RATE_CH} 字/秒估算，TTS 后按 wav 实测重排。首帧 canonical anchor-news-f.png。')}
json.dump(spec,open(OUT,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('shots',len(shots),'总 %.2fs (%.2f 分)'%(t,t/60),'DH 段',dhi,'DH %.1fs %.1f%%'%(dh_s,100*dh_s/t),'DH 字',dh_chars,'图表段',chi)
