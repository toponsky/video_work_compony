#!/usr/bin/env python3
"""成片审查：抽帧拼图 + 技术指标。用法：python3 scripts/qc_video.py final.mp4 --shots 5"""
import argparse, subprocess, os, wave, audioop
from PIL import Image

def sh(c):
    return subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--shots",type=int,default=5)
    ap.add_argument("--out",default=None)
    a=ap.parse_args()
    v=a.video
    dur=float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{v}"') or 0)
    wh=sh(f'ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "{v}"')
    codec=sh(f'ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 "{v}"')
    has_audio=bool(sh(f'ffprobe -v error -select_streams a -show_entries stream=codec_name -of csv=p=0 "{v}"'))
    wav="/tmp/qc.wav"
    if has_audio:
        sh(f'ffmpeg -y -i "{v}" -vn -ac 1 -ar 16000 "{wav}" -loglevel error')
    print(f"时长 {dur:.2f}s | 分辨率 {wh} | 编码 {codec} | 音轨 {'有' if has_audio else '无'}")
    if has_audio and os.path.exists(wav):
        w=wave.open(wav); d=w.readframes(w.getnframes())
        print(f"音频 RMS {audioop.rms(d,2)}  峰值 {audioop.max(d,2)}")
    # 黑帧检测
    out=sh(f'ffmpeg -i "{v}" -vf blackdetect=d=0.2:pix_th=0.10 -f null - 2>&1 | grep black_start')
    print("黑帧:", out if out else "无")
    os.makedirs("/tmp/qcframes", exist_ok=True)
    imgs=[]
    for i in range(a.shots):
        t=dur*(i+0.5)/max(1,a.shots)
        p=f"/tmp/qcframes/f{i}.png"
        sh(f'ffmpeg -y -ss {t:.2f} -i "{v}" -frames:v 1 "{p}" -loglevel error')
        if os.path.exists(p): imgs.append((f"{t:.1f}s", Image.open(p)))
    if imgs:
        W=360; H=int(W*imgs[0][1].height/imgs[0][1].width)
        sheet=Image.new("RGB",(W*len(imgs),H),"white")
        for i,(t,im) in enumerate(imgs):
            sheet.paste(im.resize((W,H)),(W*i,0))
        out=a.out or (os.path.splitext(v)[0]+"-qc.png")
        sheet.save(out)
        print("拼图:", out, "时间点:", ", ".join(t for t,_ in imgs))

if __name__=="__main__":
    main()
