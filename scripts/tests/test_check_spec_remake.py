#!/usr/bin/env python3
"""check_spec remake 分支回归（CFO/审查部 2026-12-20 裁）。

覆盖：
  A. 翻拍条1 spec（30×1.42 + remake 块）→ PASS（不再被碎片镜闸拦）
  B. type=remake 但无 remake 块 → FAIL（不得绕过）
  C. news 旧 spec 仍 PASS（news 规则不变）
  D. comedy 30×1.42（无 remake）→ 仍被碎片镜闸拦（不能靠去掉 remake 躲）
  E. 碎片镜边界 25s/8s 不变（25s 均 8.33 → 不拦；25s 均 6.25 → 拦）
  F. h3_prompt 分档：1–2s 短镜 300 字不 FAIL/不 warn；<300 只 warn 不 FAIL
  G. h3_prompt 分档：2–4s 镜 <450 → 硬 FAIL（450 档）
  H. news + remake 块 → FAIL（不认 type=news 绕过）
"""
import copy
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHECK = os.path.join(ROOT, "scripts", "check_spec.py")
REMAKE = os.path.join(ROOT, "content", "2026-12-22", "20261222-remake-01.json")
NEWS = os.path.join(ROOT, "content", "2026-12-11", "20261211-news-naturalisation.json")


def run(spec_path):
    r = subprocess.run([sys.executable, CHECK, spec_path], cwd=ROOT, capture_output=True, text=True, timeout=60)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def write(spec):
    fd, p = tempfile.mkstemp(prefix="cs-test-", suffix=".json")
    os.close(fd)
    json.dump(spec, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return p


def main():
    fails = []
    base = json.load(open(REMAKE, encoding="utf-8"))

    def ok(name, cond, detail=""):
        print(("PASS " if cond else "FAIL ") + name + (" | " + detail if detail and not cond else ""))
        if not cond:
            fails.append(name)

    rc, out = run(REMAKE)
    ok("A 翻拍条1 spec PASS", rc == 0 and "PASS 20261222-remake-01.json" in out, out[-300:])

    s = copy.deepcopy(base); s.pop("remake", None)
    rc, out = run(write(s))
    ok("B remake 无块 FAIL", rc == 1 and ("remake 块缺失" in out), out[-300:])

    if os.path.exists(NEWS):
        rc, out = run(NEWS)
        ok("C news 旧 spec 仍 PASS", rc == 0 and "PASS" in out, out[-200:])
    else:
        print("SKIP C news spec 不在")

    s = copy.deepcopy(base); s.pop("remake", None); s.pop("hook_sec", None); s["type"] = "comedy"
    rc, out = run(write(s))
    ok("D comedy 30×1.42 仍被碎片镜拦", rc == 1 and "碎片镜：" in out, out[-300:])

    # E 碎片镜边界：25s / 8s
    def mk(durs):
        s2 = copy.deepcopy(base)
        s2.pop("remake", None); s2.pop("hook_sec", None); s2["type"] = "comedy"
        s2["slug"] = "cs-test-boundary"
        shots = []
        t = 0.0
        for i, d in enumerate(durs, 1):
            x = copy.deepcopy(base["shots"][min(i - 1, len(base["shots"]) - 1)])
            x.update({"n": i, "start": round(t, 3), "end": round(t + d, 3), "dur": d})
            shots.append(x); t += d
        s2["shots"] = shots
        return s2
    rc1, out1 = run(write(mk([8.33, 8.34, 8.33])))      # 25.0s avg 8.33 → 不拦
    rc2, out2 = run(write(mk([6.25] * 4)))              # 25.0s avg 6.25 → 拦
    ok("E 25s/8.33 不拦", "碎片镜：" not in out1, out1[-200:])
    ok("E 25s/6.25 拦", "碎片镜：" in out2, out2[-200:])

    # F 短镜 300 字不 warn/不 FAIL；<300 只 warn 不 FAIL
    s = copy.deepcopy(base)
    for x in s["shots"]:
        if (x.get("line") or "").strip():
            x["h3_prompt"] = (("<d>" + x["line"][:20] + "</d> ") + "空镜细节" * 80)[:300]
    rc, out = run(write(s))
    ok("F 短镜 300 字不 FAIL/不 warn", rc == 0 and "PASS" in out and "1–2s 短镜建议" not in out, out[-300:])
    s = copy.deepcopy(base)
    for x in s["shots"]:
        if (x.get("line") or "").strip():
            x["h3_prompt"] = (("<d>" + x["line"][:20] + "</d> ") + "空镜细节" * 80)[:200]
    rc, out = run(write(s))
    ok("F 短镜 <300 只 warn 不 FAIL", rc == 0 and "仅告警" in out and "1–2s 短镜建议" in out, out[-400:])

    # G 2–4s 镜 <450 → 硬 FAIL
    s = copy.deepcopy(base)
    x = next(x for x in s["shots"] if (x.get("line") or "").strip())
    x["dur"] = 3.0
    x["h3_prompt"] = (("<d>" + x["line"][:20] + "</d> ") + "空镜细节" * 80)[:400]
    rc, out = run(write(s))
    ok("G 2–4s <450 硬 FAIL", rc == 1 and "硬下限 450" in out, out[-400:])

    # H news + remake 块 → FAIL
    s = copy.deepcopy(base); s["type"] = "news"
    rc, out = run(write(s))
    ok("H news+remake 不得绕过", rc == 1 and "不得用 type=news 绕过" in out, out[-400:])

    print("\n" + ("ALL OK" if not fails else "FAILED: " + ", ".join(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
