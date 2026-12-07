#!/usr/bin/env python3
"""day21 候选四版对比：客观项 + 证据镜人工分（由调用方传入）。

用法：python3 scripts/compare_candidates.py --spec <spec> --candidates label=path ...
输出 JSON 到 content/output/<slug>-compare.json，并打印表格。
"""
import argparse, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sh(c):
    r = subprocess.run(c, shell=True, capture_output=True, text=True)
    return (r.stdout or "") + (r.stderr or "")


def dur(p):
    try:
        return float(sh(f'ffprobe -v error -show_entries format=duration -of csv=p=0 {p!r}').strip())
    except Exception:
        return 0.0


def motion(p):
    m = re.search(r"动作强度\s+([0-9.]+)", sh(f"python3 {ROOT}/scripts/motion_check.py {p!r}"))
    return float(m.group(1)) if m else None


def motion_gate(p):
    out = sh(f"python3 {ROOT}/scripts/motion_gate.py {p!r} --json")
    try:
        d = json.loads(out[out.index("{"): out.rindex("}") + 1])
        items = d.get("items") or []
        pcts = [float(x.get("pct")) for x in items if x.get("pct") is not None]
        rate = d.get("rate")
        if rate is None:
            ok = sum(1 for x in pcts if x >= 8.0)
            rate = round(ok / max(1, len(pcts)), 2)
        return {"segments": pcts, "pass_ratio": rate}
    except Exception:
        return {"segments": [], "pass_ratio": None}


def mean_db(p):
    m = re.search(r"mean_volume: (-?[0-9.]+) dB", sh(f"ffmpeg -hide_banner -i {p!r} -af volumedetect -f null -"))
    return float(m.group(1)) if m else None


def qc(p, spec):
    out = sh(f"python3 {ROOT}/scripts/qc_check.py --video {p!r} --spec {spec!r}")
    cov = None
    m = re.search(r"字符覆盖率\s+(\d+)%", out)
    if m:
        cov = int(m.group(1))
    return {"pass": "PASS" in out.splitlines()[-1] if out.splitlines() else False,
            "asr_coverage": cov, "raw_tail": "\n".join(out.strip().splitlines()[-6:])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--candidates", nargs="+", required=True, help="label=path")
    ap.add_argument("--evidence", default="", help="JSON: {label: score0-30}")
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding="utf-8"))
    ev = {}
    if a.evidence:
        ev = json.loads(a.evidence) if a.evidence.strip().startswith("{") else {}
    rows = []
    for item in a.candidates:
        label, path = item.split("=", 1)
        if not os.path.exists(path):
            print("MISSING", label, path)
            continue
        d = dur(path)
        mo = motion(path)
        mg = motion_gate(path)
        db = mean_db(path)
        q = qc(path, a.spec)
        # 客观分（满分 70）：动作 35 + 时长 20 + 证据 15（人工分 0-15 由 --evidence 传 0-30 折半）
        s_mo = min((mo or 0) / 8.0, 1.0) * 35
        s_d = max(0, 1 - abs(d - 15.0) / 6) * 20
        s_ev = float(ev.get(label, 0)) / 2.0
        s_qc = 10 if q["pass"] else 0
        total = round(s_mo + s_d + s_ev + s_qc, 1)
        rows.append({"label": label, "file": os.path.relpath(path, ROOT),
                     "dur": round(d, 2), "motion": mo, "motion_gate": mg, "mean_db": db,
                     "asr_coverage": q["asr_coverage"], "qc_pass": q["pass"],
                     "evidence": ev.get(label, None),
                     "score": {"motion": round(s_mo, 1), "dur": round(s_d, 1),
                               "evidence": s_ev, "qc": s_qc, "total": total},
                     "qc_tail": q["raw_tail"]})
    rows.sort(key=lambda x: -x["score"]["total"])
    print(f"{'label':<10}{'total':>7}{'motion':>8}{'gate':>6}{'dur':>6}{'dB':>7}{'ASR':>6}{'ev':>5}")
    for r in rows:
        print(f"{r['label']:<10}{r['score']['total']:>7}{str(r['motion']):>8}"
              f"{str(r['motion_gate']['pass_ratio']):>6}{r['dur']:>6}{str(r['mean_db']):>7}"
              f"{str(r['asr_coverage']):>6}{str(r['evidence']):>5}")
    out = {"slug": spec["slug"], "rows": rows, "best": rows[0]["label"] if rows else None}
    p = os.path.join(ROOT, "content", "output", f"{spec['slug']}-compare.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("written", p)


if __name__ == "__main__":
    main()
