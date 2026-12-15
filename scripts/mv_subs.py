#!/usr/bin/env python3
"""MV 字幕（ASS）：歌词 + whisper 词级时间轴 → .ass（Songti SC / 纯描边 / 无底衬）。

2026-12-04 v3：改成**词级时间轴 + 按字数线性映射**。
上一版用「ASR 段长比例」，段一合并就漂 1–2 秒；词级粒度细一个数量级。

用法：
  python3 scripts/mv_subs.py --song projects/<p>/song-v10.wav \
      --lyrics projects/<p>/song-v10.json --out projects/<p>/subs.ass
"""
import argparse, json, os, re, subprocess, sys, tempfile

FONT = "Songti SC"
OUT = 4
SIZE = 66
MARGIN_V = 260
PUNCT = "，。！？；：、,.!?;:\"'“”‘’（）()【】…—- \n\t"


def norm(s):
    return "".join(ch for ch in (s or "") if ch not in PUNCT)


def parse_lyrics(text):
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.match(r"\[(\w+)\]", line)
        if m:
            line = line[m.end():].strip()
            if not line:
                continue
        out.append(line)
    return out


def whisper_words(song, model, cache):
    if os.path.exists(cache):
        return json.load(open(cache, encoding="utf-8"))
    tmp = tempfile.mkdtemp(prefix="mvsub_")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "whisperq.py"), "--model", model, "--language", "zh",
                    "--word_timestamps", "True", "--output_format", "json",
                    "--output_dir", tmp, song],
                   check=True, capture_output=True, timeout=1800)
    p = os.path.join(tmp, os.path.splitext(os.path.basename(song))[0] + ".json")
    d = json.load(open(p, encoding="utf-8"))
    words = []
    for seg in d.get("segments", []):
        for w in seg.get("words", []) or []:
            t = norm(w.get("word", ""))
            if t:
                words.append([float(w["start"]), float(w["end"]), t])
    json.dump(words, open(cache, "w", encoding="utf-8"), ensure_ascii=False)
    return words


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--song", required=True)
    ap.add_argument("--lyrics", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="medium")
    a = ap.parse_args()

    meta = (json.load(open(a.lyrics, encoding="utf-8"))
            if a.lyrics.endswith(".json") else {"lyrics": open(a.lyrics, encoding="utf-8").read()})
    lines = parse_lyrics(meta["lyrics"])
    words = whisper_words(a.song, a.model, os.path.abspath(a.out) + ".words.json")
    if not words:
        sys.exit("没有词级时间轴")

    # 把词展开成「每个字一个时间点」，再按歌词字数线性切段
    char_dur = []
    for st, en, t in words:
        n = max(1, len(t))
        for k in range(n):
            char_dur.append((st + (en - st) * k / n, st + (en - st) * (k + 1) / n))
    total_chars = len(char_dur)
    lyric_chars = [max(1, len(norm(x))) for x in lines]
    total_lyric = sum(lyric_chars)

    pairs, ci = [], 0.0
    for line, n in zip(lines, lyric_chars):
        start_i = int(round(ci / total_lyric * total_chars))
        end_i = int(round((ci + n) / total_lyric * total_chars)) - 1
        start_i = min(max(0, start_i), total_chars - 1)
        end_i = min(max(start_i, end_i), total_chars - 1)
        pairs.append((char_dur[start_i][0], char_dur[end_i][1], line))
        ci += n

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyric,{FONT},{SIZE},&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,{OUT},0,2,60,60,{MARGIN_V},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    body = "\n".join(f"Dialogue: 0,{ts(st)},{ts(en)},Lyric,,0,0,0,,{t}" for st, en, t in pairs)
    open(a.out, "w", encoding="utf-8").write(header + body + "\n")
    print(f"写完 {a.out}：{len(pairs)} 行（词 {len(words)} 个 / 字槽 {total_chars}）")
    for st, en, t in pairs:
        print(f"  {st:6.2f}-{en:6.2f}  {t}")


if __name__ == "__main__":
    main()
