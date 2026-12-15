#!/usr/bin/env python3
"""longform-02 时长对齐：按 vo/*.wav 实测时长重算 spec 的 dur/start/end/frames + 总时长 + DH 秒。
用法：TTS 跑齐 29 个 wav 后执行  python3 content/2026-12-16/build/retime_lf02.py"""
import json, os, subprocess, sys
SP = 'content/2026-12-16/20261216-longform-02.json'
O  = 'content/output/20261216-longform-02'
def dur(p):
    r = subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())
d = json.load(open(SP, encoding='utf-8'))
# 保护：wav 不齐时绝不写盘（2026-12-15 教训：TTS 重建中会把 spec 写成半成品）
_need = [ss['audio'] for ss in d['shots'] if ss.get('audio')]
_missing = [a for a in _need if not os.path.exists(os.path.join(O, a))]
if _missing:
    print(f'ABORT：缺 {len(_missing)} 个 wav，未写盘：{_missing[:6]}…'); sys.exit(2)
t = 0.0; miss = []
for s in d['shots']:
    a = s.get('audio')
    if a:
        p = os.path.join(O, a)
        if not os.path.exists(p): miss.append(a); continue
        s['dur'] = round(dur(p), 3)
    s['start'] = round(t, 3); t += s['dur']; s['end'] = round(t, 3); s['frames'] = round(s['dur']*24)
dh = [s for s in d['shots'] if s['kind'] == 'dh']
dh_s = sum(s['dur'] for s in dh)
d['duration_target'] = round(t, 3); d['dh_seconds'] = round(dh_s, 3); d['dh_ratio'] = round(dh_s/t, 4)
maxd = max(s['dur'] for s in dh)
json.dump(d, open(SP,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'总 {t:.2f}s ({t/60:.2f}min) | DH {len(dh)} 段 {dh_s:.2f}s ({100*dh_s/t:.1f}%) | DH max {maxd:.3f}s | 缺 wav {len(miss)}')
print('超 5.0s 的 DH 段：', [(s['n'], round(s['dur'],2)) for s in dh if s['dur'] > 5.0])
