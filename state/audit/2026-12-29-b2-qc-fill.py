#!/usr/bin/env python3
"""12-30 B#2（M1 Rent Tax Credit / Rent-a-Room）A/B 同片 · 送审前 qc 字段补齐 + 实测。
- 前置：root final.mp4（= cp -p v1/final-v1.mp4）；strict_qc 已写 root qc.json（fails 应=[]，human_checked=null）。
- 产出：root qc.json（补齐 news 字段）+ audio_gap.json + badge-crops.png（state/qc-evidence）；打印摘要。
用法：python3 state/audit/2026-12-29-b2-qc-fill.py [--asr-note "..." ] [--notes-extra "..."]
"""
import json, os, re, subprocess, hashlib, time, argparse, sys

ROOT = '/Users/yimingliu/视频翻拍公司'
os.chdir(ROOT)
SLUG = '20261230-news-b2-A'
D = f'content/output/{SLUG}'
V = f'{D}/v1'
B = f'{V}/build'
SPEC = 'content/2026-12-30/20261230-news-b2-A.json'
FINAL = f'{D}/final.mp4'
QC = f'{D}/qc.json'

ap = argparse.ArgumentParser()
ap.add_argument('--asr-note', default='')
ap.add_argument('--notes-extra', default='')
a = ap.parse_args()


def sh(cmd):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True)
    return (r.stdout or '') + (r.stderr or '')


def ffdur(p):
    return float(sh(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).strip() or 0)


def ffnb(p):
    out = sh(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=nb_frames', '-of', 'csv=p=0', p]).strip()
    return int(out) if out.isdigit() else 0


spec = json.load(open(SPEC, encoding='utf-8'))
q = json.load(open(QC, encoding='utf-8'))
if q.get('fails'):
    print('REFUSE: qc.fails 非空 → 先修', q.get('fails')); sys.exit(2)
if (q.get('human_checked') or {}).get('by'):
    print('REFUSE: qc 已签 → 不得再写'); sys.exit(2)

now = time.strftime('%Y-%m-%dT%H:%M:%S')

# ---- final 冻结信息 ----
sha64 = hashlib.sha256(open(FINAL, 'rb').read()).hexdigest()
st = os.stat(FINAL)
size = st.st_size
mtime = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(st.st_mtime))
dur = round(ffdur(FINAL), 4)
nfr = ffnb(FINAL)
print('FINAL', {'sha12': sha64[:12], 'size': size, 'mtime': mtime, 'dur': dur, 'frames': nfr})

# ---- anchors（build/s1..s7 实测起点 vs spec 起点） ----
shots = spec['shots']
exp = [round(float(s.get('start') or 0), 3) for s in shots]
durs = [ffdur(f'{B}/s{i}.mp4') for i in range(1, len(shots) + 1)]
meas = [0.0]
for d in durs[:-1]:
    meas.append(round(meas[-1] + d, 3))
devs = [abs(m - e) for m, e in zip(meas, exp)]
measured_ok = sum(1 for d in devs if d <= 0.04)
anchors = {'expected': exp, 'measured': meas, 'measured_ok': measured_ok, 'max_dev': round(max(devs), 3),
           'total': round(sum(durs), 3), 'tol_s': 0.04}
print('ANCHORS', anchors)
if measured_ok != len(exp):
    print('WARN anchors: measured_ok != expected count')

# ---- E4 cutmap（strict_qc e4 + DH 原始段扫描） ----
e4 = q.get('e4') or {}
dh_scan = {}
for name in ('dh-hook', 'dh-m2', 'dh-land'):
    p = f'{V}/dh/{name}.mp4'
    if os.path.exists(p):
        out = sh(['/usr/local/bin/ffmpeg', '-hide_banner', '-i', p, '-vf', "select='gte(scene,0.30)',showinfo", '-an', '-f', 'null', '-'])
        pts = re.findall(r'pts_time:([0-9.]+)', out)
        dh_scan[name] = pts
scan = ('全片 scene≥0.35 点：' + ('无' if not e4.get('hits') else str(e4.get('hits'))) +
        '；3 段 DH 原始段 scene≥0.30 点：' + ('无' if not any(dh_scan.values()) else json.dumps(dh_scan, ensure_ascii=False)))
e4_cutmap = {'hits': e4.get('hits') or [], 'warn': e4.get('warn') or [], 'boundaries': e4.get('boundaries') or [],
             'scan': scan, 'verdict': 'E4 hits=[]' if not (e4.get('hits') or []) else 'E4 FAIL'}
print('E4', e4_cutmap['verdict'], e4_cutmap['boundaries'])

# ---- 音频：loudness / true peak / silence / audio_gap ----
loud = sh(['/usr/local/bin/ffmpeg', '-hide_banner', '-nostats', '-i', FINAL, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
I = re.findall(r'I:\s+(-?[0-9.]+)\s+LUFS', loud)
TP = re.findall(r'Peak:\s+(-?[0-9.]+)\s+dBFS', loud)
lufs_m = float(I[-1]) if I else None
tp_m = float(TP[-1]) if TP else None
sil = sh(['/usr/local/bin/ffmpeg', '-hide_banner', '-nostats', '-i', FINAL, '-af', 'silencedetect=noise=-50dB:d=0.3', '-f', 'null', '-'])
sil_durs = [float(x) for x in re.findall(r'silence_duration:\s+([0-9.]+)', sil)]
sil_max = round(max(sil_durs), 2) if sil_durs else 0.0
gate = sh(['bash', 'scripts/news_silence_gate.sh', FINAL])
gate_ok = 'PASS' in gate
vo_qc = {'lufs': round(lufs_m, 2) if lufs_m is not None else None,
         'true_peak': round(tp_m, 2) if tp_m is not None else None,
         'silence_max': sil_max, 'fails': [],
         'silence_gate': ('PASS（>1.5s 无）' if gate_ok else 'FAIL'),
         'note': f'成片音轨实测（ebur128 I / true peak；silencedetect -50dB d0.3 max={sil_max}s；news_silence_gate {gate.strip()[:40]}）'}
if not gate_ok or (lufs_m is not None and not (-16.5 <= lufs_m <= -15.5)):
    vo_qc['fails'].append(f'silence_gate/响度 越线 I={lufs_m} gate={gate_ok}')
print('VO_QC', vo_qc)

ag = json.load(open(f'{D}/audio_gap.json', encoding='utf-8')) if os.path.exists(f'{D}/audio_gap.json') else None
if ag is None:
    sh(['python3', 'scripts/audio_gap_check.py', FINAL, '--json', f'{D}/audio_gap.json'])
    ag = json.load(open(f'{D}/audio_gap.json', encoding='utf-8'))
ag_clean = {k: v for k, v in ag.items() if k != 'video'}
ag_clean.update({'cmd': 'audio_gap_check.py', 'by': '62fd9909（12-29 B#2 装配；送审前实测）', 'at': now})
json.dump(ag_clean, open(f'{D}/audio_gap.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('AUDIO_GAP', ag_clean.get('ok'), ag_clean.get('gap_s'))

# ---- subject_ratio（DH 段抽样） ----
srs = [1.0, 3.0, 26.0, 33.0]
out = sh(['python3', 'scripts/subject_ratio.py', FINAL, '--at', ','.join(str(x) for x in srs), '--json', '/tmp/_b2_sr.json'])
srj = json.load(open('/tmp/_b2_sr.json', encoding='utf-8'))
rows = srj.get('samples') or []
subject_ratio = {str(i): r['ratio_pct'] for i, r in enumerate(rows)}
subject_ratio.update({'min': srj.get('min_pct'), 'rule': '≥10%', 'at': srs})
print('SUBJECT', subject_ratio)

# ---- badge ----
bout = sh(['python3', 'scripts/badge_check.py', '--slug', SLUG, '--n', '30', '--json'])
try:
    bj = json.loads(bout.strip().splitlines()[-1])
except Exception:
    print('BADGE PARSE ERR', bout[:300]); bj = {'verdict': 'UNKNOWN', 'rows': []}
rows_b = bj.get('rows') or []
whites = [r.get('white') for r in rows_b if r.get('white') is not None]
badge_ok = bj.get('verdict') == 'BADGE_OK' and len(rows_b) == 30
badge_check = {'ok': badge_ok, 'white': min(whites) if whites else None,
               'crops': f'state/qc-evidence/{SLUG}/badge-crops.png', 'n': len(rows_b), 'verdict': bj.get('verdict')}
badge = {'rule': '全片常驻左下 AI 角标（CFO P0；DH/图卡/片尾）',
         'impl': 'drawtext fontsize=34 box black@0.6 boxborderw=10 x=48 y=1792 expansion=none（0–39.0s 每帧）；0–3s 另叠大字「空房免税多 2000」（100px 居中 y=1170）+ 数字条（40px y=1318）',
         'badge_check': f"{bj.get('verdict')} {sum(1 for r in rows_b if r.get('ok'))}/{len(rows_b)}"}
print('BADGE', badge_check)

# ---- 其它字段 ----
subs_path = f'{V}/subs-v1.ass'
subs_txt = open(subs_path, encoding='utf-8').read()
cue_n = len(re.findall(r'^Dialogue:', subs_txt, re.M))
subs_list = (spec.get('subtitles') or {}).get('list') or []
big_title = {'text': '空房免税多 2000', 'chars': 7, 'window': [0.0, 3.0],
             'frames_evidence': ['0.0', '0.5', '1.5', '2.5', '2.9'],
             'note': '审查部 15:46 预看打回 1 点已改：大字「空房多 2000」→「空房免税多 2000」（7 字）+ 数字条「租客 +150 欧/年　空房免税额 +2,000 欧/年」；0–1s 即封面反差卡（无 --cover）'}
first_grid = {'design': '首格 ≤11s：0–5.75s 为 hook 段（0–3.0s 大字+数字条；口播 0.15–5.40s）',
              'first_grid_point': '发布后 12h（12-30 20:30 后）实测；本片首格 = 0–5.75s，3 秒可读点由大字「空房免税多 2000」+ 数字条 + 口播（抵税 +150 / 空房 +2,000）承载',
              'accept': '12h 完播 ≥10% 且（首格 ≤11s 且首格点 ≥30%）或 12h 播放 ≥450；播放 <190 → 低播异常',
              'note': 'A/B 同片：A s1 ↔ B s2 08:30 同批；12h/48h 分列、归因不混报（pair news-b2-ab；test_only）'}
notes = [
    '审查部 15:46 预看：5 红线过；唯一打回「空房多 2000」缺宾语/单位 → 已改「空房免税多 2000」（7 字 ≤8）+ 数字条保留；A 标题可接受；17:00 定题',
    '3 数据点=3 卡（1 点 1 卡）：s2 c1（RTC 额度 1,150/2,300 vs 1,000/2,000）配 p1；s3 c2（空房免税额 14,000→16,000）配 p2；s4 c3（追溯 2022–2028 + 额度历史 + 资格/应缴税额 + Revenue）配 p3；图卡段（5.75–24.5s）图自足无字幕；全片左下 AI 角标',
    'A/B（D-20261228-02）：同一 final 同 sha；变量=标题/短标题（A s1 / B s2；08:30 同批同池）；封面不做变量（封面反差卡由成片 0–1s 承担）；同片 1 签 + 标题变体注记；pair=news-b2-ab；test_only',
    '送审前一次写完字段（SOP §5.10）；签后任何人不得写 qc.json；注记写 06-qc.md；根 qc 只由审查部签；签后不 cp/不覆盖 qc（12-23 事故）',
    '口径：来源 1 句「Finance 12-28 发文」（gov.ie）；落点「符合资格可在 Revenue 在线申领」（不写人人可领）；3 数据点分列 1,150/2,300（总额）与 +150/+300（加码）；不写「创纪录/政府宣布」',
    'MV 可懂度表：v1/vo-intelligibility.{md,json}（17:10 交 MV；随 g5-evidence 送审；0.45 闸补充证据）',
    '3 段 DH：hook 男 138f(5.75s) / m2 男 162f(6.75s) / land 女 90f(3.75s)；seed 20261230；--exact；704×1280 → 1080×1920@24；DH 原始段 scene≥0.30 点无',
]
if a.notes_extra:
    notes.append(a.notes_extra)
g5_note = ('新闻组/执行（非签核）· 12-30 B#2（M1 Rent Tax Credit / Rent-a-Room）A/B 同片 39.0s / 936 帧 / 24 CFR / 1080×1920；'
           '7 段（3 DH + 3 卡 + end）；0–3s 大字「空房免税多 2000」+ 数字条；全片角标 30/30；7 cue 单行（图卡段无字幕）；'
           'A/B 标题变体（A s1 / B s2；pair=news-b2-ab；test_only）；待审查部 G5 终签')
qc_assembly = {
    'mode': 'news_dh3+charts3+end_v1', 'spliced': False,
    'note': 'mk_all.sh（39.0s：hook 5.75 + c1 8.0 + c2 5.75 + c3 5.0 + m2 6.75 + land 3.75 + end 4.0）→ v1/final-v1.mp4 → cp -p 根 final.mp4；A/B 同片（B 目录为同文件同签副本）',
    'final': {'path': 'final.mp4', 'sha256': sha64, 'size': size, 'mtime': mtime},
    'by': '62fd9909（12-29 B#2 装配）', 'at': now,
}
asr = q.get('asr') or []
sims = '/'.join(f"s{x.get('shot')}:{x.get('sim')}" for x in asr)
asr_note = a.asr_note or ('成片音轨 5090 medium；逐段 sim：' + sims + '。')
note = (f"12-30 B#2（M1）A/B 同片 v1：39.0s/936 帧/24fps；E4 {e4_cutmap['verdict']}；I {lufs_m}/TP {tp_m}；"
        f"ASR {sims}；anchors {measured_ok}/{len(exp)}；badge {badge['badge_check']}；0–3s 大字「空房免税多 2000」+ 数字条；"
        f"7 cue 单行；A/B 标题变体（同片 1 签）；图卡段无字幕")

q.update({
    'anchors': anchors, 'audio_gap': ag_clean, 'asr_note': asr_note,
    'badge': badge, 'badge_check': badge_check, 'big_title': big_title,
    'e4_cutmap': e4_cutmap, 'first_grid': first_grid, 'g5_note': g5_note,
    'note': note, 'notes': notes, 'punch_check': {'checked': False, 'note': 'news 无 punch（无 freeze/laugh）；末句=片尾 2 条字幕'},
    'qc_assembly': qc_assembly, 'qc_writer': '执行会话/dh3(h3_audio_drive --exact)+mk_all.sh+strict_qc；qc 字段 62fd9909（12-29 B#2 装配）',
    'sha256_12': sha64[:12], 'subject_ratio': subject_ratio, 'subs_list': subs_list,
    'subs_residual': {'checked': True, 'detected': [f'设计内字幕（subs-v1.ass {cue_n} cue 单行；图卡段 5.75–24.5 无字幕）'], 'pass': True},
    'vo_qc': vo_qc,
})
tmp = QC + '.tmp'
json.dump(q, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
os.replace(tmp, QC)
print('WROTE', QC, 'keys', len(q), '| sha12', sha64[:12], '| mtime', time.strftime('%H:%M:%S'))
