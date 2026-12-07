#!/usr/bin/env python3
"""把 make_serial_ep 出的四段拼成 60 秒成片，并按台词音频实际时长生成字幕。"""
import json, os, subprocess, sys

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG=sys.argv[1] if len(sys.argv)>1 else "20261205-serial-ep1"
EP_TAG=sys.argv[2] if len(sys.argv)>2 else "年货五万 · 第 1 集"
D=os.path.join(ROOT,"content","output",SLUG)
LINES=json.load(open(os.path.join(ROOT,"projects","20261204-serial-ep1","lines.json"),encoding="utf-8")) \
      if os.path.exists(os.path.join(ROOT,"projects","20261204-serial-ep1","lines.json")) else None

clips=[os.path.join(D,f"clip_ep{i}.mp4") for i in (1,2,3,4)]
for c in clips:
    assert os.path.exists(c), f"缺 {c}"

# 1) 拼接
lst=os.path.join(D,"concat.txt")
with open(lst,"w") as f:
    for c in clips: f.write(f"file '{c}'\n")
raw=os.path.join(D,"raw60.mp4")
subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-c","copy",raw,"-loglevel","error"],check=True)

# 2) 字幕：按每段内每句音频时长排
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode())
events=[]; t=0.0
for i in (1,2,3,4):
    seg_d=dur(clips[i-1])
    vos=[os.path.join(D,f"vo{i}_{k}.wav") for k in range(1,5)]
    vos=[v for v in vos if os.path.exists(v)]
    seg_lines=(LINES or {}).get(str(i),[])
    inner=t
    for k,v in enumerate(vos):
        d=dur(v)
        txt=seg_lines[k] if k < len(seg_lines) else ""
        if txt: events.append((inner, min(inner+d+0.25, t+seg_d), txt))
        inner+=d+0.45
    t+=seg_d
total=t

def ts(x):
    h=int(x//3600); m=int((x%3600)//60); s=x%60
    return f"{h}:{m:02d}:{s:05.2f}"
ass=[ "[Script Info]","ScriptType: v4.00+","PlayResX: 704","PlayResY: 1280","",
 "[V4+ Styles]",
 "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
 "Style: S, Songti SC, 42, &H00FFFFFF, &H00101010, &H00000000, 1, 1, 4, 0, 2, 46, 46, 190, 1",
 "Style: Tag, Songti SC, 34, &H00FFFFFF, &H00101010, &H00000000, 1, 1, 3, 0, 8, 46, 46, 70, 1",
 "","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
 f"Dialogue: 0,{ts(0.2)},{ts(2.6)},Tag,,0,0,0,,{EP_TAG}"]
for a,b,txt in events:
    ass.append(f"Dialogue: 0,{ts(a)},{ts(b)},S,,0,0,0,,{txt}")
ap=os.path.join(D,"subs60.ass"); open(ap,"w",encoding="utf-8").write("\n".join(ass))
final=os.path.join(D,"final60.mp4")
subprocess.run(["ffmpeg","-y","-i",raw,"-vf",f"ass={ap}:fontsdir=/System/Library/Fonts/Supplemental",
  "-c:v","libx264","-crf","19","-preset","medium","-c:a","aac","-b:a","192k",final,"-loglevel","error"],check=True)
print(f"成片 {final}  时长 {total:.1f}s  {len(events)} 条字幕")
