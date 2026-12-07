#!/usr/bin/env python3
"""角色音色生产：Seed Audio 文字造音色 → 归一化 → 存入 assets/voices/。
用法：
  python3 scripts/voice_design.py --char popo --desc "六十三岁老太太，声音沙哑、偏低，说话带刺" --text "这房，写的是我的名。"
  加 --promote 直接覆盖 assets/voices/<char>.wav（会先备份旧的）
"""
import argparse, os, shutil, subprocess, sys, datetime

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RH=os.path.expanduser("~/.agents/skills/runninghub/scripts/runninghub.py")
OUTDIR=os.path.join(ROOT,"assets","voices","seed")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--char",required=True); ap.add_argument("--desc",required=True)
    ap.add_argument("--text",required=True); ap.add_argument("--promote",action="store_true")
    ap.add_argument("--rate",type=int,default=0)
    a=ap.parse_args()
    os.makedirs(OUTDIR,exist_ok=True)
    raw=os.path.join(OUTDIR,f"{a.char}.wav")
    prompt=f"一位{a.desc}，说：{a.text}"
    cmd=[sys.executable,RH,"--endpoint","bytedance/doubao-seed-audio-1.0",
         "--param",f"text_prompt={prompt}","--param",f"speech_rate={a.rate}","-o",raw]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=900)
    print((r.stdout or r.stderr)[-300:])
    if not os.path.exists(raw): sys.exit("生成失败")
    norm=os.path.join(OUTDIR,f"{a.char}_norm.wav")
    subprocess.run(["ffmpeg","-y","-i",raw,"-af","loudnorm=I=-16:TP=-1.5","-ar","48000",norm,"-loglevel","error"],check=True)
    print("归一化:",norm)
    if a.promote:
        dst=os.path.join(ROOT,"assets","voices",f"{a.char}.wav")
        bak=os.path.join(ROOT,"assets","voices",f"archive-{datetime.date.today():%Y%m%d}")
        os.makedirs(bak,exist_ok=True)
        if os.path.exists(dst): shutil.copy(dst,os.path.join(bak,f"{a.char}.wav"))
        shutil.copy(norm,dst); print("已替换:",dst,"（旧文件备份在",bak,"）")

if __name__=="__main__": main()
