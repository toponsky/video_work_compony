#!/usr/bin/env python3
"""声画时长核对（2026-11-30 新增，规则见 company/10-h3-prompt.md §10）。

逐镜比较「画面镜长」与「驱动音频（vo）时长」，空转占比 >15% 即不合格。
用法：python3 scripts/check_av_len.py content/output/<slug> [--limit 0.15]
返回码 0 = 合格；1 = 空转超限。
"""
import os, subprocess, sys


def dur(path):
    try:
        return float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]
        ).decode().strip())
    except Exception:
        return 0.0


def main():
    if len(sys.argv) < 2:
        sys.exit("用法：python3 scripts/check_av_len.py content/output/<slug> [--limit 0.15]")
    d = sys.argv[1].rstrip("/")
    limit = 0.15
    if "--limit" in sys.argv:
        limit = float(sys.argv[sys.argv.index("--limit") + 1])

    clips_dir, vo_dir = os.path.join(d, "clips"), os.path.join(d, "vo")
    if not os.path.isdir(clips_dir) or not os.path.isdir(vo_dir):
        sys.exit(f"目录不完整：{d}（需要 clips/ 和 vo/）")

    clips = sorted(f for f in os.listdir(clips_dir) if f.endswith(".mp4"))
    vos = sorted(f for f in os.listdir(vo_dir) if f.endswith(".wav"))
    if not clips:
        sys.exit(f"{d}/clips 里没有 mp4")

    print(f"{os.path.basename(d)}  空转阈值 {limit:.0%}\n")
    print(f"{'镜':<4}{'镜长':>7}{'台词':>7}{'空转':>7}{'占比':>7}")
    bad, total_c, total_v = [], 0.0, 0.0
    for i, c in enumerate(clips, 1):
        cd = dur(os.path.join(clips_dir, c))
        v = vos[i - 1] if i - 1 < len(vos) else None
        vd = dur(os.path.join(vo_dir, v)) if v else 0.0
        dead = cd - vd
        ratio = dead / cd if cd else 1.0
        total_c += cd
        total_v += vd
        flag = "  <-- 超限" if ratio > limit else ""
        print(f"s{i:<3}{cd:>7.2f}{vd:>7.2f}{dead:>7.2f}{ratio:>7.0%}{flag}")
        if ratio > limit:
            bad.append(f"s{i} {ratio:.0%}")
    ratio = (total_c - total_v) / total_c if total_c else 1.0
    print(f"\n合计 镜长 {total_c:.2f}s 台词 {total_v:.2f}s 空转 {total_c - total_v:.2f}s ({ratio:.0%})")
    if bad or ratio > limit:
        print("FAIL：空转超限 " + ("、".join(bad) if bad else f"全片 {ratio:.0%}"))
        sys.exit(1)
    print("PASS")


if __name__ == "__main__":
    main()
