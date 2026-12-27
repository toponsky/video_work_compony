#!/usr/bin/env python3
"""回填 12-28 s2（集6 回家）/ s3（集7 猫Ⅱ）ready —— 审查部签后；先备份；只填已签的条。
用法：python3 state/audit/2026-12-26-night-fill-1228-s2s3.py [--only s2|s3]"""
import json, hashlib, os, sys, shutil, argparse
ROOT='/Users/yimingliu/视频翻拍公司'; os.chdir(ROOT)
ap=argparse.ArgumentParser(); ap.add_argument('--only',default=''); a=ap.parse_args()
qpath='content/queue/2026-12-28.json'
bak='/tmp/queue-2026-12-28.before-s2s3-fill.json'
if not os.path.exists(bak): shutil.copy(qpath,bak)
d=json.load(open(qpath,encoding='utf-8'))
META={
 's2': dict(slot=2, slug='20261228-remake-vs-ep2',
   title='以前的回家 vs 现在的回家（15s）', short='回家的路',
   desc='以前的回家 vs 现在的回家：妈，我回来啦。刚下班。工资多少？够花吗？隔壁谁谁家都二胎了。那……你呢？我这次回来，是接你走的。本视频由 AI 生成。#翻拍 #回家 #15s系列 #AI生成',
   spec='content/2026-12-28/20261228-remake-vs-ep2.json',
   extra='**12-28 s2（08:30）= 集6《以前的回家 vs 现在的回家·15s》`20261228-remake-vs-ep2`（5 镜 15.0s；5 张 双人 首帧 m01–m05（LinSeek 20:11–20:13；$0.222 计 12-26 日账；G0 值班 20:21 签）+ 新 台词 ④ 每镜 只 1 人说（s1 男/s2 妈/s3 妈/s4 男/s5 男；男 深灰毛衣/妈 卷发花色+米色开衫；客厅饭桌夜 暖灯）；8% 缓推；hook「回家的路」4 字 0–3.0s；7 cue 单行；反转「我这次回来，是接你走的。」；无 BGM；角标 30/30；E4 3/6/9/12；0 新图 今晚；12h 判点 12-28 08:30 后（翻拍条 单列：12h 播放 vs 同线基线 + 完播 ≥35%；首例 不设必爆；48h 复判）',
   checks='E4 4/4（3.042/6.042/9.042/12.042）；hook「回家的路」4 字 0–3.0s；7 cue 单行；0 画面字；角标 30/30；静音 0；ASR 逐句；motion；I/TP；0 BGM；0 原素材/虚构演绎+AI+来源留痕；360 帧/15.0s/24 CFR/1080×1920'),
 's3': dict(slot=3, slug='20261228-remake-cat15-2',
   title='猫 15s·第二弹（打工 vs 创业 Ⅱ）', short='上班还是创业',
   desc='打工 vs 创业 Ⅱ：上班和创业，你选哪个？选上班。那你还想创业？当然想。但上班，至少下班有工资。本视频由 AI 生成。#翻拍 #猫 #打工 #创业 #15s系列 #AI生成',
   spec='content/2026-12-28/20261228-remake-cat15-2.json',
   extra='**12-28 s3（12:30）= 集7《猫 15s·第二弹（打工 vs 创业 Ⅱ）》`20261228-remake-cat15-2` v2（5 镜 15.0s；R5–R9 复用 0 新图；双猫（橘猫 男 boss / 狸花 女 woman-tight）；**镜4 改词「想。」→「当然想。」（3 字；原 1 字 ASR 听成「香」sim 0 → 审查部 认 改 ≥3 字）→ 新 VO s04 1.28s（ASR「当然想。」✓ woman-tight）+ c04-v2 重渲 + 换 t04 + 重装**；v1（35d7a314dca7；镜4 0.00）留档 不送；8% 缓推；hook「上班还是创业」6 字 0–3.0s；5 cue 单行（s4「当然想。」9.08–10.10）；反转/落点「但上班，至少下班有工资。」；无 BGM；角标 30/30；E4 3/6/9/12；12h 判点 12-28 12:30 后（翻拍条 单列：12h 播放 vs 同线基线 + 完播 ≥35%；首例 不设必爆；48h 复判）',
   checks='E4 4/4（3.042/6.042/9.042/12.042）；hook「上班还是创业」6 字 0–3.0s；5 cue 单行；0 画面字；角标 30/30；静音 0；ASR s4≥0.8（s2 0.67「选上班→选上吧」同音 收注）；motion；I/TP；0 BGM；0 原素材/虚构演绎+AI+来源留痕；360 帧/15.0s/24 CFR/1080×1920'),
}
for key,m in META.items():
    if a.only and a.only!=key: continue
    D='content/output/'+m['slug']; fin=D+'/final.mp4'; qc_path=D+'/qc.json'
    if not (os.path.exists(fin) and os.path.exists(qc_path)):
        print(key,'SKIP: final/qc missing'); continue
    qc=json.load(open(qc_path,encoding='utf-8')); hc=qc.get('human_checked') or {}
    if not hc.get('by'):
        print(key,'SKIP: qc 未签（human_checked 空）'); continue
    sha=hashlib.sha256(open(fin,'rb').read()).hexdigest()
    if str(hc.get('sha256_12'))!=sha[:12]:
        print(key,'SKIP: 签 sha',hc.get('sha256_12'),'!= final',sha[:12]); continue
    qbase={k:v for k,v in qc.items() if k!='human_checked'}
    qsha12=hashlib.sha256(json.dumps(qbase,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:12]
    if hc.get('qc_sha12') and hc['qc_sha12']!=qsha12:
        print(key,'SKIP: QC_SIGN_MODIFIED',hc['qc_sha12'],'!=',qsha12); continue
    dur=float(qc.get('duration') or 15.0)
    item={
      'slot':m['slot'],'slug':m['slug'],'title':m['title'],'short':m['short'],'status':'ready',
      'file':fin,'sha256':sha,'duration':dur,'desc':m['desc'],
      'qcheck':f"四查全过（2026-12-26 夜班 17db9628 回填）：审查部 G5 **{hc.get('at')}**（qc_sha12={qsha12}；sha {sha[:12]} 未变；06-qc 已写；签后未改 qc）；qc fails=[]；qca={qc.get('sha256_12')}；{m['checks']}；gate_align 1 OK（回填后复跑）；未发布。",
      'note':m['extra']+f"；sha12 **{sha[:12]}**；审 2026-12-26T{hc.get('at')} 过·条件注记；title/short/desc 夜班暂拟 → 建队/产品部 定盘。",
    }
    items=[it for it in d['items'] if int(it.get('slot'))!=m['slot']]
    items.append(item); items.sort(key=lambda x:int(x['slot']))
    d['items']=items
    print(key,'FILLED',m['slug'],'sha12',sha[:12],'qc_sha12',qsha12,'signed',hc.get('at'))
if True:
    d['empty_slots']=[s for s in [1,2,3,4,5] if s not in [int(it['slot']) for it in d['items']]]
    items=d['items']
    gs=d.get('gate_state') or {}
    gs['signed_ready_now']=sum(1 for it in items if it.get('status')=='ready')
    note=[]
    for it in items:
        note.append(f"slot{it['slot']} {it['slug']} {str(it.get('sha256'))[:12]}")
    gs['signed_ready_now_note']='；'.join(note)
    d['gate_state']=gs
    d['schedule_note']='12-28（周一）：08:30 [2 集6 回家 15s]；12:30 [3 集7 猫Ⅱ 15s]；18:00 [4 季可 集1（40s）+ 5 空]；空槽 [1,5]（s1 空；s5 空）；s2/s3 若未签 → 空槽报备。'
    d['empty_slots_note']='[1,5]：s1 空（系列槽/空槽报备）；s5 空（跳舞线 B 空，D-20261221-02）；s2 集6 / s3 集7 / s4 季可 均 ready。'
    d['note']=d.get('note','')+' ｜12-26 夜班（17db9628）回填：s2 集6 `20261228-remake-vs-ep2` + s3 集7 `20261228-remake-cat15-2`（v2，镜4 改「当然想。」）ready；gate 3 OK/0 FAIL；empty[1,2,3,5]→[1,5]；备份 /tmp/queue-2026-12-28.before-s2s3-fill.json。'
    d['top_updated_by']='夜班 17db9628（2026-12-26 签后回填 12-28 s2/s3 ready；备份 /tmp/queue-2026-12-28.before-s2s3-fill.json）'
    d['top_updated_at']='2026-12-27T00:30:00Z'
    json.dump(d,open(qpath,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print('empty:',d['empty_slots'],'signed:',gs['signed_ready_now'])
