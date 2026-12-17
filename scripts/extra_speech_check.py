#!/usr/bin/env python3
"""多余/乱码语音机检（2026-12-17 审查部 P1；ricepot 镜1 2.2s H3 自编语音漏过 0.45 阈值）。

做法：逐镜（spec line）→ 远程 ASR（5090）→ 与台词做 difflib 对齐 →
     **未对上台词的那部分 ASR 字数** 按比例折算成时长（extra_sec）→
     extra_sec > 0.5 且 sim ≥ 0.45 → FAIL「镜内多余语音」；sim<0.45 本来就会在 strict_qc 挂「口播对不上」。
用法：python3 scripts/extra_speech_check.py --slug <slug> [--batch a,b] [--json]
"""
import argparse, difflib, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))


def _norm(t):
    t = re.sub(r"[\s，。；：？！、,.!?:;\-—…\"'“”‘’（）()\[\]\[\]【】%]", "", t or "")
    return re.sub(r"[0-9]+", lambda m: m.group(0), t)


def find_spec(slug):
    for p in glob.glob(os.path.join(ROOT, "content", "*", f"{slug}.json")):
        return p
    return None


def check(slug, thresh=0.5):
    import asr_remote
    sp = find_spec(slug)
    if not sp:
        return {"slug": slug, "error": "spec 未找到"}
    spec = json.load(open(sp, encoding="utf-8"))
    video = os.path.join(ROOT, "content", "output", slug, "final.mp4")
    if not os.path.exists(video):
        return {"slug": slug, "error": "final 未找到"}
    rows, fails = [], []
    t0 = 0.0
    for i, s in enumerate(spec.get("shots") or [], 1):
        ln = (s.get("line") or "").strip()
        d = float(s.get("dur") or 0)
        if not ln or d < 1.0:
            t0 += d
            continue
        try:
            r = asr_remote.transcribe(video, start=t0, dur=max(0.5, d))
            segs = r.get("segments") or []
            txt = "".join((x.get("text") or "") for x in segs)
        except Exception as e:
            rows.append({"shot": i, "error": str(e)[:60]}); t0 += d; continue
        a, b = _norm(ln), _norm(txt)
        sm = difflib.SequenceMatcher(None, a, b)
        sim = sm.ratio()
        matched = sum(bl.size for bl in sm.get_matching_blocks())
        extra_chars = max(0, len(b) - matched)
        extra_sec = round(extra_chars / max(1, len(b)) * d, 2) if b else 0.0
        # 修复：未对上部分占比×镜长（近似"多余语音时长"）
        rec = {"shot": i, "line": ln[:30], "asr": txt[:60], "sim": round(sim, 3),
               "extra_chars": extra_chars, "extra_sec": extra_sec, "dur": round(d, 2)}
        rows.append(rec)
        if sim >= 0.45 and extra_sec > thresh:
            fails.append(f"镜{i} 多余语音 {extra_sec}s（sim={sim:.2f}；ASR 多出 {extra_chars} 字未对上台词）")
        t0 += d
    return {"slug": slug, "spec": os.path.relpath(sp, ROOT), "rows": rows, "fails": fails,
            "verdict": "EXTRA_SPEECH_FAIL" if fails else "OK"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug"); ap.add_argument("--batch", default="")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--thresh", type=float, default=0.5)
    a = ap.parse_args()
    slugs = [a.slug] if a.slug else [x.strip() for x in a.batch.split(",") if x.strip()]
    out = []
    for s in slugs:
        r = check(s, a.thresh)
        out.append(r)
        if not a.json:
            print(f"EXTRA {s}｜{r.get('verdict') or r.get('error')}")
            for f in r.get("fails") or []:
                print("  FAIL", f)
            for row in (r.get("rows") or [])[:12]:
                if "sim" in row and row["sim"] < 0.9:
                    print(f"  shot{row['shot']} sim={row['sim']} extra={row['extra_sec']}s asr={row['asr'][:30]!r}")
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
