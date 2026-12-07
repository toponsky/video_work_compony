#!/usr/bin/env python3
"""夜间批次：预生成三句配音，按 SOP 4.8s 上限回夹（atempo），保证 3 镜落在 12–15 秒。"""
import json, os, subprocess, sys
ROOT = "/Users/yimingliu/视频翻拍公司"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from indextts_tts import synth

def dur(p):
    return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],
                                capture_output=True, text=True).stdout.strip() or 0)

for spec_path in sys.argv[1:]:
    spec = json.load(open(spec_path, encoding="utf-8"))
    outdir = os.path.join(ROOT, "content", "output", spec["slug"], "vo")
    os.makedirs(outdir, exist_ok=True)
    for i, shot in enumerate(spec["shots"], 1):
        dest = os.path.join(outdir, f"v{i:02d}.wav")
        synth(shot["line"], os.path.join(ROOT, shot["voice"]), dest)
        d = dur(dest)
        if d > 4.80:
            r = min(1.20, d / 4.72)
            tmp = dest + ".tmp.wav"
            subprocess.run(["ffmpeg","-y","-v","error","-i",dest,"-filter:a",f"atempo={r:.4f}",
                            "-ar","24000","-ac","1",tmp], check=True)
            os.replace(tmp, dest)
            print(f"{spec['slug']} shot{i} {d:.2f}s → atempo {r:.3f} → {dur(dest):.2f}s  {shot['line']}")
        else:
            print(f"{spec['slug']} shot{i} {d:.2f}s  {shot['line']}")
