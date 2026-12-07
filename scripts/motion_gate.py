#!/usr/bin/env python3
"""动作幅度硬闸：每镜首尾帧差异必须 ≥ 阈值，否则判不合格、退回返工。

为什么要有这道闸：
  2026-11-26 16:42 Owner 就说过「人物基本不动、嘴也不动」，之后六天没人把它变成可执行的检查，
  同一种片子继续在出。2026-12-02 Owner 批准把它落成硬性验收。

口径（简单、可复现）：
  取片段时长 15% 与 85% 处的两帧，按「单像素通道最大差 > 30」统计变化像素占比。
  实测参考：静帧+推镜 ≈ 3–6%，真动起来 ≈ 20–40%。

用法：
  python3 scripts/motion_gate.py content/output/manju-ep01/A-motion/clips
  python3 scripts/motion_gate.py <单文件.mp4> --min 8
  python3 scripts/motion_gate.py <目录> --min 8 --min-pass 0.8 --json
退出码：0 全过；1 有不达标
"""
import argparse, json, os, re, subprocess, sys


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def dur(p):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p])
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def frame(p, t, out):
    sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", p, "-frames:v", "1", "-vf", "scale=320:-2", out])
    return os.path.exists(out)


def motion_pct(path):
    d = dur(path)
    if d <= 0.5:
        return 0.0
    a, b = f"/tmp/mg_a_{os.getpid()}.png", f"/tmp/mg_b_{os.getpid()}.png"
    if not (frame(path, d * 0.15, a) and frame(path, d * 0.85, b)):
        return 0.0
    try:
        from PIL import Image
        import numpy as np
        x = np.asarray(Image.open(a).convert("RGB"), dtype=np.float32)
        y = np.asarray(Image.open(b).convert("RGB"), dtype=np.float32)
        return float((np.abs(x - y).max(axis=2) > 30).mean() * 100)
    except Exception:
        return 0.0
    finally:
        for f in (a, b):
            try: os.unlink(f)
            except Exception: pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--min", type=float, default=8.0, help="单镜最低动作幅度 %%（默认 8）")
    ap.add_argument("--min-pass", type=float, default=0.8, help="达标镜数占比下限（默认 0.8）")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if os.path.isdir(a.target):
        files = sorted(os.path.join(a.target, f) for f in os.listdir(a.target)
                       if f.lower().endswith((".mp4", ".mov")))
    else:
        files = [a.target]
    if not files:
        sys.exit(f"没有可检查的视频：{a.target}")

    rows = []
    for f in files:
        rows.append({"file": os.path.basename(f), "pct": round(motion_pct(f), 1)})
    passed = [r for r in rows if r["pct"] >= a.min]
    rate = len(passed) / len(rows)

    if a.json:
        print(json.dumps({"min": a.min, "min_pass": a.min_pass, "rate": round(rate, 3),
                          "items": rows}, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(f"  {'PASS' if r['pct'] >= a.min else 'FAIL'}  {r['file']:<12} {r['pct']:>5.1f}%")
        print(f"\n达标 {len(passed)}/{len(rows)} = {rate*100:.0f}%（门槛 {a.min}%，需 ≥{a.min_pass*100:.0f}%）")
    sys.exit(0 if rate >= a.min_pass else 1)


if __name__ == "__main__":
    main()
