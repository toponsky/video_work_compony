#!/usr/bin/env python3
"""Shorts 拼接：从成片取两段拼成一条（1080x1920，AAC，faststart）。
用法：python3 shorts_splice.py <slug> <a0> <a1> <b0> <b1> <outname>"""
import sys, subprocess, os
slug,a0,a1,b0,b1,out=sys.argv[1:7]
V=f'content/output/{slug}'; src=f'{V}/final.mp4'; dst=f'{V}/{out}'
fc=(f"[0:v]trim=start={a0}:end={a1},setpts=PTS-STARTPTS[v0];"
    f"[0:a]atrim=start={a0}:end={a1},asetpts=PTS-STARTPTS[a0];"
    f"[0:v]trim=start={b0}:end={b1},setpts=PTS-STARTPTS[v1];"
    f"[0:a]atrim=start={b0}:end={b1},asetpts=PTS-STARTPTS[a1];"
    "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
cmd=['ffmpeg','-y','-hide_banner','-loglevel','error','-i',src,'-filter_complex',fc,'-map','[v]','-map','[a]',
     '-vf','scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920',
     '-c:v','libx264','-preset','veryfast','-crf','20','-threads','4','-pix_fmt','yuv420p','-r','24',
     '-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',dst]
# note: -vf combined with -filter_complex not allowed; apply scale inside complex instead
fc=fc.replace('[v0]','[v0]').replace(';[v][a]','')
fc=(f"[0:v]trim=start={a0}:end={a1},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920[v0];"
    f"[0:a]atrim=start={a0}:end={a1},asetpts=PTS-STARTPTS[a0];"
    f"[0:v]trim=start={b0}:end={b1},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920[v1];"
    f"[0:a]atrim=start={b0}:end={b1},asetpts=PTS-STARTPTS[a1];"
    "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
cmd=['ffmpeg','-y','-hide_banner','-loglevel','error','-i',src,'-filter_complex',fc,'-map','[v]','-map','[a]',
     '-c:v','libx264','-preset','veryfast','-crf','20','-threads','4','-pix_fmt','yuv420p','-r','24',
     '-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',dst]
r=subprocess.run(cmd,capture_output=True,text=True)
if r.returncode: print('ERR', r.stderr[-400:]); sys.exit(1)
d=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',dst],capture_output=True,text=True).stdout.strip()
print('SPLICE_OK',dst,d,'s')
