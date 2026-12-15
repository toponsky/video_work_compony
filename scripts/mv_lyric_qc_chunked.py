#!/usr/bin/env python3
"""MV 歌词闸 · 分片版（2026-12-11 立，替代 whisper 整条长音频死循环）

问题：90s 母带直接喂 whisper（medium/small）会 20–40 分钟无输出，判据跑不出来。
做法：把整条歌切成 N 块（默认 12 块 × 7.5s 或 10s），逐块 whisper + 单块超时 120s，
      再按顺序拼转写，逐句与歌词比相似度 —— **判据不变**（过关率 ≥70%、hook ≥0.80）。

用法：
  python3 scripts/mv_lyric_qc_chunked.py --song <wav> --lyrics <song.json> --out <qc.json> \
      [--chunk 10] [--model small] [--chunk-timeout 120]

退出码：0 PASS / 1 FAIL / 2 无法判
"""
import argparse, json, os, re, subprocess, sys, tempfile, time

LINE_MIN = 0.55
HOOK_MIN = 0.80
PASS_RATE = 0.70


_CC = None


def to_simplified(s):
    """繁体 → 简体（whisper 常出繁体，不转会把自己判死：12-11 实测 0.06 相似度）"""
    global _CC
    if _CC is None:
        try:
            from opencc import OpenCC
            _CC = OpenCC("t2s")
        except Exception:
            _CC = False
    if _CC:
        return _CC.convert(s or "")
    return s or ""


def norm(s):
    return re.sub(r"[^\u4e00-\u9fff0-9a-zA-Z]", "", to_simplified(s))


def sim(a, b):
    import difflib
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def best_sim(line, transcript, slack=1.6):
    """把一句歌词拿去转写里找最相似的窗口（整段比会被长度淹没：10 字对 800 字 → 0.05）"""
    import difflib
    L = norm(line)
    T = norm(transcript)
    if not L or not T:
        return 0.0
    if L in T:
        return 1.0
    n = len(L)
    lo, hi = max(3, int(n / slack)), int(n * slack) + 2
    best = 0.0
    # 先按句切，再按窗口扫，取最大
    for seg in re.split(r"[。！？；,.!?\s]+", T):
        if not seg:
            continue
        if abs(len(seg) - n) <= n * 0.8:
            best = max(best, difflib.SequenceMatcher(None, L, seg).ratio())
    step = max(1, n // 4)
    for size in {lo, n, hi}:
        for i in range(0, max(1, len(T) - size + 1), step):
            w = T[i:i + size]
            r = difflib.SequenceMatcher(None, L, w).ratio()
            if r > best:
                best = r
                if best >= 0.92:
                    return best
    return best


def dur(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).decode().strip())


def transcribe_chunk(wav, model, timeout, outdir, idx):
    """单块转写；超时就返回空串并标记 skip。idx 可为 int 或 'r01' 这样的字符串"""
    name = f"c{idx:02d}" if isinstance(idx, int) else str(idx)
    out = os.path.join(outdir, name)
    cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "whisperq.py"), wav, "--model", model, "--language", "zh",
           "--output_format", "txt", "--output_dir", out,
           "--condition_on_previous_text", "False", "--verbose", "False"]
    t0 = time.time()
    try:
        subprocess.run(cmd, check=True, timeout=timeout,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return "", f"timeout>{timeout}s", round(time.time() - t0, 1)
    except subprocess.CalledProcessError as e:
        return "", f"error:{e.returncode}", round(time.time() - t0, 1)
    txt = os.path.join(out, os.path.splitext(os.path.basename(wav))[0] + ".txt")
    if not os.path.exists(txt):
        return "", "no_txt", round(time.time() - t0, 1)
    return open(txt, encoding="utf-8").read().strip(), "", round(time.time() - t0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--song", required=True)
    ap.add_argument("--lyrics", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--chunk", type=float, default=10.0, help="每块秒数（默认 10s）")
    ap.add_argument("--model", default="small")
    ap.add_argument("--chunk-timeout", type=int, default=120)
    ap.add_argument("--reuse-asr", default="", help="复用已有 qc.json 里的 asr_text，跳过 ASR")
    a = ap.parse_args()

    sp = json.load(open(a.lyrics, encoding="utf-8"))
    lines = sp.get("lines") or []
    hook = sp.get("hook") or ""
    total = dur(a.song)

    if a.reuse_asr and os.path.exists(a.reuse_asr):
        full = json.load(open(a.reuse_asr, encoding="utf-8")).get("asr_text", "")
        print(f"[reuse] asr chars={len(full)}")
    else:
        full = None
    tmp = tempfile.mkdtemp(prefix="qcchunk_")
    chunks = []
    t = 0.0
    i = 0
    while t < total - 0.05:
        i += 1
        d = min(a.chunk, total - t)
        w = os.path.join(tmp, f"c{i:02d}.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-t", f"{d:.2f}",
                        "-i", a.song, "-ac", "1", "-ar", "16000", w], check=True)
        chunks.append((i, t, d, w))
        t += d

    parts, skips = [], []
    for idx, start, d, w in ([] if full else chunks):
        text, err, secs = transcribe_chunk(w, a.model, a.chunk_timeout, tmp, idx)
        if err:
            skips.append({"chunk": idx, "start": round(start, 1), "error": err, "secs": secs})
        if text:
            parts.append(text)

    # 补跑超时/失败的块（只补一次，超时放宽到 2 倍）
    if not full:
        retry = [c for c in chunks if c[0] in {x["chunk"] for x in skips}]
        for idx, start, d, w in retry:
            text, err, secs = transcribe_chunk(w, a.model, a.chunk_timeout * 2, tmp, f"r{idx}")
            if text:
                parts.append(text)
                skips = [x for x in skips if x["chunk"] != idx]
    full = "".join(parts)
    rows = []
    for i, ln in enumerate(lines, 1):
        r = best_sim(ln, full)
        rows.append({"line": i, "text": ln, "sim": round(r, 3), "pass": r >= LINE_MIN})
    passed = sum(1 for r in rows if r["pass"])
    rate = passed / len(rows) if rows else 0.0
    hook_sim = best_sim(hook, full) if hook else None

    verdict = "PASS" if (rate >= PASS_RATE and (hook_sim is None or hook_sim >= HOOK_MIN) and not skips) else "FAIL"
    info = {
        "verdict": verdict,
        "pass_rate": round(rate, 3),
        "hook_sim": None if hook_sim is None else round(hook_sim, 3),
        "lines_passed": passed,
        "lines_total": len(rows),
        "duration": total,
        "chunk_sec": a.chunk,
        "model": a.model,
        "skipped_chunks": skips,
        "asr_text": full[:4000],
        "lines": rows,
        "method": "chunked ASR (condition_on_previous_text=False, per-chunk timeout)",
    }
    json.dump(info, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"chunks={len(chunks)} skipped={len(skips)}")
    print(f"过关率 {rate*100:.1f}% ({passed}/{len(rows)})｜hook {info['hook_sim']}｜VERDICT {verdict}")
    bad = [r for r in rows if not r["pass"]]
    for r in bad[:8]:
        print(f"  ✗ {r['line']:2d} {r['text']}（{r['sim']}）")
    sys.exit(0 if verdict == "PASS" else 1)


if __name__ == "__main__":
    main()
