#!/usr/bin/env python3
"""成片自动质检：技术项 + ASR 台词比对。不合格返回非 0。
用法：python3 scripts/qc_check.py --video a.mp4 --spec spec.json
"""
import argparse, json, os, re, subprocess, sys, wave, audioop

def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()

try:  # 2026-12-03：whisper 有时整段输出繁体（习惯→習慣），繁简不统一会把好片判成不符
    import opencc as _opencc
    _T2S = _opencc.OpenCC("t2s")
except Exception:
    _T2S = None

def norm(s):
    s = s or ""
    if _T2S is not None:
        try: s = _T2S.convert(s)
        except Exception: pass
    return re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9]", "", s)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--video",required=True); ap.add_argument("--spec",required=True)
    ap.add_argument("--min-dur",type=float,default=8); ap.add_argument("--max-dur",type=float,default=60)
    a=ap.parse_args()
    fails=[]
    dur=float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{a.video}"') or 0)
    wh=sh(f'ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "{a.video}"')
    has_audio=bool(sh(f'ffprobe -v error -select_streams a -show_entries stream=codec_name -of csv=p=0 "{a.video}"'))
    print(f"时长 {dur:.2f}s 分辨率 {wh} 音轨 {'有' if has_audio else '无'}")
    if not (a.min_dur <= dur <= a.max_dur): fails.append(f"时长异常 {dur:.1f}s")
    if wh not in ("1080x1920","864x1536","640x1152"): fails.append(f"分辨率异常 {wh}")
    if not has_audio: fails.append("无音轨")
    black=sh(f'ffmpeg -i "{a.video}" -vf blackdetect=d=0.3:pix_th=0.10 -f null - 2>&1 | grep -c black_start')
    if black and int(black or 0) > 0: fails.append(f"检测到 {black} 处黑帧")
    if has_audio:
        sh(f'ffmpeg -y -i "{a.video}" -vn -ac 1 -ar 16000 /tmp/qc_a.wav -loglevel error')
        w=wave.open("/tmp/qc_a.wav"); d=w.readframes(w.getnframes())
        rms=audioop.rms(d,2)
        print(f"音频 RMS {rms}")
        if rms < 300: fails.append(f"音频过小 RMS={rms}")
        # ASR 比对
        spec=json.load(open(a.spec,encoding="utf-8"))
        expect="".join(norm(s["line"]) for s in spec.get("shots",[]))
        if not expect:  # A 线 spec 用 lines 而不是 shots
            expect="".join(norm(str(x)) for x in spec.get("lines",[]))
        out=sh(f'{sys.executable} "{os.path.join(os.path.dirname(os.path.abspath(__file__)), "whisper_remote_cli.py")}" /tmp/qc_a.wav --language zh --model small --output_format txt --output_dir /tmp/qc_asr >/dev/null 2>&1; cat /tmp/qc_asr/qc_a.txt')
        got=norm(out)
        print("期望:", expect[:60]); print("ASR :", got[:60])
        # 用字符覆盖率粗略判断
        hit=sum(1 for ch in set(expect) if ch in got)
        cov=hit/max(1,len(set(expect)))
        print(f"字符覆盖率 {cov:.0%}")
        if expect and cov < 0.8: fails.append(f"台词与脚本不符（覆盖 {cov:.0%}）")
    # 声画时长（2026-11-30 Owner 规则，company/10-h3-prompt.md §10）：空转 >15% 不合格
    d=os.path.dirname(os.path.abspath(a.video))
    _vo=os.path.join(d,"vo")
    if (os.path.isdir(os.path.join(d,"clips")) and os.path.isdir(_vo)
            and any(x.endswith(".wav") for x in os.listdir(_vo))):
        r=subprocess.run([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),"check_av_len.py"),d],
                         capture_output=True,text=True)
        lines=[l for l in (r.stdout or "").strip().splitlines() if l.strip()]
        if lines: print(lines[-1])
        if r.returncode!=0: fails.append("空转占比超 15%（见 check_av_len.py）")
    print("---")
    if fails:
        print("FAIL:", "；".join(fails)); sys.exit(1)
    print("PASS")

if __name__=="__main__": main()
