#!/usr/bin/env python3
"""歌曲线：主题 → 歌词(deepseek-pro) → ACE-Step 出歌 → produce.py 出片。
用法：python3 scripts/make_song.py --theme "加班的夜里" --day 2026-12-03 [--seconds 15]
"""
import argparse, json, os, subprocess, sys

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRO=os.path.expanduser("~/.agents/skills/deepseek-pro/scripts/pro.py")

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--theme",required=True)
    ap.add_argument("--day",required=True); ap.add_argument("--seconds",type=float,default=15)
    ap.add_argument("--bpm",type=int,default=84); a=ap.parse_args()
    slug=f"{a.day.replace('-','')}-song"
    outdir=os.path.join(ROOT,"content","output",slug); os.makedirs(outdir,exist_ok=True)
    # 1) 歌词
    prompt=(f"写一首 15 秒的中文短视频歌曲，主题：{a.theme}。\n"
            "要求：4 句歌词，每句 6-10 个字，口语化，有画面感，适合循环副歌。\n"
            '只输出 json：{"lines":["句1","句2","句3","句4"],"tags":"ace-step 风格标签，英文，如 pop, warm female vocal, mid tempo"}')
    r=subprocess.run([sys.executable,PRO,"ask","--json","--prompt",prompt,"--max-tokens","1500"],
                     capture_output=True,text=True,timeout=300)
    txt=(r.stdout or "")
    start=txt.find("{"); end=txt.rfind("}")
    data=json.loads(txt[start:end+1])
    lines=data["lines"]; tags=data.get("tags","pop, warm female vocal")
    print("歌词:", " / ".join(lines), flush=True)
    # 2) 出歌
    song=os.path.join(outdir,"song.wav")
    if not os.path.exists(song):
        r=subprocess.run([sys.executable,os.path.join(ROOT,"scripts","make_bgm.py"),
            "--tags",tags,"--seconds",str(a.seconds),"--bpm",str(a.bpm),
            "--lyrics","\n".join(lines),"--out",song],capture_output=True,text=True,timeout=1800)
        print((r.stdout or r.stderr)[-200:], flush=True)
    if not os.path.exists(song): sys.exit("出歌失败")
    # 3) spec + 出片
    spec={"slug":slug,"type":"music","badge":"原创歌曲","audio":f"content/output/{slug}/song.wav",
          "lines":lines,"keywords":[a.theme]}
    sp=os.path.join(ROOT,"content",a.day,f"{slug}.json"); os.makedirs(os.path.dirname(sp),exist_ok=True)
    json.dump(spec,open(sp,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    r=subprocess.run([sys.executable,os.path.join(ROOT,"scripts","produce.py"),sp],
                     capture_output=True,text=True,timeout=3600)
    print((r.stdout or r.stderr)[-300:], flush=True)
    print("spec",sp)

if __name__=="__main__": main()
