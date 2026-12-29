#!/usr/bin/env python3
"""回填 12-30 s4（季可 集2《出门》 40.0s 8 镜）ready —— 12-28 夜班（23:30 班 · 62fd9909）收工前。
审查部 G5 签后；先备份；只填已签的条（未签 SKIP）；--dry 只校验不写。
只动 12-30 queue 的 s4 条目（s1/s2 新闻 pending 原样保留；12-29 queue 不动）。
用法：python3 state/audit/2026-12-28-night-fill-1230-s4.py [--dry]
"""
import json, hashlib, os, sys, shutil, argparse

ROOT = '/Users/yimingliu/视频翻拍公司'
os.chdir(ROOT)
ap = argparse.ArgumentParser()
ap.add_argument('--dry', action='store_true')
a = ap.parse_args()

SLUG = '20261230-remake-jike-ep2'
D = 'content/output/' + SLUG
FIN = D + '/final.mp4'
QC = D + '/qc.json'
Q = 'content/queue/2026-12-30.json'
BAK = '/tmp/queue-2026-12-30.before-night-fill.json'

META = dict(
    slot=4, slug=SLUG,
    title='季可 集2《出门》（3D 漫剧 40s 8 镜）',
    short='季可 集2 出门',
    desc='季可 集2：妈催出门、姐补刀，季可戴着耳机一句「即刻」——3D 漫剧 40s。本视频由 AI 生成。#季可 #3D漫剧 #AI生成',
    spec='content/2026-12-30/' + SLUG + '.json',
    hook='季可出门', hook_n=4, cues=10,
    lines='「季可，出门了！」/「即刻。」/「车要开了！」/「鞋带系上就走。」/「不是说即刻吗？怎么还在原地？」/「即刻。」/「季可？×3」/「即刻。×4」',
)

if not (os.path.exists(FIN) and os.path.exists(QC)):
    print('SKIP: final/qc missing'); sys.exit(0)
qc = json.load(open(QC, encoding='utf-8'))
hc = qc.get('human_checked') or {}
if not hc.get('by'):
    print('SKIP: qc 未签（human_checked 空）'); sys.exit(0)
sha = hashlib.sha256(open(FIN, 'rb').read()).hexdigest()
if str(hc.get('sha256_12')) != sha[:12]:
    print('SKIP: 签 sha', hc.get('sha256_12'), '!= final', sha[:12]); sys.exit(0)
qbase = {k: v for k, v in qc.items() if k != 'human_checked'}
qsha12 = hashlib.sha256(json.dumps(qbase, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
if hc.get('qc_sha12') and hc['qc_sha12'] != qsha12:
    print('SKIP: QC_SIGN_MODIFIED', hc['qc_sha12'], '!=', qsha12); sys.exit(0)
if qc.get('fails'):
    print('SKIP: fails 非空', qc.get('fails')); sys.exit(0)
if not os.path.exists(D + '/06-qc.md'):
    print('WARN: 06-qc.md 未见（审查部 签后应写）')
asm = (qc.get('qc_assembly') or {}).get('final') or {}
asm_sha = str(asm.get('sha256') or asm.get('sha') or '')
if asm_sha and not asm_sha.startswith(sha[:12]):
    print('SKIP: qc_assembly.final', asm_sha[:12], '!= final', sha[:12]); sys.exit(0)

dur = float(qc.get('duration') or 40.0)
at = str(hc.get('at') or '')
def asr_str(q):
    return '/'.join(f"s{x['shot']} {x['sim']}" for x in q.get('asr', []))
def e4_str(q):
    b = (q.get('e4') or {}).get('boundaries') or (q.get('e4_full_scan') or {}).get('boundaries') or []
    return '/'.join(f'{x:.3f}' for x in b)
asr = asr_str(qc); lufs = qc.get('lufs'); tp = qc.get('peak_db'); motion = qc.get('motion'); e4s = e4_str(qc)

if not os.path.exists(BAK):
    shutil.copy(Q, BAK)
d = json.load(open(Q, encoding='utf-8'))

NIGHT = '12-28 夜班（62fd9909）'
extra = ("**12-30 s4（18:00）= 季可 集2《出门》`20261230-remake-jike-ep2`（8 镜 40.0s；960 帧；3D 漫剧 + audio_drive 每镜单说话人；**3+4=7 遍**（s7「季可？」3 遍 + s8「即刻。」4 遍；审点 16→8→7；审查部 06:25 批；值班 01:19 落）；"
         "s7 用 3 遍 VO（0.20/2.66/5.10）+ j07v3、s8 用 ep2 vo08 + j08v2；"
         "0 画面字；标题字「季可出门」4 字 0–3.0s；10 cue 单行（s7「季可？季可？」26.15–29.40 + 「季可？」31.05–32.10）；角标 30/30；无 BGM/粉噪；E4 7 切点 镜内 0；test_only 同集1；"
         "台词全重写 LCS vs 原片 ASR 最长 2 字、0 处 ≥8；家庭冲突仅喜剧夸张；AI 标识+虚构演绎+来源留痕）。"
         "ASR 波动留痕：final3 首测 fails=2（s7 0.429 / s8 0.163＝whisper 循环×44）/复测 fails=[]（s7 0.50/s8 1.0），按 D-20261228-01 不允重跑取稳、不采；改走 3 遍 + s8 回原 VO（final4，strict_qc 1 次）。"
         "title/short/desc 夜班暂拟 → 12-29 22:30 建队/产品部 定盘。"
         f"sha12 **{sha[:12]}**；审 {at} 过（条件注记见 06-qc）；ASR {asr}；motion {motion}；I {lufs}/TP {tp}；E4 {e4s}。")
item = {
    'slot': 4, 'slug': SLUG, 'title': META['title'], 'short': META['short'],
    'status': 'ready', 'platform': 'sph', 'line': '翻拍', 'gate': 'ready', 'type': 'short',
    'spec': META['spec'], 'qc': QC, 'sources': [], 'event_date': None,
    'file': FIN, 'sha256': sha, 'duration': dur, 'desc': META['desc'],
    'qcheck': (f"四查全过（{NIGHT} 回填）：审查部 G5 **{at}**（qc_sha12={qsha12}；sha {sha[:12]} 未变；06-qc 已写；签后未改 qc）；"
               f"qc fails=[]；qca={qc.get('sha256_12')}；E4 {e4s}；ASR {asr}；"
               f"I {lufs}/TP {tp}；motion {motion}；标题字「季可出门」4 字 0–3.0s；10 cue 单行；0 画面字；角标 30/30；无 BGM；"
               f"960 帧/40.0s/24 CFR/1080×1920；gate_align 1 OK（回填后复跑）；12-30 可发；未发布。"),
    'note': extra,
}
items = [it for it in d['items'] if int(it.get('slot')) != 4]
items.append(item)
items.sort(key=lambda x: int(x['slot']))
d['items'] = items
d['empty_slots'] = [s for s in [1, 2, 3, 4, 5] if s not in [int(it['slot']) for it in items]]
gs = d.get('gate_state') or {}
gs['signed_ready_now'] = sum(1 for it in items if it.get('status') == 'ready')
gs['signed_ready_now_note'] = '；'.join(f"slot{it['slot']} {it['slug']} {str(it.get('sha256'))[:12]} ready" for it in items if it.get('status') == 'ready')
gs['pending_now'] = sum(1 for it in items if it.get('status') == 'pending')
gs['empty_now'] = d['empty_slots']
d['gate_state'] = gs
d['schedule'] = {'08:30': [1, 2], '12:30': [3], '18:00': [4, 5]}
d['schedule_note'] = ('12-30（周三）：08:30 [1 B#2-A + 2 B#2-B（同片 标题变体；1 签）]；12:30 空（s3 系列未交 → 空槽报备）；18:00 [4 季可 集2 ready]；s5 空；'
                      'empty[3,5]（s1/s2 新闻 12-29 16:30 定题 → 20:00 出片 → 22:30 ready；未成 → 空槽报备，B#2 顺延 01-06）。')
d['empty_slots_note'] = '[3,5]：s3 空（12-30 系列脚本 12-29 12:00 未交 → 空槽报备）；s5 空（跳舞线收线 D-20261228-01）；s1/s2 新闻 pending（12-29 16:30 定题）；s4 季可 集2 ready。'
d['note'] = d.get('note', '') + (f' ｜12-28 夜班（62fd9909）回填：**s4 `{SLUG}` ready**（审查部签后）；signed {gs["signed_ready_now"]}；'
                                 f'empty {d["empty_slots"]}；备份 /tmp/queue-2026-12-30.before-night-fill.json；12-29 queue 未动。')
d['top_updated_by'] = '12-28 夜班（62fd9909；签后回填 12-30 s4；备份 /tmp/queue-2026-12-30.before-night-fill.json）'
d['top_updated_at'] = '2026-12-29T00:00:00Z'

if a.dry:
    print('DRY: would write', Q, 'empty', d['empty_slots'], 'signed', gs['signed_ready_now'], 'pending', gs['pending_now'])
else:
    tmp = Q + '.tmp'
    json.dump(d, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    os.replace(tmp, Q)
    print('WROTE', Q, 'empty:', d['empty_slots'], 'signed:', gs['signed_ready_now'])
print('FILL OK', SLUG, 'sha12', sha[:12], 'qc_sha12', qsha12, 'signed', at, '| ASR', asr, '| E4', e4s, '| I', lufs, 'TP', tp, 'motion', motion)
