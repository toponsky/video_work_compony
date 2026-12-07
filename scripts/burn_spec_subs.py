#!/usr/bin/env python3
"""给火山出的片子烧字幕：按 spec 的台词顺序均分时长。

2026-12-03 字幕口径（夜间协调）：宋体 / 只描边无底衬 / 关闭阴影（原 PingFang + 半透明底框作废）。用法：python3 scripts/burn_spec_subs.py --spec x.json --video in.mp4 --out out.mp4"""
import argparse, json, os, subprocess

def dur(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode().strip())


def wrap(line, n=16):
    """一行字幕最多 n 个汉字（1080 宽、52 号字），超了在标点处断成两行（ASS 用 \\N）。"""
    if len(line) <= n:
        return line
    cut = None
    for i in range(min(len(line), n), max(0, n - 6), -1):
        if line[i-1] in "，。！？；：、,.!?;:":
            cut = i
            break
    if cut is None:
        cut = n
    head, tail = line[:cut], line[cut:]
    if len(tail) > n:
        return head + "\\N" + "…"
    return head + "\\N" + tail

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--spec",required=True); ap.add_argument("--video",required=True)
    ap.add_argument("--out",required=True); a=ap.parse_args()
    sp=json.load(open(a.spec,encoding="utf-8")); lines=[s.get("line","") for s in sp["shots"] if s.get("line")]
    total=dur(a.video); per=total/max(1,len(lines))
    hdr="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S, Songti SC, 46, &H00FFFFFF, &H00000000, &H00000000, 1, 1, 4, 0, 2, 50, 50, 220, 1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def ts(t):
        h=int(t//3600); m=int(t%3600//60); s=t%60; return f"{h}:{m:02d}:{s:05.2f}"
    ev=[f"Dialogue: 0,{ts(i*per)},{ts((i+1)*per-0.1)},S,,0,0,0,,{wrap(l)}" for i,l in enumerate(lines)]
    ass="/tmp/_burn.ass"; open(ass,"w",encoding="utf-8").write(hdr+"\n".join(ev)+"\n")
    vf=f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,ass={ass}"
    subprocess.run(["ffmpeg","-y","-i",a.video,"-vf",vf,"-c:a","copy",a.out,"-loglevel","error"],check=True)
    print("saved",a.out)

if __name__=="__main__": main()
