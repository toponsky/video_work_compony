#!/usr/bin/env python3
"""通用字幕生成（审查部 P0 断行口径，2026-12-16）：python3 scripts/make_subs_v2.py --spec S.json --out X.ass [--header-from old.ass] [--maxlen 17] [--maxlines 3]"""
import argparse, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from subs_wrap import wrap_events, wrap_events_semantic
def ts(v):
    h=int(v//3600); m=int((v%3600)//60); sec=v%60
    return f"{h}:{m:02d}:{sec:05.2f}"
HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,STHeiti,50,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,4,1,2,60,60,210,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ap=argparse.ArgumentParser()
ap.add_argument("--spec",required=True); ap.add_argument("--out",required=True)
ap.add_argument("--header-from",default=""); ap.add_argument("--maxlen",type=int,default=17); ap.add_argument("--maxlines",type=int,default=3)
a=ap.parse_args()
s=json.load(open(a.spec,encoding="utf-8"))
head=HEAD
if a.header_from and os.path.exists(a.header_from):
    old=open(a.header_from,encoding="utf-8").read().split("[Events]")[0]+"[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    if "Style:" in old: head=old
out=[head]; n=0
for sh in s["shots"]:
    tx=(sh.get("line") or "").strip()
    if not tx: continue
    for st,en,lines,fs in wrap_events_semantic(tx, float(sh["start"]), float(sh["end"]), a.maxlines):
        if en-st < 0.05: continue
        body = "\\N".join(lines)
        if fs < 50: body = "{\\fs%d}" % fs + body
        out.append("Dialogue: 0,%s,%s,Default,,0,0,0,,%s" % (ts(st),ts(en),body)); n+=1
open(a.out,"w",encoding="utf-8").write("\n".join(out)+"\n")
print("events",n)
