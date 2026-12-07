#!/usr/bin/env python3
"""《潮汐站》这类长片的成片质检（16:9、无台词、逐镜拼接）。

和 qc_check.py 的区别：qc_check.py 是给竖屏短视频 + 台词 spec 用的
（分辨率白名单 1080x1920/864x1536/640x1152、8–60 秒、ASR 比对台词），
用在长片上必然误判，所以长片走这一支。

用法：python3 scripts/qc_check_film.py --video projects/tide-atlas/render/tide_atlas_v1.mp4 \
        --clips-dir projects/tide-atlas/render --shots 52 --expect-dur 462
"""
import argparse, json, os, re, subprocess, sys

def sh(c):
    return subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()

def probe_dur(p):
    try:
        return float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{p}"') or 0)
    except ValueError:
        return 0.0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--clips-dir", default=None, help="逐镜目录，用于核对镜数与总时长")
    ap.add_argument("--shots", type=int, default=52)
    ap.add_argument("--expect-dur", type=float, default=None, help="期望总时长（秒），默认从分镜表算")
    ap.add_argument("--lufs", type=float, default=-16.0)
    ap.add_argument("--lufs-tol", type=float, default=1.0)
    ap.add_argument("--tp-max", type=float, default=-1.0)
    ap.add_argument("--video-log", default=None, help="写一版 markdown 报告")
    a = ap.parse_args()

    fails, info = [], {}
    dur = probe_dur(a.video)
    size = sh(f'ffprobe -v error -show_entries format=size -of csv=p=0 "{a.video}"')
    vstream = sh(f'ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,codec_name -of csv=p=0 "{a.video}"')
    astream = sh(f'ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels -of csv=p=0 "{a.video}"')
    info.update(dur=round(dur, 2), size_mb=round(int(size or 0) / 1048576, 1), video=vstream, audio=astream)

    if not (400 <= dur <= 520):
        fails.append(f"时长异常 {dur:.1f}s")
    if "1344,768" not in vstream or "h264" not in vstream:
        fails.append(f"分辨率/编码异常 {vstream}")
    if not astream.startswith("aac"):
        fails.append("无音轨或编码非 aac")

    # 响度
    out = subprocess.run(
        ["ffmpeg", "-nostats", "-i", a.video, "-af", "loudnorm=print_format=summary", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    li = re.search(r"Input Integrated:\s+(-?[\d.]+) LUFS", out)
    tp = re.search(r"Input True Peak:\s+(-?[\d.]+) dBTP", out)
    if li and tp:
        lufs, tpk = float(li.group(1)), float(tp.group(1))
        info.update(lufs=lufs, true_peak=tpk)
        if abs(lufs - a.lufs) > a.lufs_tol:
            fails.append(f"响度偏离 {lufs} LUFS（目标 {a.lufs}±{a.lufs_tol}）")
        if tpk > a.tp_max:
            fails.append(f"真峰值过高 {tpk} dBTP（上限 {a.tp_max}）")
    else:
        fails.append("响度测量失败")

    # 黑帧
    black = sh(f'ffmpeg -i "{a.video}" -vf blackdetect=d=0.3:pix_th=0.10 -f null - 2>&1 | grep -c black_start')
    info["black_starts"] = int(black or 0)
    if int(black or 0) > 0:
        fails.append(f"检测到 {black} 处黑帧")

    # 解码完整性
    err = sh(f'ffmpeg -v error -i "{a.video}" -f null - 2>&1 | head -5')
    info["decode_errors"] = err[:200] if err else ""
    if err:
        fails.append("解码有报错")

    # 逐镜核对：镜数、每镜时长、总时长一致性
    if a.clips_dir:
        clips = sorted(f for f in os.listdir(a.clips_dir) if re.fullmatch(r"s\d{3}\.mp4", f))
        info["clips_found"] = len(clips)
        if len(clips) != a.shots:
            fails.append(f"镜头数 {len(clips)} ≠ {a.shots}")
        clip_sum, shorts = 0.0, []
        for f in clips:
            d = probe_dur(os.path.join(a.clips_dir, f))
            clip_sum += d
            if d < 3:
                shorts.append(f)
        info["clips_total_s"] = round(clip_sum, 2)
        if shorts:
            fails.append(f"疑似坏镜（<3s）：{','.join(shorts[:5])}")
        if a.expect_dur is None:
            a.expect_dur = clip_sum
        if abs(dur - clip_sum) > 1.0:
            fails.append(f"成片时长 {dur:.2f}s 与逐镜合计 {clip_sum:.2f}s 不一致")

    print(json.dumps(info, ensure_ascii=False, indent=1))
    print("---")
    if fails:
        print("FAIL:", "；".join(fails))
    else:
        print("PASS")
    if a.video_log:
        with open(a.video_log, "w", encoding="utf-8") as f:
            f.write(json.dumps({"result": "FAIL" if fails else "PASS", **info,
                                "fails": fails}, ensure_ascii=False, indent=1))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
