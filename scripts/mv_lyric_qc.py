#!/usr/bin/env python3
"""MV 歌词可听度硬闸（2026-12-04 立，按 Owner「严格审查，不行就重做」）。

做法：whisper(medium) 转写 → 转简体 → 与歌词逐句模糊比对。
用途：判 ACE-Step 出的歌「唱清楚没有」，不靠耳朵感觉。

用法：
  python3 scripts/mv_lyric_qc.py --song projects/<p>/song-v3.wav \
      --lyrics projects/<p>/song-v3.json --out projects/<p>/qc-lyrics-v3.json

判据（写死在脚本里，不看心情）：
  · 每句相似度 ≥ LINE_MIN 记「过关」
  · 副歌 hook 相似度 ≥ HOOK_MIN（hook 短，必须近乎对齐）
  · 全曲过关率 ≥ PASS_RATE
  三条同时满足才算 PASS，否则 exit 1。
"""
import argparse, difflib, json, os, re, subprocess, sys, tempfile

LINE_MIN = 0.55
HOOK_MIN = 0.80
PASS_RATE = 0.70

PUNCT = "，。！？；：、,.!?;:\"'“”‘’（）()【】[]…—- \n\t"


def norm(s, conv):
    s = conv.convert(s or "")
    s = re.sub(r"\[[^\]]+\]", "", s)
    return "".join(ch for ch in s if ch not in PUNCT)


def asr(song, model="medium"):
    tmp = tempfile.mkdtemp(prefix="mvqc_")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "whisperq.py"), "--model", model, "--language", "zh",
                    "--output_format", "json", "--output_dir", tmp, song],
                   check=True, capture_output=True, text=True, timeout=1800)
    base = os.path.splitext(os.path.basename(song))[0] + ".json"
    d = json.load(open(os.path.join(tmp, base), encoding="utf-8"))
    return [seg.get("text", "").strip() for seg in d.get("segments", []) if seg.get("text")]


def asr_ts(song, model="medium"):
    """返回 [(start, end, text), ...]"""
    tmp = tempfile.mkdtemp(prefix="mvqc_")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "whisperq.py"), "--model", model, "--language", "zh",
                    "--output_format", "json", "--output_dir", tmp, song],
                   check=True, capture_output=True, text=True, timeout=1800)
    base = os.path.splitext(os.path.basename(song))[0] + ".json"
    d = json.load(open(os.path.join(tmp, base), encoding="utf-8"))
    return [(float(s["start"]), float(s["end"]), s.get("text", "").strip()) for s in d.get("segments", [])]


def parse_lyrics(lyrics_text):
    """返回 [(section, line), ...]，section 为 verse/chorus/outro。"""
    out, cur = [], "verse"
    for raw in lyrics_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.match(r"\[(\w+)\]", line)
        if m:
            cur = m.group(1)
            line = line[m.end():].strip()
            if not line:
                continue
        out.append((cur, line))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--song", required=True)
    ap.add_argument("--lyrics", required=True, help="song.json（含 lyrics/hook）或纯文本歌词")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="medium")
    a = ap.parse_args()

    from opencc import OpenCC
    conv = OpenCC("t2s")

    if a.lyrics.endswith(".json"):
        meta = json.load(open(a.lyrics, encoding="utf-8"))
        # 2026-12-11 修：歌稿有两种字段写法（lyrics / lines），只认 lyrics 会把「用 lines 的文件」解析成 0 行 → 假 FAIL
        lyrics_text = meta.get("lyrics") or meta.get("lines") or ""
        if isinstance(lyrics_text, list):
            lyrics_text = "\n".join(str(x) for x in lyrics_text)
        hook = meta.get("hook") or ""
    else:
        lyrics_text, hook = open(a.lyrics, encoding="utf-8").read(), ""

    lines = parse_lyrics(lyrics_text)
    segs_raw = asr_ts(a.song, a.model)
    segs = [norm(t, conv) for _s, _e, t in segs_raw]
    joined = "".join(segs)

    rows, ok = [], 0
    for section, raw in lines:
        want = norm(raw, conv)
        # 2026-12-04 修订：先做子串命中，再做「同长度滑动窗口」比对。
        # 原因：ASR 常把两行并成一段，直接拿整段比会把对的句子也判低（v7 hook 就吃了这个亏）。
        cand = list(segs) + [segs[i] + segs[i + 1] for i in range(len(segs) - 1)]
        best, best_s, best_i = 0.0, "", -1
        L = len(want)
        for i, c in enumerate(cand):
            if want and want in c:
                best, best_s, best_i = 1.0, want, i
                break
            for w in (max(1, L - 2), L, L + 2):
                for st in range(0, max(1, len(c) - w + 1)):
                    win = c[st:st + w]
                    r = difflib.SequenceMatcher(None, want, win).ratio()
                    if r > best:
                        best, best_s, best_i = r, win, i
            if best >= 0.97:
                break
        thr = HOOK_MIN if (hook and norm(hook, conv) in want) else LINE_MIN
        passed = best >= thr
        ok += passed
        rows.append({"section": section, "line": raw, "want": want, "heard": best_s,
                     "ratio": round(best, 3), "thr": thr, "pass": passed})

    # 填词覆盖检查（2026-12-04 加）：ACE 会把没词的地方唱成 "oh oh oh"。
    # 出现 ≥5 秒的纯填充段，或最后一个「有词段」结束早于总长 85%，判 FAIL。
    import re as _re
    filler_re = _re.compile(r"^[\s\doh嗯啊啦呀哦嘿哈~～.，,]*$", _re.I)
    dur_total = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", a.song],
        capture_output=True, text=True).stdout.strip())
    long_filler = [(s, e, t) for s, e, t in segs_raw if (e - s) >= 5.0 and filler_re.match(t or "")]
    last_word = max([e for _s, e, t in segs_raw if not filler_re.match(t or "")] or [0])
    coverage_ok = (not long_filler) and last_word >= dur_total * 0.85
    coverage_note = (f"纯填充段 {len(long_filler)} 个；最后有词到 {last_word:.1f}s / 总长 {dur_total:.1f}s")

    rate = ok / max(1, len(rows))
    hook_rows = [r for r in rows if hook and norm(hook, conv) in r["want"]]
    hook_pass = all(r["pass"] for r in hook_rows) if hook_rows else None
    verdict = bool(rate >= PASS_RATE and (hook_pass is not False) and coverage_ok)

    report = {"song": a.song, "model": a.model, "hook": hook,
              "lines": rows, "pass_rate": round(rate, 3),
              "line_min": LINE_MIN, "hook_min": HOOK_MIN, "pass_rate_min": PASS_RATE,
              "hook_pass": hook_pass, "coverage_ok": coverage_ok, "coverage": coverage_note,
              "verdict": "PASS" if verdict else "FAIL"}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(report, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    for r in rows:
        mark = "✓" if r["pass"] else "✗"
        print(f'{mark} [{r["section"]}] {r["line"]}  ({r["ratio"]:.2f} < {r["thr"]})  ASR:{r["heard"]}')
    print(f'\n过关率 {rate*100:.0f}%（阈值 {PASS_RATE*100:.0f}%）｜hook {"通过" if hook_pass else "未过" if hook_pass is not None else "无"}')
    print(f'填词覆盖：{coverage_note} → {"OK" if coverage_ok else "FAIL"}')
    print("VERDICT:", report["verdict"])
    sys.exit(0 if verdict else 1)


if __name__ == "__main__":
    main()
