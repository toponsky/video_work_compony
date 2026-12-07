#!/usr/bin/env python3
"""漫剧动效版装配：H3 片段（丢原声）+ MiniMax 配音 → 拼接 → 字幕 + 钩子 + BGM。

与 manju_assemble.py 的区别：这里片段已经是 H3 生成的动效视频，不再从静帧推镜。

用法：
  python3 scripts/manju_motion_assemble.py content/day18/m-ep01-final.json --style A
产物：content/output/manju-ep01/<style>-motion/final.mp4
"""
import argparse, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sh(cmd, timeout=1800):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def dur(p):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p])
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--style", default="A")
    ap.add_argument("--bgm", default="low strings, tense, sparse piano, slow pulse")
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding="utf-8"))
    base = os.path.join(ROOT, "content", "output", "manju-ep01", a.style)
    mdir = os.path.join(ROOT, "content", "output", "manju-ep01", f"{a.style}-motion")
    clips_dir = os.path.join(mdir, "clips")
    mux_dir = os.path.join(mdir, "muxed")
    os.makedirs(mux_dir, exist_ok=True)

    muxed, lines, starts, acc = [], [], [], 0.0
    for s in spec["shots"]:
        i = s["i"]
        src = os.path.join(clips_dir, f"c{i:02d}.mp4")
        vo = os.path.join(base, "vo", f"v{i:02d}.wav")
        if not os.path.exists(src):
            sys.exit(f"缺动效片段 c{i:02d}")
        d = dur(src)
        out = os.path.join(mux_dir, f"m{i:02d}.mp4")
        if not os.path.exists(out):
            # 丢掉 H3 原声（它除了台词还有噪音），用我们干净的 MiniMax 配音，
            # 台词说完之后用 apad 补静音到画面长度，避免音画不同步。
            if os.path.exists(vo):
                sh(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", vo,
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-af", "apad", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{d:.3f}", out])
            else:
                sh(["ffmpeg", "-y", "-v", "error", "-i", src, "-an", "-c:v", "copy", out])
        if not os.path.exists(out):
            sys.exit(f"单镜封装失败 c{i:02d}")
        muxed.append(out); lines.append((s.get("line") or "").strip()); starts.append(acc)
        acc += dur(out)
        print(f"  s{i:02d} {dur(out):.2f}s", flush=True)

    lst = os.path.join(mdir, "v.txt")
    open(lst, "w").write("\n".join(f"file '{m}'" for m in muxed))
    raw = os.path.join(mdir, "raw.mp4")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", raw])
    total = dur(raw)

    # BGM + 底噪
    bgm = os.path.join(mdir, "bgm.wav")
    if not (os.path.exists(bgm) and dur(bgm) >= total - 0.5):
        sh([sys.executable, os.path.join(ROOT, "scripts", "make_bgm.py"), "--tags", a.bgm,
            "--seconds", str(int(min(60, max(20, total + 1)))), "--out", bgm], timeout=1200)
    room = os.path.join(mdir, "room.wav")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
        f"anoisesrc=color=brown:amplitude=0.25:duration={total+1:.2f}",
        "-af", "lowpass=f=900,highpass=f=60", room])
    mixed = os.path.join(mdir, "mixed.wav")
    if os.path.exists(bgm):
        fc = ("[1:a]acompressor=threshold=0.05:ratio=3:attack=8:release=180,volume=0.32,"
              f"afade=t=in:st=0:d=1.2,afade=t=out:st={max(0,total-1.2):.2f}:d=1.2[bgm];"
              "[2:a]volume=0.06[room];[0:a][bgm][room]amix=inputs=3:duration=first:normalize=0,"
              "alimiter=limit=0.89[out]")
        sh(["ffmpeg", "-y", "-i", raw, "-i", bgm, "-i", room, "-filter_complex", fc,
            "-map", "0:v:0", "-map", "[out]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{total:.3f}", mixed.replace(".wav", ".mp4")])
    bed = mixed.replace(".wav", ".mp4")

    # 字幕
    def ts(t):
        h = int(t // 3600); m = int(t % 3600 // 60); sec = t % 60
        return f"{h}:{m:02d}:{sec:05.2f}"

    hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S, PingFang SC, 60, &H00FFFFFF, &H00000000, &H80000000, 1, 3, 7, 0, 2, 60, 60, 220, 1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for ln, st, m in zip(lines, starts, muxed):
        if ln:
            ev.append(f"Dialogue: 0,{ts(st+0.2)},{ts(st+dur(m)-0.1)},S,,0,0,0,,{ln}")
    subs = os.path.join(mdir, "subs.ass")
    open(subs, "w", encoding="utf-8").write(hdr + "\n".join(ev) + "\n")

    hook = (spec.get("hook") or "").replace("'", "").replace(":", "\\:")
    out = os.path.join(mdir, "final.mp4")
    vf = (f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,ass={subs},"
          f"drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='{hook}':"
          f"fontcolor=white:fontsize=56:box=1:boxcolor=black@0.7:boxborderw=20:"
          f"x=(w-text_w)/2:y=170:enable='lt(t,2.2)',"
          f"drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='AI 生成':"
          f"fontcolor=white@0.8:fontsize=30:box=1:boxcolor=black@0.4:boxborderw=8:x=36:y=h-72")
    sh(["ffmpeg", "-y", "-v", "error", "-i", bed, "-vf", vf, "-c:v", "libx264", "-crf", "19",
        "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", out])
    if spec.get("end_hook"):
        sh([sys.executable, os.path.join(ROOT, "scripts", "add_end_hook.py"),
            "--video", out, "--text", spec["end_hook"], "--hold", "1.6", "--y", "0.12"])
    print(f"完成 {out} 时长 {dur(out):.1f}s / {len(muxed)} 镜")


if __name__ == "__main__":
    main()
