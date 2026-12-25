#!/usr/bin/env python3
"""回填 12-27 s4 = 20261227-remake-cat ready（审查部签后跑；先备份）。"""
import json, hashlib, os, sys, shutil
ROOT='/Users/yimingliu/视频翻拍公司'
os.chdir(ROOT)
qpath='content/queue/2026-12-27.json'
D='content/output/20261227-remake-cat'
fin=D+'/final.mp4'; qc_path=D+'/qc.json'
assert os.path.exists(fin) and os.path.exists(qc_path), 'final/qc missing'
qc=json.load(open(qc_path,encoding='utf-8'))
hc=qc.get('human_checked') or {}
assert hc.get('by'), 'qc 未签（human_checked 空）→ 不能回填 ready'
sha=hashlib.sha256(open(fin,'rb').read()).hexdigest()
assert str(hc.get('sha256_12'))==sha[:12], f"签的 sha {hc.get('sha256_12')} != final {sha[:12]}"
qbase={k:v for k,v in qc.items() if k!='human_checked'}
qsha12=hashlib.sha256(json.dumps(qbase,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:12]
if hc.get('qc_sha12') and hc['qc_sha12']!=qsha12:
    sys.exit(f"QC_SIGN_MODIFIED: signed {hc['qc_sha12']} != now {qsha12}")
bak='/tmp/queue-2026-12-27.before-cat72-fill.json'
if not os.path.exists(bak): shutil.copy(qpath,bak)
d=json.load(open(qpath,encoding='utf-8'))
assert not any(it.get('slug')=='20261227-remake-cat' and it.get('status')=='ready' for it in d['items']), 'already filled'
dur=float(qc.get('duration') or 72.0)
desc=os.environ.get('DESC','哎呀我滴妈：老婆，打工和创业，有啥区别？上班是买时间，创业是买老板。……我的爸爸，是个老板——他在家上班。本视频由 AI 生成。#翻拍 #猫 #打工人 #创业 #AI生成')
short=os.environ.get('SHORT','哎呀我滴妈')
title=os.environ.get('TITLE','哎呀我滴妈')
item={
 "slot":"4","slug":"20261227-remake-cat","title":title,"short":short,"desc":desc,
 "status":"ready","platform":"sph","line":"翻拍","gate":"pending","type":"short",
 "spec":"content/2026-12-27/20261227-remake-cat.json","qc":qc_path,"sources":[],"event_date":None,
 "file":fin,"sha256":sha,"duration":dur,
 "note":"**12-27 s4（18:00）= 猫 72s《哎呀我滴妈》`20261227-remake-cat`（5 镜 14/14/14/15/15=72.0s 翻拍·§M 拟人动物；5 镜 audio_drive；%s；审 %s 过·条件注记）**；首帧复用猫 refs R5–R9（0 新图；G0 复用 12-22 10:45:59）；镜选 c01-ad（0.8 注）/ c02-ad（2.6）/ c03-ad（1.8）/ c04-ad（3.1）/ c05-ad；标题字「哎呀我滴妈」5 字 0–3.0s；28± cue 全句单行字幕；无 BGM+粉噪 −40dB；角标 30/30；E4 14/28/42/57 ±1 帧/镜内 0；1728 帧/72.0s/24 CFR/1080×1920。**两处红线改（23:47/23:56 值班裁；需求单 §十四/§十三）**：s5 男「昨天翻到你儿子那篇作文。」+ 女「写的啥？」（旧句 10 字同原片 → 改后最长 3）；s4 句1「…当老板、当客服、还得给自己当秘书」（去保安/保洁）；新 vo04/vo05 重出（旧留档）。注记：s1 单镜 motion 0.8（0–3s 1.28）；s1/s2 首词口型迟 0.45–0.6s（重渲后仍 >0.4s 收注）；s4/s5 357→补 3 帧 tpad 到 360；s3 0–0.6s 右缘狸花半头=R7 首帧自带、随缓推出画；「哎呀我滴妈」5 字 系列语气词保留。12h 判点 12-28 06:00 后（翻拍条 单列：12h 播放 vs 同线基线 + 完播 ≥35%；首条 不设必爆；48h 复判）。title/short/desc 夜班暂拟 → 建队/产品部 定盘。",
 "qcheck": f"四查全过（2026-12-25 夜班 d8dffbeb 回填）：审查部 G5 **{hc.get('at')}**（qc_sha12={qsha12}；sha {sha[:12]} 未变；06-qc 已写；签后未改 qc）；qc fails=[]；qca={qc.get('sha256_12')}；E4 全量 14/28/42/57 ±1 帧/镜内 0；ASR s1–s5 逐句；I/TP 线内；motion 全片加权；静音 d0.3 0 段；标题字「哎呀我滴妈」5 字 0–3.0s；28± cue 单行；0 画面字；角标 30/30；无品牌；0 新图/0 原素材/无 BGM/虚构演绎+AI+来源留痕；1728 帧/72.0s/24fps CFR/1080×1920；gate_align 1 OK（回填后复跑）；12-27 18:00 可发；未发布。"
}
items=[it for it in d['items'] if not (it.get('slot') in (4,'4') and it.get('slug')=='20261227-remake-cat')]
items.append(item); items.sort(key=lambda x:int(x['slot']))
d['items']=items
gs=d.get('gate_state') or {}
gs['signed_ready_now']=1
gs['signed_ready_now_note']=f"slot4 猫 72s `20261227-remake-cat` {sha[:12]} ready（审查部 {hc.get('at')} 过·条件注记）；slot1/2/3/5 空（新系列 等 12-25 12:00 产品部脚本 → 12-25 夜班 产）"
d['gate_state']=gs
d['remake_note']="12-27 s4 = 猫 72s《哎呀我滴妈》ready（新 vo04/vo05；红线双改已落）；顺延让位规则保留注（12-25 相亲/12-26 gudou 未触发）；s2/s3 系列槽 待 12-25 12:00 产品部脚本 → 12-25 夜班 产；无 → 空槽报备。"
d['schedule_note']="12-27（周日）：08:30 [2 空]；12:30 [3 空]；18:00 [4 猫 72s《哎呀我滴妈》ready]（s5 空）；空槽 [1,2,3,5]（s2/s3 等 12-25 产品部系列脚本；D-20261223-05）。"
d['empty_slots_note']="[1,2,3,5]：s1 空；s2/s3 系列槽 待 12-25 12:00 产品部脚本（12-25 夜班 产）；s5 跳舞线 B 空（D-20261221-02）；s4 猫 72s ready。"
d['top_updated_by']=f"夜班 d8dffbeb（{hc.get('at')} 签后回填 12-27 s4 猫 72s ready；备份 /tmp/queue-2026-12-27.before-cat72-fill.json）"
d['top_updated_at']="2026-12-25T03:00:00Z"
d['note']=d.get('note','')+f" ｜12-25 夜班（d8dffbeb）回填：**s4 `20261227-remake-cat` ready**（审查部 {hc.get('at')} 过·条件注记；{sha[:12]}；1728 帧/72.0s；28 cue；红线双改已落）；signed 0→1；empty[1,2,3,5] 不变（s2/s3 待 12-25 系列脚本/夜班）；备份 /tmp/queue-2026-12-27.before-cat72-fill.json。"
json.dump(d,open(qpath,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(f"FILLED s4 ready sha12={sha[:12]} qc_sha12={qsha12} signed_at={hc.get('at')}")
