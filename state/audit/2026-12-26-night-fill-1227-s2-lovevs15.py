#!/usr/bin/env python3
"""回填 12-27 s2 = 20261227-remake-lovevs15 ready（集4 v2；审查部 03:18:41 签；先备份）。"""
import json, hashlib, os, sys, shutil, time
ROOT='/Users/yimingliu/视频翻拍公司'; os.chdir(ROOT)
qpath='content/queue/2026-12-27.json'
D='content/output/20261227-remake-lovevs15'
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
bak='/tmp/queue-2026-12-27.before-s2-lovevs15-fill.json'
if not os.path.exists(bak): shutil.copy(qpath,bak)
d=json.load(open(qpath,encoding='utf-8'))
assert not any(it.get('slug')=='20261227-remake-lovevs15' and it.get('status')=='ready' for it in d['items']), 'already filled'
dur=float(qc.get('duration') or 15.0)
item={
 "slot":2,"slug":"20261227-remake-lovevs15","title":"以前的相亲 vs 现在的相亲（15s）","short":"相亲 15s",
 "desc":"以前的相亲 vs 现在的相亲：俺叫小芳。俺叫大壮。中。房有吗？有。车呢？有。存款？有。彩礼多少？三十万。那你带啥？我。你这条件还相亲？……我问你。先说好，我入赘你家。本视频由 AI 生成。#翻拍 #相亲 #15s系列 #AI生成",
 "status":"ready","platform":"sph","line":"翻拍","gate":"ready","type":"short",
 "spec":"content/2026-12-27/20261227-remake-lovevs15.json","qc":qc_path,"sources":[],"event_date":None,
 "file":fin,"sha256":sha,"duration":dur,
 "note":"**12-27 s2（08:30）= 集4《以前的相亲 vs 现在的相亲·15s》`20261227-remake-lovevs15` v2（5 镜 15.0s；全 f 女声 一人分饰两角 修正版；sha12 __SHA__；审 2026-12-26T03:18:41 过·条件注记）**；首帧=12-23 love-vs 抽帧 m01–m05（0 新图；G0 23:56）；VO 全 f（woman-tight）一人分饰两角（f2：2.891/2.956/2.902/2.467/1.704）；prompts-v2（女嘴全程张/男嘴闭）；5 镜重渲 + 8% 缓推；标题字「相亲 15s」4 字 0–3.0s；16 cue 单行（`_subs-v2-fixed.ass`）；反转「先说好，我入赘你家。」；无 BGM；角标 30/30；E4 3/4 边界命中（6.0/9.0 同景软切 注）；ASR s1 0.667 同音/s2 1.0/s3 0.909/s4 1.0/s5 1.0；motion 2.7；I −15.27/TP −3.2。**v1（a72d7f863fd5；双人对白 m 句 男声 女嘴/两人闭嘴）01:10 审查部打回 → 留档 `final-v1-a72d7f.mp4`**。12h 判点 12-27 20:30 后（翻拍条 单列：12h 播放 vs 同线基线 + 完播 ≥35%；首例 不设必爆；48h 复判）。title/short/desc 夜班暂拟 → 建队/产品部 定盘。".replace("__SHA__", sha[:12]),
 "qcheck": f"四查全过（2026-12-26 夜班 17db9628 回填）：审查部 G5 **{hc.get('at')}**（qc_sha12={qsha12}；sha {sha[:12]} 未变；06-qc 已写；签后未改 qc）；qc fails=[]；qca={qc.get('sha256_12')}；E4 3.042/12.042 命中 + 6.0/9.0 软切注；ASR s1 0.667/s2 1.0/s3 0.909/s4 1.0/s5 1.0；I −15.27/TP −3.2；motion 2.7；静音 0；标题字「相亲 15s」4 字 0–3.0s；16 cue 单行；0 画面字；角标 30/30；无 BGM；0 新图/0 原素材/虚构演绎+AI+来源留痕；360 帧/15.0s/24 CFR/1080×1920；gate_align 1 OK（回填后复跑）；12-27 08:30 可发；未发布。"
}
items=[it for it in d['items'] if not (it.get('slot') in (2,'2') and it.get('slug')=='20261227-remake-lovevs15')]
items.append(item); items.sort(key=lambda x:int(x['slot']))
d['items']=items
d['empty_slots']=[s for s in [1,2,3,5] if s not in [int(it['slot']) for it in items]]
gs=d.get('gate_state') or {}
gs['signed_ready_now']=sum(1 for it in items if it.get('status')=='ready')
gs['signed_ready_now_note']="slot2 集4 v2 `20261227-remake-lovevs15` %s ready（审查部 2026-12-26T03:18:41 过·条件注记）；slot4 猫 72s 21e6f66fc48b ready（审查部 2026-12-25T03:28:13）；slot3 集8 修中/待签；slot1/5 空" % sha[:12]
d['gate_state']=gs
d['remake_note']="12-27：s2=集4 v2 ready（全 f 女声 修正；审查部 03:18:41 签）；s4=猫 72s ready；**s3=集8（换 s01c–s03c 首帧 + w01c–w03c 修）待签 → 签后回填**；s1/s5 空；若 s3 未签 → 空槽报备（不硬凑）。"
d['schedule_note']="12-27（周日）：08:30 [1 空 + 2 集4 v2 ready]；12:30 [3 集8 待签]；18:00 [4 猫 72s ready + 5 空]；空槽 [1,5]（+ s3 条件）。"
d['empty_slots_note']="[1,5]：s1 空（周六非新闻日/系列槽）；s5 跳舞线 B 空（D-20261221-02）；s3 集8 待签（签后回填，未签 → 空槽报备）。"
d['top_updated_by']="夜班 17db9628（2026-12-26 03:25 集4 v2 签后回填 12-27 s2 ready；备份 /tmp/queue-2026-12-27.before-s2-lovevs15-fill.json）"
d['top_updated_at']="2026-12-26T03:25:00Z"
d['note']=d.get('note','')+f" ｜12-26 夜班（17db9628）回填：**s2 `20261227-remake-lovevs15`（集4 相亲 15s）v2 ready**（审查部 2026-12-26T03:18:41 过·条件注记；{sha[:12]}；360 帧/15.0s；16 cue；全 f 女声 修正版）；signed 1→2；empty[1,2,3,5]→[1,5]（s3 集8 待签）；备份 /tmp/queue-2026-12-27.before-s2-lovevs15-fill.json。"
json.dump(d,open(qpath,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(f"FILLED s2 ready sha12={sha[:12]} qc_sha12={qsha12} signed_at={hc.get('at')} empty={d['empty_slots']}")
