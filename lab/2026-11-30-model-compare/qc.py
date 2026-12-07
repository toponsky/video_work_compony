#!/usr/bin/env python3
"""三版对照审计（只读，不改产线）：
  时长/分辨率/音量/动作强度/ASR 台词命中/空转占比（复用 check_av_len）。
用法：python3 lab/2026-11-30-model-compare/qc.py lab-claude lab-deepseek lab-gemini
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def sh(c):
    return subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()


def dur(p):
    return float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{p}"') or 0)


def vol(p):
    out = sh(f'ffmpeg -i "{p}" -af volumedetect -f null - 2>&1 | grep mean_volume')
    m = re.search(r"mean_volume: (-?[\d.]+) dB", out)
    return float(m.group(1)) if m else 0.0


from opencc import OpenCC
_cc = OpenCC("t2s")


def norm(s):
    return re.sub(r"[^\u4e00-\u9fa5]", "", _cc.convert(s or ""))


def asr(p):
    sh(f'rm -rf /tmp/asrx && mkdir -p /tmp/asrx && ffmpeg -y -i "{p}" -vn -ac 1 -ar 16000 /tmp/asrx/a.wav -loglevel error')
    sh('whisper /tmp/asrx/a.wav --language Chinese --model small --output_format txt --output_dir /tmp/asrx >/dev/null 2>&1')
    return norm(open("/tmp/asrx/a.txt", encoding="utf-8").read()) if os.path.exists("/tmp/asrx/a.txt") else ""


def motion(p):
    out = sh(f'python3 scripts/motion_check.py "{p}"')
    m = re.search(r"动作强度\s*([\d.]+)", out)
    return out, (float(m.group(1)) if m else None)


rows = []
for slug in sys.argv[1:]:
    d = os.path.join(ROOT, "content/output", slug)
    video = os.path.join(d, "final.mp4")
    spec = json.load(open(os.path.join(ROOT, f"content/{slug}.json"), encoding="utf-8"))
    lines = [norm(l["line"]) for l in spec["take"]["lines"]]
    expect = "".join(lines)
    got = asr(video)
    hit = sum(1 for ln in lines if ln in got)
    mo_out, mo = motion(video)
    av = sh(f'python3 scripts/check_av_len.py "{d}"')
    av_tail = [l for l in av.splitlines() if l.strip()][-1] if av else ""
    rows.append({
        "slug": slug,
        "file": video,
        "dur": round(dur(video), 2),
        "size": f"{os.path.getsize(video)//1024//1024}MB",
        "vol": vol(video),
        "motion": mo,
        "asr_hit": f"{hit}/{len(lines)}",
        "asr": got[:80],
        "expect": expect,
        "av": av_tail,
    })
    print(json.dumps(rows[-1], ensure_ascii=False), flush=True)

json.dump(rows, open(os.path.join(ROOT, "lab/2026-11-30-model-compare/qc.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
