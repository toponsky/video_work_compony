#!/usr/bin/env python3
"""用 IndexTTS-2.5（5090:7860）生成中文配音。用法：
python3 scripts/indextts_tts.py --text "台词" --out out.wav [--ref content/voices/ref-zh.wav] [--emo '']
"""
import argparse, os, shutil, sys
from gradio_client import Client, handle_file

HOST="http://192.168.178.104:7860"
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def synth(text, ref, out, emo="", emo_weight=0.65, duration_factor=1.0):
    c=Client(HOST, verbose=False)
    r=c.predict("Same as the voice reference", handle_file(ref), text, "ZH",
                handle_file(ref), emo_weight, 0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,
                emo, False, 120, duration_factor, True, 0.8, 30, 0.8, 0.0, 3, 10.0, 1500,
                api_name="/gen_single")
    v=r.get("value") if isinstance(r,dict) else r
    shutil.copy(v, out)
    return out

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--text",required=True); ap.add_argument("--out",required=True)
    ap.add_argument("--ref",default=os.path.join(ROOT,"content/voices/ref-zh.wav"))
    ap.add_argument("--emo",default=""); ap.add_argument("--weight",type=float,default=0.65)
    a=ap.parse_args()
    print(synth(a.text, a.ref, a.out, a.emo, a.weight))
