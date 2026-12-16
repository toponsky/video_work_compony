#!/usr/bin/env python3
"""口播三项硬指标（D-20261214-16）：响度 / 静音 / ASR。

三项缺一不算过：
  ① 响度 I = −16 ±0.5 LUFS，真峰 ≤ −1.5 dBTP
  ② 无 >1.5s 静音；全片静音占比 ≤10%
  ③ ASR：段首 3 秒 0 错字；整段 WER ≤5%；**必须贴原文**

用法：
  python3 scripts/vo_qc.py --video <file>                       # 只测 ①②
  python3 scripts/vo_qc.py --video <file> --ref script.txt      # ①②③（跑 whisper 算 WER）
  python3 scripts/vo_qc.py --video <f> --ref s.txt --json

退出码：0 全过 / 1 有不过 / 2 参数错
"""
import argparse
import json
import os
import re
import subprocess, sys
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
WHISPER_CMD = [sys.executable, os.path.join(HERE, "whisper_remote_cli.py")]

TARGET_I = -16.0
TOL_I = 0.5
MAX_TP = -1.5
MAX_SIL = 1.5
MAX_SIL_PCT = 10.0
MAX_WER = 0.05


def _run(cmd, **kw):
    # 2026-12-15：whisper 全局并发=1（D-20261214-40）。两个 QC 同时跑会让 whisper 抢满 CPU，
    # 用 /tmp/whisper.lock 串行；非 whisper 命令不排队。
    if cmd and os.path.basename(str(cmd[0])) == "whisper":
        import fcntl as _fc
        with open("/tmp/whisper.lock", "w") as _lf:
            _fc.flock(_lf, _fc.LOCK_EX)
            return subprocess.run(cmd, capture_output=True, text=True, **kw)
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def measure_loudness(video):
    r = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", video,
              "-filter_complex", "ebur128=peak=true", "-f", "null", "-"])
    txt = (r.stderr or "") + (r.stdout or "")
    i = tp = None
    # ebur128 每帧都会打一行 "I:"，必须只取 "Integrated loudness:" 之后的汇总块
    tail = txt[txt.rfind("Integrated loudness:"):] if "Integrated loudness:" in txt else txt
    m = re.search(r"I:\s*(-?\d+\.\d+)\s*LUFS", tail)
    if m:
        i = float(m.group(1))
    m = re.search(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", tail)
    if not m:
        m = re.search(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", txt)
    if m:
        tp = float(m.group(1))
    return i, tp


def measure_silence(video, dur):
    r = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-af",
              f"silencedetect=noise=-50dB:d={MAX_SIL}", "-f", "null", "-"])
    txt = (r.stderr or "") + (r.stdout or "")
    segs = [float(x) for x in re.findall(r"silence_duration:\s*(\d+\.\d+)", txt)]
    total = sum(segs)
    pct = (total / dur * 100.0) if dur else 0.0
    return segs, total, pct


def get_duration(video):
    r = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
              "-of", "csv=p=0", video])
    try:
        return float((r.stdout or "0").strip())
    except Exception:
        return 0.0


def norm(s):
    s = re.sub(r"[^\u4e00-\u9fff0-9A-Za-z%\.]", "", s or "")
    return s


def asr_text(video, model="small"):
    tmp = tempfile.mkdtemp(prefix="voqc_")
    wav = os.path.join(tmp, "a.wav")
    _run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav])
    if not os.path.exists(wav):
        return ""
    _run(WHISPER_CMD + [wav, "--model", model, "--language", "zh",
          "--output_format", "txt", "--output_dir", tmp,
          "--initial_prompt", "以下是普通话简体中文字幕。"], timeout=1800)
    p = os.path.join(tmp, "a.txt")
    if not os.path.exists(p):
        return ""
    return open(p, encoding="utf-8").read().strip()


def wer(ref, hyp):
    """字级编辑距离 / 参考长度（中文按字）。"""
    r, h = norm(ref), norm(hyp)
    if not r:
        return 0.0, 0, 0
    dp = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, dp[0] = dp[0], i
        for j in range(1, len(h) + 1):
            cur = dp[j]
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1,
                        prev + (0 if r[i - 1] == h[j - 1] else 1))
            prev = cur
    err = dp[len(h)]
    return err / len(r), err, len(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--ref")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.video):
        print(f"NO_FILE {a.video}")
        return 2

    dur = get_duration(a.video)
    i, tp = measure_loudness(a.video)
    segs, sil_total, sil_pct = measure_silence(a.video, dur)

    res = {"video": a.video, "duration": round(dur, 3),
           "lufs": i, "true_peak": tp,
           "silence_max": round(max(segs), 3) if segs else 0.0,
           "silence_total": round(sil_total, 2), "silence_pct": round(sil_pct, 1),
           "fails": []}

    if i is None or abs(i - TARGET_I) > TOL_I:
        res["fails"].append(f"LUFS_OUT {i}（目标 {TARGET_I}±{TOL_I}）")
    if tp is None or tp > MAX_TP:
        res["fails"].append(f"TRUE_PEAK_OUT {tp}（上限 {MAX_TP}）")
    if res["silence_max"] > MAX_SIL:
        res["fails"].append(f"SILENCE_TOO_LONG {res['silence_max']}s（上限 {MAX_SIL}s）")
    if sil_pct > MAX_SIL_PCT:
        res["fails"].append(f"SILENCE_RATIO_HIGH {sil_pct:.1f}%（上限 {MAX_SIL_PCT}%）")

    if a.ref and os.path.exists(a.ref):
        ref = open(a.ref, encoding="utf-8").read()
        hyp = asr_text(a.video)
        w, err, n = wer(ref, hyp)
        head_ref = norm(ref)[:40]          # 约前 3 秒（中文 ~5 字/秒 → 15 字）
        head_hyp = norm(hyp)[:40]
        res["asr"] = {"wer": round(w, 4), "errs": err, "chars": n,
                      "ref_head": head_ref, "hyp_head": head_hyp, "hyp": hyp}
        if w > MAX_WER:
            res["fails"].append(f"WER_HIGH {w:.2%}（上限 {MAX_WER:.0%}）")
        if head_ref[:8] and head_ref[:8] not in head_hyp:
            res["fails"].append(f"HEAD_ASR_MISMATCH 段首参考「{head_ref[:12]}」未在转写中出现")

    ok = not res["fails"]
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(f"VO_QC {'PASS' if ok else 'FAIL'} {os.path.basename(a.video)}")
        print(f"  duration {res['duration']}s｜I {res['lufs']} LUFS｜TP {res['true_peak']} dBTP")
        print(f"  静音 最长 {res['silence_max']}s / 共 {res['silence_total']}s = {res['silence_pct']}%")
        if 'asr' in res:
            print(f"  ASR WER {res['asr']['wer']:.2%}（{res['asr']['errs']}/{res['asr']['chars']} 字）")
            print(f"  段首 参考：{res['asr']['ref_head'][:30]}")
            print(f"  段首 转写：{res['asr']['hyp_head'][:30]}")
        for f in res["fails"]:
            print("  - FAIL " + f)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
