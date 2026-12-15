#!/usr/bin/env python3
"""G5 前「先冻结、再签核」检查（2026-12-15 值班/主管：1 小时 3 个 sha → 产品部连签 3 次）。

用法：python3 scripts/pre_g5.py --slug 20261215-longform-01 [--freeze-min 10] [--frames 350,459]

检查（全过才建议签）：
  ① final 存在；**sha 与 qc_assembly.final.sha 一致**（签的是当前版）
  ② final mtime 已静置 ≥ freeze-min 分钟（**冻结**；未静置 = 还会变）
  ③ vo_qc PASS（−16±0.5 LUFS / TP≤−1.5 / 静音闸）
  ④ G0 签核戳 ≥ 最新 stills mtime（stills/.feet-checked）
  ⑤ 抽帧图（默认 350/459s）导出到 /tmp/pre_g5_<slug>_<t>.png 供人眼看
  ⑥ gate_align --slug：列出当前 FAIL（G5 前通常只剩 QC_UNSIGNED）
退出码：0 可签；1 有阻塞。
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--freeze-min", type=int, default=10, dest="freeze_min")
    ap.add_argument("--frames", default="350,459")
    a = ap.parse_args()
    out = os.path.join(ROOT, "content", "output", a.slug)
    final = os.path.join(out, "final.mp4")
    qc = os.path.join(out, "qc.json")
    probs = []
    if not os.path.exists(final):
        print("FAIL no final"); return 1
    sha = hashlib.sha256(open(final, "rb").read()).hexdigest()[:12]
    age_min = (time.time() - os.path.getmtime(final)) / 60
    print(f"final sha={sha} age={age_min:.1f}min size={os.path.getsize(final)}")
    if age_min < a.freeze_min:
        probs.append(f"final 未冻结（{age_min:.1f} < {a.freeze_min} min）")
    try:
        q = json.load(open(qc, encoding="utf-8"))
    except Exception as e:
        print("FAIL qc.json 读不到", e); return 1
    _fin = ((q.get("qc_assembly") or {}).get("final") or {})
    qsha = _fin.get("sha") or _fin.get("sha256") or ""
    if qsha and not str(qsha).startswith(sha):
        probs.append(f"qc_assembly.sha={str(qsha)[:12]} ≠ final sha={sha}")
    if q.get("fails"):
        probs.append(f"qc.fails={q['fails']}")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "vo_qc.py"), "--video", final],
                       capture_output=True, text=True)
    vq = (r.stdout or "") + (r.stderr or "")
    line = next((l for l in vq.splitlines() if "LUFS" in l), vq.splitlines()[0] if vq else "")
    print("vo_qc:", line.strip()[:120])
    if "VO_QC PASS" not in vq:
        probs.append("vo_qc FAIL")
    fc = os.path.join(out, "stills", ".feet-checked")
    stills = [os.path.join(out, "stills", f) for f in os.listdir(os.path.join(out, "stills"))
              if f.endswith(".png")] if os.path.isdir(os.path.join(out, "stills")) else []
    if fc and os.path.exists(fc):
        txt = open(fc, encoding="utf-8").read()
        st = ""
        for l in txt.splitlines():
            if l.startswith("signed_at="):
                st = l.split("=", 1)[1].strip()
        newest = max(os.path.getmtime(p) for p in stills) if stills else 0
        try:
            import datetime
            stt = time.mktime(datetime.datetime.fromisoformat(st).timetuple())
        except Exception:
            stt = 0
        print(f"G0 signed_at={st} stills_newest={time.strftime('%H:%M:%S', time.localtime(newest))}")
        if stt and stt < newest - 2:
            probs.append("G0 戳早于最新 stills（stills 改过没重签）")
    else:
        probs.append("无 G0 签核（stills/.feet-checked 缺）")
    for t in [x for x in a.frames.split(",") if x.strip()]:
        p = f"/tmp/pre_g5_{a.slug}_{t}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", final, "-ss", str(t), "-frames:v", "1", p])
        print("frame:", p, "exists" if os.path.exists(p) else "MISSING")
    ga = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "gate_align.py"), "--slug", a.slug],
                        capture_output=True, text=True)
    ga_out = (ga.stdout or "") + (ga.stderr or "")
    for l in ga_out.splitlines()[-3:]:
        print("gate_align:", l.strip()[:140])
    if "QC_UNSIGNED" not in ga_out and ga.returncode != 0:
        probs.append("gate_align 仍有非签核类 FAIL")
    print("PRE_G5", "OK（可签）" if not probs else "BLOCK: " + "；".join(probs))
    return 0 if not probs else 1


if __name__ == "__main__":
    sys.exit(main())
