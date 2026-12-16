#!/usr/bin/env python3
"""按 spec 顺序从 WAV 源重建音轨（48k stereo）：DH=drv/、图表=vo/、标题卡=hook.wav、无 audio=静音；每段 pad/trim 到 clip 实际时长。"""
import json, os, subprocess, sys
slug=sys.argv[1]; O=f'content/output/{slug}'
s=json.load(open(f'content/{slug}.json',encoding='utf-8'))
def run(c): return subprocess.run(c,capture_output=True,text=True)
def dur(p):
    return float(run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p]).stdout.strip())
A=f'{O}/build/audios'; os.makedirs(A,exist_ok=True)
files=[]
for k,sh in enumerate(s['shots']):
    n=sh['n']; kind=sh['kind']
    clip=f"{O}/clips_hd/{n}.mp4" if kind=='dh' else f"{O}/clips/{n}.mp4"
    cd=dur(clip)
    if kind=='dh': src=f"{O}/drv/{n}.wav"
    elif sh.get('audio'): src=sh['audio']; src=f"{O}/{src}" if not src.startswith('/') else src
    else: src=None
    out=f"{A}/{k:02d}_{n}.wav"
    if src and os.path.exists(src):
        cmd=['ffmpeg','-v','error','-y','-i',src,'-af',f"apad,atrim=0:{cd:.3f},aresample=48000,aformat=channel_layouts=stereo",'-ac','2','-ar','48000','-c:a','pcm_s16le',out]
    else:
        cmd=['ffmpeg','-v','error','-y','-f','lavfi','-i',f'anullsrc=r=48000:cl=stereo','-t',f'{cd:.3f}','-c:a','pcm_s16le',out]
    r=run(cmd)
    if r.returncode: print('ERR',n,r.stderr[-200:]); sys.exit(1)
    files.append(out)
lst=f'{O}/build/audiocat.txt'
open(lst,'w').write(''.join(f"file '{os.path.abspath(f)}'\n" for f in files))
r=run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',lst,'-c:a','pcm_s16le',f'{O}/build/audio_clean.wav'])
if r.returncode: print('ERR concat',r.stderr[-300:]); sys.exit(1)
print('AUDIO_CLEAN_OK',len(files),'clips',round(dur(f'{O}/build/audio_clean.wav'),2),'s')
