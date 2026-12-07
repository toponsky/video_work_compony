#!/usr/bin/env python3
"""从视频/音频提取可用的音色样本：去静音、限长、统一 24k 单声道。
用法：python3 scripts/make_voice_sample.py --src a.mp4 --out assets/voices/mother.wav [--max 20]
"""
import argparse, subprocess, os

def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--src",required=True); ap.add_argument("--out",required=True)
    ap.add_argument("--max",type=int,default=20)
    a=ap.parse_args()
    tmp="/tmp/vs_raw.wav"
    subprocess.run(["ffmpeg","-y","-i",a.src,"-vn","-ac","1","-ar","24000",tmp,"-loglevel","error"])
    # 去首尾静音
    out=f"/tmp/vs_trim.wav"
    subprocess.run(["ffmpeg","-y","-i",tmp,"-af",
                    "silenceremove=start_periods=1:start_silence=0.1:start_threshold=-45dB:"
                    "stop_periods=1:stop_silence=0.2:stop_threshold=-45dB",
                    out,"-loglevel","error"])
    dur=float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{out}"') or 0)
    if dur > a.max:
        out=f"/tmp/vs_cut.wav"
        subprocess.run(["ffmpeg","-y","-i",f"/tmp/vs_trim.wav","-t",str(a.max),out,"-loglevel","error"])
    src=out if dur<=a.max else "/tmp/vs_cut.wav"
    os.makedirs(os.path.dirname(a.out),exist_ok=True)
    subprocess.run(["ffmpeg","-y","-i",src,"-ac","1","-ar","24000",a.out,"-loglevel","error"])
    print(a.out, round(float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{a.out}"') or 0),2),"s")

if __name__=="__main__": main()
