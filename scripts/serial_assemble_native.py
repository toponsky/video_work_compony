#!/usr/bin/env python3
"""60 秒连载拼接（原生出声版）：四段 H3 片段已带台词音轨 → 拼接 → 超分 1080 → ASR 对齐字幕 → 烧字幕。

与 serial_assemble.py 的区别：不依赖 TTS 的 vo{i}_{k}.wav（那条线是配音版），
字幕时间从成片的 whisper 转写里反推，所以「嘴型/台词/字幕」三者对得上。
字幕在 1080×1920 上烧（PlayRes 1080×1920），书法体描边无底衬，长句按标点断两行。

用法：
  python3 scripts/serial_assemble_native.py \
      --slug 20261205-ep1-v2 \
      --tag "年货五万 · 第 1 集" \
      --lines projects/20261205-serial-ep1/lines-v2.json \
      --hook "剩下三万，去哪了？" \
      --segs M_seg1,M_seg2c,M_seg3b,M_seg4b \
      --out content/output/20261205-ep1-v2/final60.mp4
"""
import argparse, difflib, json, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUNCT = "，。！？；：、,.!?;:\"'“”‘’（）()【】[]…—- \n\t"


def norm(s):
    return "".join(ch for ch in (s or "") if ch not in PUNCT)


def dur(p):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())


def wrap(line, n=16):
    """1080 宽 / 60 号字，一行最多 n 个汉字；超长在标点处断两行，否则硬断。"""
    if len(line) <= n:
        return line
    cut = None
    for i in range(min(len(line), n), max(0, n - 6), -1):
        if line[i - 1] in "，。！？；：、,.!?;:":
            cut = i
            break
    if cut is None:
        cut = n
    head, tail = line[:cut], line[cut:]
    return head + "\\N" + (tail if len(tail) <= n + 4 else tail[:n + 4] + "…")


def asr(path, model="small"):
    tmp = tempfile.mkdtemp(prefix="serialqc_")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "whisperq.py"), "--model", model, "--language", "zh",
                    "--output_format", "json", "--output_dir", tmp, path],
                   check=True, capture_output=True, text=True, timeout=3600)
    base = os.path.splitext(os.path.basename(path))[0] + ".json"
    d = json.load(open(os.path.join(tmp, base), encoding="utf-8"))
    out = []
    for seg in d.get("segments", []):
        t = (seg.get("text") or "").strip()
        if t:
            out.append((float(seg["start"]), float(seg["end"]), t))
    return out


def ts(x):
    h = int(x // 3600); m = int((x % 3600) // 60); s = x % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--lines", required=True)
    ap.add_argument("--hook", default="")
    ap.add_argument("--segs", default="seg1,seg2,seg3,seg4", help="逗号分隔的段文件名（不含 .mp4）")
    ap.add_argument("--out", default=None)
    ap.add_argument("--asr-model", default="small", help="whisper 模型（small 够用且快）")
    ap.add_argument("--no-upscale", action="store_true")
    a = ap.parse_args()

    D = os.path.join(ROOT, "content", "output", a.slug)
    names = [x.strip() for x in a.segs.split(",") if x.strip()]
    clips = [os.path.join(D, n + ".mp4") for n in names]
    for c in clips:
        if not os.path.exists(c):
            sys.exit(f"缺 {c}")

    # 1) 拼接
    lst = os.path.join(D, "concat_native.txt")
    with open(lst, "w") as f:
        for c in clips:
            f.write(f"file '{c}'\n")
    raw = os.path.join(D, "raw60_native.mp4")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "libx264", "-crf", "18", "-preset", "fast",
                    "-c:a", "aac", "-b:a", "192k", raw, "-loglevel", "error"], check=True)
    total = dur(raw)

    # 2) 超分到 1080×1920（字幕在 1080 上烧，字更实）
    if a.no_upscale:
        base = raw
    else:
        base = os.path.join(D, "raw60_1080.mp4")
        subprocess.run(["ffmpeg", "-y", "-i", raw, "-vf", "scale=1080:1920:flags=lanczos",
                        "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                        "-c:a", "copy", base, "-loglevel", "error"], check=True)

    # 3) ASR 反推时间轴
    segs = asr(base, a.asr_model)
    lines = json.load(open(a.lines, encoding="utf-8"))
    flat = []
    for k in ("1", "2", "3", "4"):
        for i, t in enumerate(lines.get(k, []), 1):
            flat.append((k, i, t))
    print(f"成片 {total:.2f}s；ASR {len(segs)} 段；台词 {len(flat)} 句", flush=True)

    # 逐句对齐：先按 difflib 找最近 ASR 段；多句落到同一段时按字数把该段时间切开，
    # 否则会出现三句字幕同时压在 0.00s（whisper 常把整段话并成一条）。
    matched = []  # [(idx, ratio)]
    cursor = 0
    for k, i, text in flat:
        n = norm(text)
        best = None; best_r = 0.0
        for idx in range(cursor, len(segs)):
            r = difflib.SequenceMatcher(None, n, norm(segs[idx][2])).ratio()
            if r > best_r:
                best_r = r; best = idx
            if idx > cursor + 4:
                break
        if best is not None and best_r >= 0.3:
            cursor = best
        matched.append((best, best_r))

    events = []
    g = 0
    while g < len(flat):
        h = g
        bi = matched[g][0]
        if bi is None:
            g += 1
            continue
        while h + 1 < len(flat) and matched[h + 1][0] == bi:
            h += 1
        group = flat[g:h + 1]
        ws = segs[bi][0]; we = segs[bi][1]
        tot = sum(max(1, len(norm(t))) for _k, _i, t in group)
        cur = ws
        for _k, _i, t in group:
            share = max(1.2, (we - ws) * len(norm(t)) / tot)
            events.append((cur, min(cur + share, we), t, matched[g][1]))
            cur = min(cur + share, we)
        g = h + 1

    # 没匹配上的句子：挂在上一句后面，避免整片缺字幕
    for idx, (bi, r) in enumerate(matched):
        if bi is not None:
            continue
        _k, _i, t = flat[idx]
        st = (events[-1][1] + 0.2) if events else 0.4
        events.append((st, st + max(1.2, len(norm(t)) / 4.2), t, 0.0))
    events.sort(key=lambda x: x[0])

    ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           "Style: S, Songti SC, 60, &H00FFFFFF, &H00101010, &H00000000, 1, 1, 5, 0, 2, 64, 64, 300, 1",
           "Style: Tag, Songti SC, 50, &H00FFFFFF, &H00101010, &H00000000, 1, 1, 4, 0, 8, 64, 64, 110, 1",
           "Style: Hook, Songti SC, 72, &H00FFFFFF, &H00101010, &H00000000, 1, 1, 6, 0, 2, 64, 64, 640, 1",
           "", "[Events]",
           "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
           f"Dialogue: 0,{ts(0.2)},{ts(2.8)},Tag,,0,0,0,,{a.tag}"]
    for st, en, text, r in events:
        en = min(en, total - 0.15)
        ass.append(f"Dialogue: 0,{ts(st)},{ts(en)},S,,0,0,0,,{wrap(text)}")
        print(f"  {st:6.2f}-{en:6.2f}  match={r:.2f}  {text}", flush=True)
    if a.hook:
        ass.append(f"Dialogue: 0,{ts(max(0, total - 2.2))},{ts(total - 0.15)},Hook,,0,0,0,,{a.hook}")

    apath = os.path.join(D, "subs60_native.ass")
    open(apath, "w", encoding="utf-8").write("\n".join(ass))
    out = a.out or os.path.join(D, "final60.mp4")
    subprocess.run(["ffmpeg", "-y", "-i", base, "-vf",
                    f"ass={apath}:fontsdir=/System/Library/Fonts/Supplemental",
                    "-c:v", "libx264", "-crf", "19", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "192k", out, "-loglevel", "error"], check=True)
    print(f"成片 {out}  时长 {total:.2f}s  字幕 {len(events)} 句", flush=True)


if __name__ == "__main__":
    main()
