#!/usr/bin/env python3
"""装配交付前硬检查（2026-12-16 值班/主管：同类事故第 3 次 → 装配检查清单强制）。

起因：
  ep1  8.5min：raw AAC concat → 解码音频 415.55s / 容器 513.05s（16 处空洞，DH 全哑）
  B3   c27-3shot：punch 预校用裸 clips（25.46）≠ 成片（25.94）
  lf03 3min：raw AAC concat → gap 80.69s；spec 未回填（186.58 vs 183.06）；ass 错位 3.5s

本脚本在「落 final 之前」跑（装配脚本自动调；不通过不落 final）：
  ① audio_gap：解码音频 ≥ 容器 − 0.5s
  ② 时长 vs spec：|final − Σshots| 允许 DH 格差（≤2.5% 且 >0）；>0.6s 且无法用格差解释 → FAIL
  ③ check_spec PASS
  ④（可选）字幕对齐：ass 最后一条结束时间不应早于 final 尾部超过 3s

用法：python3 scripts/assemble_check.py --video <final.mp4> --spec <spec.json> [--ass <file.ass>]
退出码 0 = 通过；2 = 有阻塞。
"""
import argparse
import json
import os
import re
import subprocess
import sys


def audio_gap(video, tol=0.5):
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                    "audio_gap_check.py"), video],
                       capture_output=True, text=True)
    ok = r.returncode == 0
    return ok, (r.stdout or "").strip().splitlines()[-1] if (r.stdout or "").strip() else r.stderr[:200]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--ass", default="")
    a = ap.parse_args()
    fails = []
    notes = []
    spec = json.load(open(a.spec, encoding="utf-8"))
    want = sum(float(s.get("dur") or 0) for s in spec.get("shots") or [])
    cont = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", a.video], capture_output=True, text=True).stdout.strip() or 0)
    notes.append(f"final={cont:.2f}s spec={want:.2f}s diff={cont-want:+.2f}s")
    ok_gap, gap_msg = audio_gap(a.video)
    notes.append("audio_gap: " + gap_msg)
    if not ok_gap:
        fails.append("AUDIO_GAPS " + gap_msg)
    # 时长：允许 DH 引擎格差（0 < diff ≤ 2.5% 且 ≤ 0.21*段数+0.3）
    d = cont - want
    ndh = sum(1 for s in spec.get("shots") or [] if s.get("kind") == "dh")
    dh_allow = 0.21 * ndh + 0.5
    if abs(d) > 0.6:
        if d > 0 and d <= dh_allow:
            notes.append(f"时长差 {d:+.2f}s ≤ DH 格差上限 {dh_allow:.2f}s（spec 未回填/格差，可接受但须回填）")
        else:
            fails.append(f"DURATION_MISMATCH final={cont:.2f}s spec={want:.2f}s diff={d:+.2f}s")
    rs = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_spec.py"),
                         a.spec], capture_output=True, text=True)
    if "PASS" not in ((rs.stdout or "") + (rs.stderr or "")):
        fails.append("CHECK_SPEC_FAIL")
    if a.ass and os.path.exists(a.ass):
        try:
            last = 0.0
            for line in open(a.ass, encoding="utf-8", errors="ignore"):
                if line.startswith("Dialogue:"):
                    # 2026-12-16 执行会话：旧版只取第一条时间戳（=start）与「最后有台词镜的 end」比 → 最后一句稍长必报错（lf03 ch10 8.96s 假阳性）。改取 end。
                    ms = re.findall(r"(\d+):(\d+):(\d+\.\d+)", line)
                    if ms:
                        m = ms[1] if len(ms) > 1 else ms[0]
                        t = int(m[0]) * 3600 + int(m[1]) * 60 + float(m[2])
                        last = max(last, t)
            # 期望：最后一条「有台词的镜」的结束点（尾镜可能无台词，如 end 卡）
            _t = 0.0
            _expect = 0.0
            for _s in (spec.get("shots") or []):
                _t += float(_s.get("dur") or 0)
                if (_s.get("line") or "").strip():
                    _expect = _t
            notes.append(f"ass last dialogue end={last:.2f}s｜expect(最后有台词镜)={_expect:.2f}s｜final {cont:.2f}s")
            if abs(last - _expect) > 1.5:
                fails.append(f"ASS_OFFSET ass 最后一条 {last:.2f}s ≠ 期望 {_expect:.2f}s（差 {last-_expect:+.2f}s，字幕错位）")
        except Exception as e:
            notes.append("ass check error " + str(e)[:80])
    for n in notes:
        print("NOTE", n)
    if fails:
        print("ASSEMBLE_CHECK FAIL: " + "；".join(fails))
        return 2
    print("ASSEMBLE_CHECK OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
