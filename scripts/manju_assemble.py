#!/usr/bin/env python3
"""漫剧装配：静帧 + 配音 → 单镜片段 → 拼接 → 字幕 → 尾钩 → final.mp4

不依赖 GPU，纯 CPU/ffmpeg，可以随时跑、断点续跑。

用法：
  python3 scripts/manju_assemble.py content/day18/m-ep01-final.json --style A
  python3 scripts/manju_assemble.py content/day18/m-ep01-final.json --style A --bgm

产物：content/output/manju-ep01/<style>/final.mp4
中间件：同目录 vo/vXX.wav、clips/cXX.mp4
"""
import argparse, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

VOICE = {
    "zhiwei": "assets/voices/woman-tight.wav",
    "zhirou": "assets/voices/woman-tight.wav",
    "liushi": "assets/voices/mother-tight.wav",
    "shenfu": "assets/voices/boss-tight.wav",
}


def sh(cmd, timeout=1200):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def dur(p):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p])
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def tts(text, out, ref):
    from indextts_tts import synth
    synth(text, os.path.join(ROOT, ref), out)


def silence(out, secs):
    sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
        "-t", f"{secs:.2f}", "-c:a", "pcm_s16le", out])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--style", default="A")
    ap.add_argument("--no-tts", action="store_true")
    ap.add_argument("--bgm", action="store_true")
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding="utf-8"))
    base = os.path.join(ROOT, "content", "output", "manju-ep01", a.style)
    vo_dir = os.path.join(base, "vo"); clip_dir = os.path.join(base, "clips")
    os.makedirs(vo_dir, exist_ok=True); os.makedirs(clip_dir, exist_ok=True)

    clips, lines, starts = [], [], []
    acc = 0.0
    for s in spec["shots"]:
        i = s["i"]
        still = os.path.join(base, f"s{i:02d}.png")
        if not os.path.exists(still):
            print(f"缺静帧 s{i:02d}，停在这里", flush=True)
            sys.exit(2)
        vo = os.path.join(vo_dir, f"v{i:02d}.wav")
        line = (s.get("line") or "").strip()
        if not os.path.exists(vo):
            if line and not a.no_tts:
                try:
                    tts(line, vo, VOICE.get(s.get("who") or "zhiwei", VOICE["zhiwei"]))
                except Exception as e:
                    print(f"  TTS 失败 s{i:02d}: {e}", flush=True)
            if not os.path.exists(vo):
                silence(vo, max(1.5, s["sec"] * 0.6))
        ad = dur(vo)
        # 镜长以分镜标称时长为准（8-12 秒），台词说完后留白由缓慢推镜和 BGM 填。
        # 早前按「台词长+1.2」会把整集压到 ~90 秒，正好落进小红书 1-2 分钟那一档
        # （中位阅读 6.5 万，反而不如 2-5 分钟的 22.1 万）。台词超长时才用台词长度兜底。
        cd = max(s["sec"], ad + 0.8, 6.0)
        clip = os.path.join(clip_dir, f"c{i:02d}.mp4")
        if not os.path.exists(clip):
            z = f"zoompan=z='min(1.12,1+0.12*on/{int(cd*24)})':d=1:s=1080x1920:fps=24"
            r = sh(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", still, "-i", vo,
                    "-t", f"{cd:.2f}",
                    "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{z},format=yuv420p",
                    "-c:v", "libx264", "-crf", "19", "-af", "apad",
                    "-c:a", "aac", "-b:a", "192k", clip])
            if r.returncode != 0 or not os.path.exists(clip):
                print(f"  片段失败 s{i:02d}: {(r.stderr or '')[-160:]}", flush=True)
                sys.exit(3)
        clips.append(clip); lines.append(line); starts.append(acc)
        acc += dur(clip)
        print(f"  s{i:02d} {dur(clip):.1f}s {'有词' if line else '无词'}", flush=True)

    total = acc
    lst = os.path.join(base, "v.txt")
    open(lst, "w").write("\n".join(f"file '{c}'" for c in clips))
    raw = os.path.join(base, "raw.mp4")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
        "-c:v", "copy", "-c:a", "aac", raw])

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
Style: S, PingFang SC, 58, &H00FFFFFF, &H00000000, &H80000000, 1, 3, 7, 0, 2, 60, 60, 220, 1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for ln, st, c in zip(lines, starts, clips):
        if ln:
            ev.append(f"Dialogue: 0,{ts(st+0.15)},{ts(st+dur(c)-0.05)},S,,0,0,0,,{ln}")
    subs = os.path.join(base, "subs.ass")
    open(subs, "w", encoding="utf-8").write(hdr + "\n".join(ev) + "\n")

    hook = (spec.get("hook") or "").replace("'", "").replace(":", "\\:")
    out = os.path.join(base, "final.mp4")
    vf = (f"ass={subs},"
          f"drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='{hook}':"
          f"fontcolor=white:fontsize=56:box=1:boxcolor=black@0.7:boxborderw=20:"
          f"x=(w-text_w)/2:y=170:enable='lt(t,2.0)',"
          f"drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='AI 生成':"
          f"fontcolor=white@0.8:fontsize=30:box=1:boxcolor=black@0.4:boxborderw=8:x=36:y=h-72")
    sh(["ffmpeg", "-y", "-v", "error", "-i", raw, "-vf", vf,
        "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", out])

    if spec.get("end_hook"):
        sh([sys.executable, os.path.join(ROOT, "scripts", "add_end_hook.py"),
            "--video", out, "--text", spec["end_hook"], "--hold", "1.6", "--y", "0.12"])
    print(f"完成 {out} 时长 {dur(out):.1f}s（{len(clips)} 镜）", flush=True)


if __name__ == "__main__":
    main()
