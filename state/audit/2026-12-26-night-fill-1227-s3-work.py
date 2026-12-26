#!/usr/bin/env python3
"""回填 12-27 s3 = 20261227-remake-lovevs15-work ready（集8 v2；审查部 03:39:08 签；先备份）。"""
import json, hashlib, os, sys, shutil
ROOT='/Users/yimingliu/视频翻拍公司'; os.chdir(ROOT)
qpath='content/queue/2026-12-27.json'
D='content/output/20261227-remake-lovevs15-work'
fin=D+'/final2.mp4'; qc_path=D+'/qc.json'
assert os.path.exists(fin) and os.path.exists(qc_path), 'final2/qc missing'
qc=json.load(open(qc_path,encoding='utf-8'))
hc=qc.get('human_checked') or {}
assert hc.get('by'), 'qc 未签（human_checked 空）→ 不能回填 ready'
sha=hashlib.sha256(open(fin,'rb').read()).hexdigest()
assert str(hc.get('sha256_12'))==sha[:12], f"签的 sha {hc.get('sha256_12')} != final {sha[:12]}"
qbase={k:v for k,v in qc.items() if k!='human_checked'}
qsha12=hashlib.sha256(json.dumps(qbase,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:12]
if hc.get('qc_sha12') and hc['qc_sha12']!=qsha12:
    sys.exit(f"QC_SIGN_MODIFIED: signed {hc['qc_sha12']} != now {qsha12}")
bak='/tmp/queue-2026-12-27.before-s3-work-fill.json'
if not os.path.exists(bak): shutil.copy(qpath,bak)
d=json.load(open(qpath,encoding='utf-8'))
assert not any(it.get('slug')=='20261227-remake-lovevs15-work' and it.get('status')=='ready' for it in d['items']), 'already filled'
dur=float(qc.get('duration') or 15.0)
item={
 "slot":3,"slug":"20261227-remake-lovevs15-work","title":"以前的上班 vs 现在的上班（15s）","short":"上班以前现在",
 "desc":"以前的上班 vs 现在的上班：老板好。来啦？坐。嗯。会加班吗？会。没加班费呢？……会。干三个岗？能。周末随叫随到？能。那行。那我问一句？问。先说好，我是来辞职的。本视频由 AI 生成。#翻拍 #上班 #15s系列 #AI生成",
 "status":"ready","platform":"sph","line":"翻拍","gate":"ready","type":"short",
 "spec":"content/2026-12-27/20261227-remake-lovevs15-work.json","qc":qc_path,"sources":[],"event_date":None,
 "file":fin,"sha256":sha,"duration":dur,
 "note":"**12-27 s3（12:30）= 集8《以前的上班 vs 现在的上班·15s》`20261227-remake-lovevs15-work` v2（5 镜 15.0s；换首帧 + w01c–w03c 修正版；sha12 __SHA__；审 2026-12-26T__AT__ 过·条件注记）**；首帧=LinSeek 新出 s01c–s03c（男 3/4 面对镜；3 张 $0.133，12-26 日账；G0 值班 02:33 签）+ w04/w05；只重渲 w01c–w03c（w04/w05 保留）；prompts-v3（both 3/4 对镜、男不背镜、男短答嘴张+女闭）；装层 8% 缓推；标题字「上班以前现在」6 字 0–~2.9s；16 cue 单行（`_subs_merged.ass`）；反转「先说好，我是来辞职的。」；无 BGM；角标 30/30；E4 4/4（3.042/6.042/9.042/12.042，+1 帧）；ASR s1 0.77（来啦→来了 同音）/s2–s5 1.0；motion 2.4；I −15.63/TP −2.0。**v1（83a8acfa556d；s1–s3 男短句 6/6 无口型/首帧 男侧背）01:37 审查部打回 → 留档 `final-v1-83a8ac.mp4`**。注：男短答 5/6 句嘴张可见，「嗯」(1.57–1.90 0.33s) 弱/近闭 收注；标题字末 ~1 帧早收。12h 判点 12-27 12:30 后（翻拍条 单列：12h 播放 vs 同线基线 + 完播 ≥35%；首例 不设必爆；48h 复判）。title/short/desc 夜班暂拟 → 建队/产品部 定盘。".replace("__SHA__",sha[:12]).replace("__AT__",str(hc.get('at'))),
 "qcheck": f"四查全过（2026-12-26 夜班 17db9628 回填）：审查部 G5 **{hc.get('at')}**（qc_sha12={qsha12}；sha {sha[:12]} 未变；06-qc 已写；签后未改 qc）；qc fails=[]；qca={qc.get('sha256_12')}；E4 4/4 (+1 帧)；ASR s1 0.77/s2–s5 1.0；I −15.63/TP −2.0；motion 2.4；静音 0；标题字「上班以前现在」6 字 0–~2.9s；16 cue 单行；0 画面字；角标 30/30；无 BGM；0 原素材/虚构演绎+AI+来源留痕；360 帧/15.0s/24 CFR/1080×1920；gate_align 1 OK（回填后复跑）；12-27 12:30 可发；未发布。"
}
items=[it for it in d['items'] if not (int(it.get('slot'))==3 and it.get('slug')=='20261227-remake-lovevs15-work')]
items.append(item); items.sort(key=lambda x:int(x['slot']))
d['items']=items
d['empty_slots']=[s for s in [1,2,3,4,5] if s not in [int(it['slot']) for it in items]]
gs=d.get('gate_state') or {}
gs['signed_ready_now']=sum(1 for it in items if it.get('status')=='ready')
gs['signed_ready_now_note']="slot2 集4 v2 `20261227-remake-lovevs15` 41e82f142032 ready（审查部 2026-12-26T03:18:41）；slot3 集8 v2 `20261227-remake-lovevs15-work` %s ready（审查部 %s）；slot4 猫 72s 21e6f66fc48b ready（审查部 2026-12-25T03:28:13）；slot1/5 空" % (sha[:12], hc.get('at'))
d['gate_state']=gs
d['remake_note']="12-27：s2=集4 v2 ready（全 f 女声 修正）；s3=集8 v2 ready（换 s01c–s03c 首帧 + w01c–w03c 重渲）；s4=猫 72s ready；s1/s5 空（周六非新闻日/系列槽；跳舞线 B 空 D-20261221-02）。"
d['schedule_note']="12-27（周日）：08:30 [1 空 + 2 集4 v2 ready]；12:30 [3 集8 v2 ready]；18:00 [4 猫 72s ready + 5 空]；空槽 [1,5]。"
d['empty_slots_note']="[1,5]：s1 空（周六 非新闻日/系列槽）；s5 跳舞线 B 空（D-20261221-02）；s2/s3/s4 均 ready。"
d['top_updated_by']="夜班 17db9628（2026-12-26 03:44 集8 v2 签后回填 12-27 s3 ready；备份 /tmp/queue-2026-12-27.before-s3-work-fill.json）"
d['top_updated_at']="2026-12-26T03:44:00Z"
d['note']=d.get('note','')+f" ｜12-26 夜班（17db9628）回填：**s3 `20261227-remake-lovevs15-work`（集8 上班 15s）v2 ready**（审查部 {hc.get('at')} 过·条件注记；{sha[:12]}；360 帧/15.0s；16 cue；换首帧 s01c–s03c + w01c–w03c）；signed 2→3；empty[1,5]；备份 /tmp/queue-2026-12-27.before-s3-work-fill.json。"
json.dump(d,open(qpath,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(f"FILLED s3 ready sha12={sha[:12]} qc_sha12={qsha12} signed_at={hc.get('at')} empty={d['empty_slots']}")
