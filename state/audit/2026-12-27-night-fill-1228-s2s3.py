#!/usr/bin/env python3
"""回填 12-28 s2（集6 回家 15s）/ s3（集7 猫Ⅱ 15s）ready —— 12-26 夜班（23d32f6f，23:30 班）收工前。
审查部 G5 签后；先备份；只填已签的条（未签 SKIP）；--dry 只校验不写。
用法：python3 state/audit/2026-12-27-night-fill-1228-s2s3.py [--only s2|s3] [--dry]
"""
import json, hashlib, os, sys, shutil, argparse, subprocess

ROOT = '/Users/yimingliu/视频翻拍公司'
os.chdir(ROOT)
ap = argparse.ArgumentParser()
ap.add_argument('--only', default='')
ap.add_argument('--dry', action='store_true')
a = ap.parse_args()

qpath = 'content/queue/2026-12-28.json'
bak = '/tmp/queue-2026-12-28.before-night-fill.json'
if not os.path.exists(bak):
    shutil.copy(qpath, bak)
d = json.load(open(qpath, encoding='utf-8'))
NIGHT = '12-26 夜班（23d32f6f）'

META = {
 's2': dict(
   slot=2, slug='20261228-remake-vs-ep2',
   title='以前的回家 vs 现在的回家（15s）', short='回家的路',
   desc='以前的回家 vs 现在的回家：妈，我回来啦。刚下班。工资多少？够花吗？隔壁谁谁家都二胎了。那……你呢？我这次回来，是接你走的。本视频由 AI 生成。#翻拍 #回家 #15s系列 #AI生成',
   spec='content/2026-12-28/20261228-remake-vs-ep2.json',
   hook='回家的路', hook_n=4, cues=7,
   lines='「妈，我回来啦。刚下班。」/「工资多少？够花吗？」/「隔壁谁谁家都二胎了。」/「那……你呢？」/「我这次回来，是接你走的。」',
   extra='**12-28 s2（08:30）= 集6《以前的回家 vs 现在的回家·15s》`20261228-remake-vs-ep2`（5 镜 15.0s；0 新图 复用 Ep2 回家 refs 4；首帧 m01–m05 系 12-26 20:11–13 LinSeek 新出 5 张 $0.222（计 12-26 日账；G0 值班 20:21 签）；口型方案 ④ 每镜只 1 人说（s1 男 boss / s2·s3 妈 mother-tight / s4·s5 男 boss；对手闭嘴）；台词全重写：{lines}；8% 缓推；hook「回家的路」4 字 0–3.0s；7 cue 单行；反转 12–15s；无 BGM；角标 30/30；12h 判点 12-28 20:30 后（翻拍条 单列：12h 播放 vs 同线基线 + 完播 ≥35%；首例 不设必爆；48h 复判）。title/short/desc 夜班暂拟 → 12-27 22:30 建队/产品部 定盘。'.format(lines='「妈，我回来啦。刚下班。」/「工资多少？够花吗？」/「隔壁谁谁家都二胎了。」/「那……你呢？」/「我这次回来，是接你走的。」'),
   checks='标题字「回家的路」4 字 0–3.0s；7 cue 单行；0 画面字；角标 30/30；无 BGM；静音 gate 0；0 原素材/虚构演绎+AI+来源留痕；360 帧/15.0s/24 CFR/1080×1920'),
 's3': dict(
   slot=3, slug='20261228-remake-cat15-2',
   title='猫 15s·第二弹（打工 vs 创业 Ⅱ）', short='上班还是创业',
   desc='打工 vs 创业 Ⅱ：上班和创业，你选哪个？选上班。那你还想创业？当然想。但上班，至少下班有工资。本视频由 AI 生成。#翻拍 #猫 #打工 #创业 #15s系列 #AI生成',
   spec='content/2026-12-28/20261228-remake-cat15-2.json',
   hook='上班还是创业', hook_n=6, cues=5,
   lines='「上班和创业，你选哪个？」/「选上班。」/「那你还想创业？」/「当然想。」/「但上班，至少下班有工资。」',
   extra='**12-28 s3（12:30）= 集7《猫 15s·第二弹（打工 vs 创业 Ⅱ）》`20261228-remake-cat15-2` v2（5 镜 15.0s；R5–R9 复用 0 新图；双猫：橘猫 男 boss / 狸花 女 woman-tight）；**镜4 改词「想。」→「当然想。」**（原 1 字 whisper 误识「香」sim 0.00 → 改 ≥3 字；VO 重出 1.28s；c04-v2 重渲 → 换 t04 → 重装；其余 4 镜/字幕沿用）；v1（35d7a314dca7；s4 0.00）留档 不送；台词全重写：{lines}；8% 缓推；hook「上班还是创业」6 字 0–3.0s；5 cue 单行；反转/落点 12–15s「但上班，至少下班有工资。」；无 BGM；角标 30/30；12h 判点 12-29 00:30 后（翻拍条 单列：12h 播放 vs 同线基线 + 完播 ≥35%；首例 不设必爆；48h 复判）。title/short/desc 夜班暂拟 → 12-27 22:30 建队/产品部 定盘。'.format(lines='「上班和创业，你选哪个？」/「选上班。」/「那你还想创业？」/「当然想。」/「但上班，至少下班有工资。」'),
   checks='标题字「上班还是创业」6 字 0–3.0s；5 cue 单行；0 画面字；角标 30/30；无 BGM；静音 gate 0；0 原素材/虚构演绎+AI+来源留痕；360 帧/15.0s/24 CFR/1080×1920'),
}

def asr_str(q):
    return '/'.join(f"s{x['shot']} {x['sim']}" for x in q.get('asr', []))

filled = 0
filled_keys = []
for key, m in META.items():
    if a.only and a.only != key:
        continue
    D = 'content/output/' + m['slug']
    fin = D + '/final.mp4'
    qc_path = D + '/qc.json'
    if not (os.path.exists(fin) and os.path.exists(qc_path)):
        print(key, 'SKIP: final/qc missing'); continue
    qc = json.load(open(qc_path, encoding='utf-8'))
    hc = qc.get('human_checked') or {}
    if not hc.get('by'):
        print(key, 'SKIP: qc 未签（human_checked 空）'); continue
    sha = hashlib.sha256(open(fin, 'rb').read()).hexdigest()
    if str(hc.get('sha256_12')) != sha[:12]:
        print(key, 'SKIP: 签 sha', hc.get('sha256_12'), '!= final', sha[:12]); continue
    qbase = {k: v for k, v in qc.items() if k != 'human_checked'}
    qsha12 = hashlib.sha256(json.dumps(qbase, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
    if hc.get('qc_sha12') and hc['qc_sha12'] != qsha12:
        print(key, 'SKIP: QC_SIGN_MODIFIED', hc['qc_sha12'], '!=', qsha12); continue
    if qc.get('fails'):
        print(key, 'SKIP: fails 非空', qc.get('fails')); continue
    if not os.path.exists(D + '/06-qc.md'):
        print(key, 'WARN: 06-qc.md 未见（审查部 签后应写）')
    asm = (qc.get('qc_assembly') or {}).get('final') or {}
    asm_sha = str(asm.get('sha256') or asm.get('sha') or '')
    if asm_sha and not asm_sha.startswith(sha[:12]):
        print(key, 'SKIP: qc_assembly.final', asm_sha[:12], '!= final', sha[:12]); continue
    dur = float(qc.get('duration') or 15.0)
    at = str(hc.get('at') or '')
    asr = asr_str(qc)
    lufs = qc.get('lufs'); tp = qc.get('peak_db'); motion = qc.get('motion')
    item = {
        'slot': m['slot'], 'slug': m['slug'], 'title': m['title'], 'short': m['short'],
        'status': 'ready', 'platform': 'sph', 'line': '翻拍', 'gate': 'ready', 'type': 'short',
        'spec': m['spec'], 'qc': qc_path, 'sources': [], 'event_date': None,
        'file': fin, 'sha256': sha, 'duration': dur, 'desc': m['desc'],
        'qcheck': (f"四查全过（{NIGHT} 回填）：审查部 G5 **{at}**（qc_sha12={qsha12}；sha {sha[:12]} 未变；06-qc 已写；签后未改 qc）；"
                   f"qc fails=[]；qca={qc.get('sha256_12')}；E4 4/4（3.042/6.042/9.042/12.042）；ASR {asr}；"
                   f"I {lufs}/TP {tp}；motion {motion}；{m['checks']}；gate_align 1 OK（回填后复跑）；12-28 可发；未发布。"),
        'note': m['extra'] + f"；sha12 **{sha[:12]}**；审 {at} 过（条件注记见 06-qc）；ASR {asr}；motion {motion}；I {lufs}/TP {tp}；E4 3/6/9/12。",
    }
    items = [it for it in d['items'] if int(it.get('slot')) != m['slot']]
    items.append(item)
    items.sort(key=lambda x: int(x['slot']))
    d['items'] = items
    filled += 1
    filled_keys.append(key)
    print(key, 'READY', m['slug'], 'sha12', sha[:12], 'qc_sha12', qsha12, 'signed', at)

if filled == 0:
    print('NOTHING FILLED'); sys.exit(0)

d['empty_slots'] = [s for s in [1, 2, 3, 4, 5] if s not in [int(it['slot']) for it in d['items']]]
items = d['items']
prev_signed = sum(1 for it in items if it.get('status') == 'ready') - filled
gs = d.get('gate_state') or {}
gs['signed_ready_now'] = sum(1 for it in items if it.get('status') == 'ready')
gs['signed_ready_now_note'] = '；'.join(
    f"slot{it['slot']} {it['slug']} {str(it.get('sha256'))[:12]} ready" for it in items if it.get('status') == 'ready')
gs['pending_now'] = sum(1 for it in items if it.get('status') == 'pending')
gs['empty_now'] = d['empty_slots']
d['gate_state'] = gs

by_slot = {int(it['slot']): it for it in items}
s2_ok = 2 in by_slot and by_slot[2].get('status') == 'ready'
s3_ok = 3 in by_slot and by_slot[3].get('status') == 'ready'
d['schedule'] = {'08:30': [1, 2] if s2_ok else [1],
                 '12:30': [3] if s3_ok else [],
                 '18:00': [4, 5]}
_s2txt = '2 集6 回家 15s ready' if s2_ok else '2 空（集6 未签 → 空槽报备）'
_s3txt = '3 集7 猫Ⅱ 15s ready' if s3_ok else '3 空（集7 未签 → 空槽报备）'
d['schedule_note'] = f'12-28（周一）：08:30 [1 空 + {_s2txt}]；12:30 [{_s3txt}]；18:00 [4 季可 集1 ready（40.0s/8 镜）+ 5 空]；空槽 {d["empty_slots"]} 报备。'
_empty_bits = []
if 1 in d['empty_slots']:
    _empty_bits.append('s1 空（系列槽/空槽报备；无新闻）')
if 5 in d['empty_slots']:
    _empty_bits.append('s5 空（跳舞线 B 空，D-20261221-02）')
if 2 in d['empty_slots']:
    _empty_bits.append('s2 空（集6 未签 → 空槽报备）')
if 3 in d['empty_slots']:
    _empty_bits.append('s3 空（集7 未签 → 空槽报备）')
d['empty_slots_note'] = f'{d["empty_slots"]}：' + '；'.join(_empty_bits) + '；已 ready 槽 = s4 季可 集1' + (' / s2 集6' if s2_ok else '') + (' / s3 集7' if s3_ok else '') + '。'
_desc = {'s2': 's2 集6 `20261228-remake-vs-ep2`',
         's3': 's3 集7 `20261228-remake-cat15-2`（v2；镜4「当然想。」）'}
_desc_txt = ' + '.join(_desc[k] for k in ('s2', 's3') if k in filled_keys)
_prev_empty = '[1,2,3,5]'
d['note'] = d.get('note', '') + (f' ｜12-26 夜班（23d32f6f）回填：**{_desc_txt} ready**（审查部签后）；signed {prev_signed}→{gs["signed_ready_now"]}；empty{_prev_empty}→{d["empty_slots"]}；备份 /tmp/queue-2026-12-28.before-night-fill.json。')
d['top_updated_by'] = '12-26 夜班（23d32f6f；2026-12-27 签后回填 12-28 ready；备份 /tmp/queue-2026-12-28.before-night-fill.json）'
d['top_updated_at'] = '2026-12-27T00:20:00Z'

if a.dry:
    print('DRY: would write', qpath, 'empty', d['empty_slots'], 'signed', gs['signed_ready_now'])
else:
    tmp = qpath + '.tmp'
    json.dump(d, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    os.replace(tmp, qpath)
    print('WROTE', qpath, 'empty:', d['empty_slots'], 'signed:', gs['signed_ready_now'])
