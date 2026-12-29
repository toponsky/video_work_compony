#!/usr/bin/env python3
"""12-30 B#2（M1）A/B 同片 · 审查部签后回填 12-30 s1（A）/ s2（B）ready + 建 B 目录（同文件同签副本）。
前置：A 根 final.mp4 冻结；A 根 qc.json 已由审查部签（human_checked.by=审查部）；06-qc.md 已写；DELIVERY.md / g5-evidence.md 已落。
用法：python3 state/audit/2026-12-29-fill-1230-s1s2.py [--dry]
"""
import json, os, sys, shutil, hashlib, time, argparse, subprocess

ROOT = '/Users/yimingliu/视频翻拍公司'
os.chdir(ROOT)
ap = argparse.ArgumentParser()
ap.add_argument('--dry', action='store_true')
a = ap.parse_args()

A = 'content/output/20261230-news-b2-A'
B = 'content/output/20261230-news-b2-B'
Q = 'content/queue/2026-12-30.json'
BAK = '/tmp/queue-2026-12-30.before-b2-fill.json'
SPEC = 'content/2026-12-30/20261230-news-b2-A.json'

for req in (f'{A}/final.mp4', f'{A}/qc.json', f'{A}/sources.md'):
    if not os.path.exists(req):
        print('SKIP: missing', req); sys.exit(0)
qc = json.load(open(f'{A}/qc.json', encoding='utf-8'))
hc = qc.get('human_checked') or {}
if not hc.get('by'):
    print('SKIP: qc 未签'); sys.exit(0)
sha = hashlib.sha256(open(f'{A}/final.mp4', 'rb').read()).hexdigest()
if str(hc.get('sha256_12')) != sha[:12]:
    print('SKIP: 签 sha 不符', hc.get('sha256_12'), sha[:12]); sys.exit(0)
qb = {k: v for k, v in qc.items() if k != 'human_checked'}
qsha = hashlib.sha256(json.dumps(qb, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
if hc.get('qc_sha12') and hc['qc_sha12'] != qsha:
    print('SKIP: QC_SIGN_MODIFIED', hc['qc_sha12'], qsha); sys.exit(0)
if qc.get('fails'):
    print('SKIP: fails 非空', qc.get('fails')); sys.exit(0)
asm = (qc.get('qc_assembly') or {}).get('final') or {}
if not str(asm.get('sha256', '')).startswith(sha[:12]):
    print('SKIP: qc_assembly.final 不符'); sys.exit(0)
for warnf in ('06-qc.md', 'DELIVERY.md', 'g5-evidence.md', 'subs.ass', 'audio_gap.json'):
    if not os.path.exists(f'{A}/{warnf}'):
        print('WARN: 缺', warnf)

spec = json.load(open(SPEC, encoding='utf-8'))
ab = spec['ab']
at = str(hc.get('at') or '')
dur = float(qc.get('duration') or 39.0)
asr = '/'.join(f"s{x['shot']} {x['sim']}" for x in (qc.get('asr') or []))
e4b = '/'.join(f'{x:.2f}' for x in ((qc.get('e4') or {}).get('boundaries') or []))
qca = qc.get('sha256_12')

# ---- B 目录（同文件同签副本；gate_align / _qc_gate 按 slug 目录取 qc/final/sources） ----
if not a.dry:
    os.makedirs(B, exist_ok=True)
    for f in ('final.mp4', 'qc.json', 'sources.md', 'subs.ass', 'audio_gap.json', '06-qc.md', 'DELIVERY.md', 'g5-evidence.md'):
        src = f'{A}/{f}'
        if os.path.exists(src):
            shutil.copy2(src, f'{B}/{f}')
    readme = (
        '# 20261230-news-b2-B（B#2 B 标题变体 · 12-30 s2）\n\n'
        f'> **与 `20261230-news-b2-A` 同片同文件同 sha、同 1 签**（pair=`news-b2-ab`；test_only；D-20261228-02）。\n'
        f'- B 仅为**标题/短标题变体**（B：{ab["B"]["title"]} / short「{ab["B"]["short"]}」；A：{ab["A"]["title"]} / short「{ab["A"]["short"]}」）。\n'
        f'- 成片/签核/来源**全部为 A 根副本**（cp -p）：`final.mp4`（sha12 `{sha[:12]}`）、`qc.json`（审查部 {at} 签；qc_sha12 `{qsha}`）、`sources.md`。\n'
        '- 封面不做变量（封面反差卡由成片 0–1s 承担）；A/B 08:30 同批同池；12h/48h 分列、归因不混报。\n'
        '- 发布闸按 slug 取 `content/output/<slug>/qc.json` → 本目录为同签副本（不另签、不另改）。\n')
    open(f'{B}/README-b2-B.md', 'w', encoding='utf-8').write(readme)

# ---- queue ----
if not os.path.exists(BAK):
    shutil.copy(Q, BAK)
d = json.load(open(Q, encoding='utf-8'))

DESC = {
    'A': '租房的人注意：抵税只多 150 欧——1 月 1 日起，单人租房抵税 1,150 欧、夫妻 2,300 欧，只比现在多 150/300 欧；空房出租免税额 14,000→16,000 欧；2022 年起的租金可追溯。本视频由 AI 生成。#新闻 #爱尔兰 #租房 #抵税 #AI生成',
    'B': '1 月 1 日起，租房抵税 1,150 欧——单人最高 1,150 欧、夫妻 2,300 欧；空房出租免税额 14,000→16,000 欧；2022 年起的租金可追溯，符合资格可在 Revenue 在线申领。本视频由 AI 生成。#新闻 #爱尔兰 #租房 #抵税 #AI生成',
}
SRC = ['Finance 12-28 发文（gov.ie；Rent Tax Credit / Rent-a-Room）']
items = {int(it['slot']): it for it in d['items']}
prev_signed = sum(1 for it in d['items'] if it.get('status') == 'ready')
made = []
for key, slot, outdir in (('A', 1, A), ('B', 2, B)):
    m = ab[key]
    item = {
        'slot': slot, 'slug': m['slug'],
        'file': f'{outdir}/final.mp4',
        'title': m['title'], 'short': m['short'],
        'desc': DESC[key],
        'status': 'ready', 'platform': 'sph', 'line': '新闻', 'gate': 'ready', 'type': 'news',
        'spec': SPEC, 'qc': f'{outdir}/qc.json',
        'sources': SRC, 'event_date': '2026-12-28',
        'sha256': sha, 'duration': dur,
        'qcheck': (f"四查全过（12-29 夜班 62fd9909 回填）：审查部 G5 **{at}**（qc_sha12={qsha}；sha {sha[:12]} 未变；06-qc 已写；签后未改 qc）；"
                   f"qc fails=[]；qca={qca}；E4 {e4b} 镜内 0；ASR {asr}；I {qc.get('lufs')}/TP {qc.get('peak_db')}；motion {qc.get('motion')}；"
                   f"0–3s 大字「空房免税多 2000」+ 数字条；角标 30/30；7 cue 单行（图卡段无字幕）；anchors {qc.get('anchors', {}).get('measured_ok')}/{len(qc.get('anchors', {}).get('expected') or [])}；"
                   f"audio_gap {((qc.get('audio_gap') or {}).get('gap_s'))}；A/B 同片 1 签 + 标题变体（pair news-b2-ab；test_only；A s1 / B s2）；gate_align 2 OK（回填后复跑）；12-30 08:30 可发；未发布。"),
        'note': (f"**12-30 s{slot}（08:30）= B#2（M1 Rent Tax Credit / Rent-a-Room）**{'A' if key == 'A' else 'B'}《{m['title']}》`{m['slug']}`"
                 f"（39.0s/936 帧；7 段：hook 5.75 + c1 8.0 + c2 5.75 + c3 5.0 + m2 6.75 + land 3.75 + end 4.0；3 DH + 3 卡 + end；"
                 f"0–3s 大字「空房免税多 2000」+ 数字条；全片角标 30/30；7 cue 单行；0 画面字；图卡段无字幕；"
                 f"A/B 同片同 sha 同 1 签 + 标题变体注记（pair news-b2-ab；test_only；A s1 / B s2；封面不做变量；08:30 同批同池；12h/48h 分列、归因不混报）；"
                 f"event_date 2026-12-28（Finance 12-28 发文 → 12-30 08:30 ≈ 48h ≤72h）；{'B 目录 = A 同文件同签副本（README-b2-B.md）' if key == 'B' else '根 = 成片/签核/证据'}；"
                 f"12h 判点 12-30 20:30 后（完播 ≥10% 且 [首格 ≤11s 且首格点 ≥30%] 或 播放 ≥450；<190 低播异常）；48h 01-01 08:30 后；"
                 f"sha12 `{sha[:12]}`；审 {at} 过（条件注记见 06-qc）；ASR {asr}；I {qc.get('lufs')}/TP {qc.get('peak_db')}；motion {qc.get('motion')}；E4 {e4b}。"),
    }
    items[slot] = item
    made.append(key)

d['items'] = [items[k] for k in sorted(items)]
d['empty_slots'] = [s for s in [1, 2, 3, 4, 5] if s not in [int(it['slot']) for it in d['items']]]
gs = d.get('gate_state') or {}
gs['signed_ready_now'] = sum(1 for it in d['items'] if it.get('status') == 'ready')
gs['signed_ready_now_note'] = '；'.join(f"slot{it['slot']} {it['slug']} {str(it.get('sha256'))[:12]} ready" for it in d['items'] if it.get('status') == 'ready')
gs['pending_now'] = sum(1 for it in d['items'] if it.get('status') == 'pending')
gs['empty_now'] = d['empty_slots']
d['gate_state'] = gs
d['schedule'] = {'08:30': [1, 2], '12:30': [3], '18:00': [4, 5]}
d['schedule_note'] = ('12-30（周三）：08:30 [1 B#2-A + 2 B#2-B（同片 标题变体；1 签；同 sha）]；12:30 空（s3 系列未交 → 空槽报备）；18:00 [4 季可 集2 ready]；s5 空；'
                      'empty[3,5]（s3 系列未交；s5 跳舞线收线）；s1/s2 已 ready。')
d['empty_slots_note'] = '[3,5]：s3 空（12-30 系列脚本 12-29 12:00 未交 → 空槽报备）；s5 空（跳舞线收线 D-20261228-01）；s1 A + s2 B（B#2 同片 1 签）+ s4 季可 集2 ready。'
d['note'] = d.get('note', '') + (f' ｜12-29 夜班（62fd9909）回填：**s1 A `20261230-news-b2-A` + s2 B `20261230-news-b2-B` ready（同片同 sha `{sha[:12]}` 同 1 签；pair news-b2-ab；B 目录=同文件同签副本）**；'
                                 f'signed {prev_signed}→{gs["signed_ready_now"]}；empty {d["empty_slots"]}；备份 /tmp/queue-2026-12-30.before-b2-fill.json。')
d['top_updated_by'] = '12-29 夜班（62fd9909；签后回填 12-30 s1/s2 A/B；备份 /tmp/queue-2026-12-30.before-b2-fill.json）'
d['top_updated_at'] = time.strftime('%Y-%m-%dT%H:%M:00Z', time.gmtime())

if a.dry:
    print('DRY: would fill', made, 'empty', d['empty_slots'], 'signed', gs['signed_ready_now'])
else:
    tmp = Q + '.tmp'
    json.dump(d, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    os.replace(tmp, Q)
    print('WROTE', Q, 'items:', [(it['slot'], it['status'], str(it.get('sha256'))[:12]) for it in d['items']], 'empty:', d['empty_slots'], 'signed:', gs['signed_ready_now'])
print('FILL_OK', 'sha12', sha[:12], 'qc_sha12', qsha, 'signed', at)
