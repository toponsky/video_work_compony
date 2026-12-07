#!/usr/bin/env python3
"""一镜到底出片（2026-11-30 新规矩）。

一张三参考图首帧 + 一条串起来的驱动音轨 → H3 一次生成（5–15 秒）→ 混音/字幕/尾钩。
镜长跟着驱动音轨走，空转 ≤0.5 秒；跨镜换脸结构性消失（只有一张首帧）。

用法：
  python3 scripts/h3_take.py content/day17-b1-drama-take.json --preview
  python3 scripts/h3_take.py content/day18-w1-take.json            # 出 final（含超分）

spec 结构（与 h3_drama4 的 shots 不同，这里只有一个 take）：
  {
    "slug": "...", "hook": "...", "end_hook": "...", "bgm_tags": "...",
    "take": {
      "scene": "assets/scenes/living-room-v2.png",
      "chars": ["assets/characters/woman.png", "assets/characters/mother.png"],
      "prompt": "<英文静帧描述，两人都要写>", "neg": "...", "denoise": 0.85,
      "action": "<英文动作>", "camera": "...", "two_shot": true, "drive_note": "...",
      "seed": 73000101,
      "lines": [{"line": "...", "voice": "assets/voices/woman.wav", "pause": 0.35}, ...]
    }
  }
"""
import argparse, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import h3_drama4 as h4  # 复用 compose / tts / drive / free_gpu / dur

SR = 48000
TTS_SPEED = float(os.environ.get("TTS_SPEED", "0.82"))  # <1 更快；0.82 实测约 0.25 秒/字


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def norm_wav(src, dest):
    r = sh(["ffmpeg", "-y", "-v", "error", "-i", src, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", dest])
    return os.path.exists(dest) and r.returncode == 0


def silence(dest, secs):
    sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono",
        "-t", f"{secs:.3f}", "-c:a", "pcm_s16le", dest])
    return os.path.exists(dest)


def concat_wavs(paths, dest, listfile):
    with open(listfile, "w", encoding="utf-8") as f:
        for p in paths:
            f.write(f"file '{os.path.abspath(p)}'\n")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", listfile,
        "-c", "copy", dest])
    return os.path.exists(dest)


def build_vo(take, outdir):
    """逐句 TTS → 补停顿 → 拼成一条驱动音轨；返回 [(line, start, end)]。"""
    vo_dir = os.path.join(outdir, "vo")
    parts_dir = os.path.join(outdir, "vo_parts")
    os.makedirs(vo_dir, exist_ok=True)
    os.makedirs(parts_dir, exist_ok=True)
    seq, timing, acc = [], [], 0.0
    for i, item in enumerate(take["lines"], 1):
        text = item["line"]
        ref = os.path.join(ROOT, item["voice"])
        raw = os.path.join(parts_dir, f"p{i:02d}.wav")
        norm = os.path.join(parts_dir, f"p{i:02d}_48k.wav")
        if not os.path.exists(norm):
            if not os.path.exists(raw):
                from indextts_tts import synth as _synth
                _synth(text, ref, raw, duration_factor=TTS_SPEED)
            if not norm_wav(raw, norm):
                raise SystemExit(f"TTS 失败：{text[:12]}")
        # 2026-11-30：IndexTTS 每句会塞 0.4–1.5 秒静音（头尾 + 句中），8 句叠起来就是「说话一顿一顿」。
        # 统一压到 0.10 秒微气口；压完不足原长 50% 判失败、回退原文。
        trimmed = os.path.join(parts_dir, f"p{i:02d}_flat.wav")
        if not os.path.exists(trimmed):
            sh(["ffmpeg", "-y", "-v", "error", "-i", norm, "-af",
                "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.02:"
                "stop_periods=-1:stop_duration=0.22:stop_threshold=-40dB:stop_silence=0.10:"
                "detection=rms", "-ar", str(SR), "-ac", "1", trimmed])
        if os.path.exists(trimmed) and h4.dur(trimmed) > 0.5 * h4.dur(norm):
            norm = trimmed
        d = h4.dur(norm)
        # 开头留 0.15 秒气口，句间用 pause 补齐
        if i == 1:
            lead = os.path.join(parts_dir, "lead.wav")
            if not os.path.exists(lead):
                silence(lead, 0.15)
            seq.append(lead)
            acc += h4.dur(lead)
        seq.append(norm)
        timing.append({"line": text, "start": acc, "end": acc + d})
        acc += d
        gap = float(item.get("pause", 0.35))
        if i < len(take["lines"]) and gap > 0:
            sil = os.path.join(parts_dir, f"gap{i:02d}.wav")
            if not os.path.exists(sil):
                silence(sil, gap)
            seq.append(sil)
            acc += h4.dur(sil)
    out = os.path.join(vo_dir, "v01.wav")
    concat_wavs(seq, out, os.path.join(parts_dir, "list.txt"))
    # 2026-11-30：IndexTTS 语速偏慢（约 0.26 秒/字），整条按 TTS_PACE 提一档，变调不变音高。
    pace = float(os.environ.get("TTS_PACE", "1.12"))
    if pace > 1.001:
        paced = os.path.join(vo_dir, "v01_pace.wav")
        sh(["ffmpeg", "-y", "-v", "error", "-i", out, "-filter:a", f"atempo={pace:.3f}",
            "-ar", str(SR), "-ac", "1", paced])
        if os.path.exists(paced):
            os.replace(paced, out)
            for t in timing:
                t["start"] /= pace
                t["end"] /= pace
    d = h4.dur(out)
    # H3 单镜上限 15 秒：驱动音轨超过 13.8 秒就轻微加速压回来，字幕时间同步缩放
    MAX_VO = 13.8
    if d > MAX_VO:
        factor = min(1.30, d / MAX_VO)
        fitted = os.path.join(vo_dir, "v01_fit.wav")
        sh(["ffmpeg", "-y", "-v", "error", "-i", out, "-filter:a", f"atempo={factor:.4f}",
            "-ar", str(SR), "-ac", "1", fitted])
        if os.path.exists(fitted):
            os.replace(fitted, out)
            for t in timing:
                t["start"] /= factor; t["end"] /= factor
            print(f"vo {d:.2f}s 超 13.8s，加速 {factor:.2f}x → {h4.dur(out):.2f}s", flush=True)
    print(f"vo 拼好 {h4.dur(out):.2f}s，{len(timing)} 句", flush=True)
    return out, timing


def still_check(path, expect, two):
    """出图即审：调 scripts/still_gate.py（视觉模型），返回 (rc, 修补提示, 原始输出)。"""
    cmd = [sys.executable, os.path.join(ROOT, "scripts", "still_gate.py"),
           "--image", path, "--expect", expect]
    if two:
        cmd.append("--strict")
    r = sh(cmd, timeout=300)
    out = ((r.stdout or "") + (r.stderr or "")).strip()
    hint = ""
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                hint = json.loads(line).get("repair_hint", "")
            except Exception:
                pass
    return r.returncode, hint, out


# --- GPU 互斥闸（2026-12-07 Owner 批方案 A；见 scripts/gpu_gate.py）---
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gpu_gate
except Exception:
    gpu_gate = None

def main():
    if gpu_gate and not gpu_gate.acquire("comfy"):
        sys.exit(9)
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--variant", type=int, default=1)
    ap.add_argument("--seed-offset", type=int, default=0)
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding="utf-8"))
    take = spec["take"]
    slug = spec["slug"]
    outdir = os.path.join(ROOT, "content", "output", slug) + (f"-v{a.variant}" if a.variant > 1 else "")
    os.makedirs(os.path.join(outdir, "clips"), exist_ok=True)
    os.makedirs(os.path.join(outdir, "stills"), exist_ok=True)

    # 1) 三参考图首帧（场景 + 人物A + 人物B）
    still = os.path.join(outdir, "stills", "s01.png")
    if not os.path.exists(still):
        h4.free_gpu()
        chars = take["chars"]
        prompt = take["prompt"]
        two = bool(take.get("two_shot"))
        expect = ("画面里必须正好两个人：年轻媳妇与老年婆婆；两张脸都在画框内；膝上全身可见；衣服与角色卡一致"
                  if two else "画面里必须正好一个人；脸在画框内；膝上全身可见；衣服与角色卡一致")
        for attempt in range(5):
            ok = h4.compose(os.path.join(ROOT, take["scene"]), os.path.join(ROOT, chars[0]),
                            prompt, still, take.get("seed", 73000101) + a.seed_offset + attempt,
                            take.get("denoise", 0.85), take.get("neg", ""),
                            os.path.join(ROOT, chars[1]) if len(chars) > 1 else None)
            print("still", ok, flush=True)
            if not ok:
                raise SystemExit("首帧合成失败")
            rc, hint, detail = still_check(still, expect, two)
            if rc == 0:
                print("still gate PASS" if "SKIP" not in detail else "still gate SKIP", flush=True)
                break
            print("still gate FAIL:", detail, flush=True)
            if hint:
                prompt = take["prompt"].rstrip() + " " + hint
                print("  → 带着修补指令重出：", hint, flush=True)
            os.remove(still)
        else:
            raise SystemExit("首帧连续 5 次没过审，停在这里不烧 H3")

    # 2) 一条驱动音轨（多句、多音色）
    vo, timing = build_vo(take, outdir)

    # 3) 一次 H3 生成
    clip = os.path.join(outdir, "clips", "c01.mp4")
    if not os.path.exists(clip):
        ok = h4.drive(still, vo, take.get("action", ""), clip, take.get("seed", 81000101) + a.seed_offset,
                      camera=take.get("camera", "Camera holds a steady medium shot."),
                      two=bool(take.get("two_shot")), note=take.get("drive_note", ""),
                      people=take.get("people"))
        print("clip", ok, flush=True)
        if not ok:
            raise SystemExit("H3 生成失败")

    # 4) 按音轨裁掉尾巴（空转 ≤0.3 秒）
    vo_dur = h4.dur(vo)
    clipped = clip + ".trim.mp4"
    sh(["ffmpeg", "-y", "-v", "error", "-i", clip, "-t", f"{vo_dur + 0.30:.3f}",
        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-an", clipped])
    if os.path.exists(clipped):
        os.replace(clipped, clip)
    print(f"clip {h4.dur(clip):.2f}s / vo {vo_dur:.2f}s", flush=True)

    # 5) 混音：驱动音轨 + BGM + 底噪
    total = vo_dur + 0.30
    tags = spec.get("bgm_tags", "low strings, tense, slow pulse")
    bgm = os.path.join(outdir, "bgm.wav")
    if spec.get("bgm", True) and not (os.path.exists(bgm) and h4.dur(bgm) >= total - 0.5):
        sh([sys.executable, os.path.join(ROOT, "scripts", "make_bgm.py"), "--tags", tags,
            "--seconds", str(min(30, max(6, round(total + 1)))), "--out", bgm], timeout=900)
    room = os.path.join(outdir, "room.wav")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
        f"anoisesrc=color=brown:amplitude=0.25:duration={round(total + 1, 2)}",
        "-af", "lowpass=f=900,highpass=f=60", room])
    mixed = os.path.join(outdir, "mixed.wav")
    if os.path.exists(bgm):
        fc = ("[1:a]acompressor=threshold=0.05:ratio=3:attack=8:release=180,volume=0.50,"
              f"afade=t=in:st=0:d=1.2,afade=t=out:st={max(0.0, total - 1.0):.2f}:d=1.0[bgm];"
              "[2:a]volume=0.08[room];[0:a][bgm][room]amix=inputs=3:duration=first:normalize=0,"
              "alimiter=limit=0.95[out]")
        sh(["ffmpeg", "-y", "-i", vo, "-i", bgm, "-i", room, "-filter_complex", fc,
            "-map", "[out]", "-ar", "48000", "-t", f"{total:.3f}", mixed])
    else:
        sh(["ffmpeg", "-y", "-i", vo, "-i", room, "-filter_complex",
            "[1:a]volume=0.08[room];[0:a][room]amix=inputs=2:duration=first:normalize=0[out]",
            "-map", "[out]", "-ar", "48000", mixed])

    # 6) 画面：preview 直接缩放；final 先超分
    if a.preview:
        base = clip
    else:
        up = os.path.join(outdir, "upscaled.mp4")
        if not os.path.exists(up):
            sh([sys.executable, os.path.join(ROOT, "scripts", "upscale_video.py"), "--in", clip, "--out", up,
                "--w", "1080", "--h", "1920", "--fps", "24"], timeout=3600)
        base = up if os.path.exists(up) else clip

    withaudio = os.path.join(outdir, "withaudio.mp4")
    sh(["ffmpeg", "-y", "-i", base, "-i", mixed, "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", withaudio])

    # 7) 字幕：按真实句长排时间
    def ts(t):
        hh = int(t // 3600); mm = int(t % 3600 // 60); ss = t % 60
        return f"{hh}:{mm:02d}:{ss:05.2f}"
    ev = [f"Dialogue: 0,{ts(t['start'])},{ts(t['end'] + 0.30)},S,,0,0,0,,{t['line']}" for t in timing]
    subs = os.path.join(outdir, "subs.ass")
    hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S, PingFang SC, 56, &H00FFFFFF, &H00000000, &H80000000, 1, 3, 6, 0, 2, 50, 50, 210, 1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open(subs, "w", encoding="utf-8").write(hdr + "\n".join(ev) + "\n")
    hook = spec.get("hook", "").replace(":", "\\:").replace("'", "")
    vf = (f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,ass={subs},"
          f"drawtext=fontfile='/System/Library/Fonts/STHeiti Medium.ttc':text='{hook}':"
          "fontcolor=white:fontsize=58:box=1:boxcolor=black@0.75:boxborderw=22:"
          "x=(w-text_w)/2:y=150:enable='lt(t,1.6)'")
    final = os.path.join(outdir, "preview.mp4" if a.preview else "final.mp4")
    sh(["ffmpeg", "-y", "-i", withaudio, "-vf", vf, "-c:v", "libx264", "-crf", "19", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])

    # 8) 系列尾钩
    if spec.get("end_hook"):
        r = sh([sys.executable, os.path.join(ROOT, "scripts", "add_end_hook.py"), "--video", final,
                "--text", spec["end_hook"], "--hold", str(spec.get("end_hold", 1.3)), "--y", "0.70"], timeout=600)
        print("end_hook", r.returncode == 0, flush=True)

    # 9) 静音守门
    r = sh(["ffmpeg", "-hide_banner", "-i", final, "-af", "volumedetect", "-f", "null", "-"])
    m = re.search(r"mean_volume: (-?[0-9.]+) dB", r.stderr or "")
    if m and float(m.group(1)) < -45:
        print(f"SILENT_FINAL mean={m.group(1)}dB", flush=True)
        sys.exit(3)
    print("done", final)


if __name__ == "__main__":
    main()
