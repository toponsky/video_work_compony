#!/usr/bin/env python3
"""tela 出片装配：拼接 → 1080×1920 → 宋体描边字幕 → 钩子 → AI 角标 → BGM + 音效混音。

用法：
  python3 scripts/tela_assemble.py --spec content/2026-12-07/c03-midnight-v2.json \
      --clips content/output/20261207-c03-midnight-v2/clips \
      --out content/output/20261207-c03-midnight-v2/final.mp4 \
      --bgm content/output/20261207-c03-midnight-v2/bgm.wav \
      --sfx "1.2:assets/sfx/sfx-kit/sounds/interface/click-tap-firm.wav:0.7"

口径（与 h3_drama4.py 一致，2026-12-03 字幕口径）：
  - 字幕按每镜实际片段时长累计计时，一句一条
  - 开场 1.6 秒钩子（spec.hook）
  - 左下角常驻「AI 生成」
  - **必须有 BGM（Owner 2026-12-07 判「没有 BGM 没有音效一点也不搞笑」）**：--bgm 缺省时直接报错，除非 --no-bgm
  - 口播闪避：BGM 用 sidechaincompress 压在人声下面
  - 音效按秒点插入（可多条）
  - 静音成片直接报错退出
"""
import argparse, json, os, re, subprocess, sys

AI_FONT = "/System/Library/Fonts/STHeiti Medium.ttc"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPSCALE = os.path.join(ROOT, "scripts", "upscale_video.py")
GPU_GATE = os.path.join(ROOT, "scripts", "gpu_gate.py")


def dur(p):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode().strip())


def probe_wh(p):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                   "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", p]
                                  ).decode().strip()
    w, h = out.split("x")[:2]
    return int(w), int(h)


def _gate(cmd):
    return subprocess.run([sys.executable, GPU_GATE, cmd, "--engine", "comfy", "--wait", "1800"]).returncode


def upscale_clip(src, out, w=1080, h=1920, fps=24, chunk=200):
    """RealESRGAN 超分单个镜头；按 chunk 帧分块避免显存爆，最后无损拼接。"""
    total = dur(src)
    frames = int(total * fps) + 1
    parts = []
    for k, skip in enumerate(range(0, frames, chunk)):
        part = os.path.join(os.path.dirname(out), os.path.basename(out).replace(".mp4", f"_p{k}.mp4"))
        cap = min(chunk, frames - skip)
        r = subprocess.run([sys.executable, UPSCALE, "--in", src, "--out", part,
                            "--w", str(w), "--h", str(h), "--fps", str(fps),
                            "--cap", str(cap), "--skip", str(skip)],
                           capture_output=True, text=True, timeout=3600)
        if os.path.exists(part) and os.path.getsize(part) > 1000:
            parts.append(part)
        else:
            print("upscale chunk fail", k, (r.stdout or "")[-200:], flush=True)
            return None
    lst = out + ".txt"
    with open(lst, "w") as f:
        for q in parts:
            f.write(f"file '{os.path.abspath(q)}'\n")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                        "-i", lst, "-c", "copy", out], capture_output=True, text=True)
    if not os.path.exists(out) or os.path.getsize(out) < 1000:
        print("upscale concat fail", (r.stderr or "")[-200:], flush=True)
        return None
    return out


def wrap(line, n=16):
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
    while len(tail) > n:
        head2, tail2 = tail[:n], tail[n:]
        head = head + "\\N" + head2
        tail = tail2
    return head + "\\N" + tail


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--clips", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--bgm", default="", help="BGM 文件；不给就报错（除非 --no-bgm）")
    ap.add_argument("--no-bgm", action="store_true")
    ap.add_argument("--bgm-gain", default="-20dB", help="BGM 基础音量（相对口播），默认 -20dB")
    ap.add_argument("--sfx", action="append", default=[], help="音效：秒:文件[:增益]，可重复")
    ap.add_argument("--no-badge", action="store_true")
    ap.add_argument("--no-subs", action="store_true", help="不烧字幕（旧开关；2026-12-17 起默认就不烧）")
    ap.add_argument("--subs", action="store_true",
                    help="**要烧字幕必须显式加**（2026-12-16 23:03 CFO：B3 v2 重装漏 --no-subs 把遗留 _subs.ass 烧进去 → 默认不烧）")
    ap.add_argument("--no-hook", action="store_true", help="不烧开场钩子字幕")
    ap.add_argument("--no-upscale", action="store_true",
                    help="跳过 RealESRGAN 超分（草稿/预览用；正式出片必须超分）")
    ap.add_argument("--upscale-chunk", type=int, default=200, help="超分分块帧数，默认 200（约 8 秒）")
    ap.add_argument("--freeze-tail", type=float, default=0.0,
                    help="结尾定格秒数：克隆最后一帧延长画面，音频同步补静音（笑声等用 --sfx 加）")
    a = ap.parse_args()

    if not a.bgm and not a.no_bgm:
        sys.exit("缺 --bgm：搞笑片必须有 BGM（2026-12-07 Owner 判「没有 BGM 没有音效」）；"
                 "确实不要就显式 --no-bgm")

    # 2026-12-15 整改（例会立项）：spec 必须在 content/YYYY-MM-DD/ 下；
    # 拒绝 /tmp/*_spec.json 这类临时 spec（v14-tmp 案例：/tmp/v14_spec.json 曾能装成片，脱离 spec 留痕）。
    import re as _re
    _sp = os.path.abspath(a.spec)
    if not _re.search(r"[\\/]content[\\/]\d{4}-\d{2}-\d{2}[\\/][^\\/]+\.json$", _sp):
        sys.exit(f"拒绝装配：spec 不在 content/YYYY-MM-DD/ 下（{a.spec}）；请用正式 spec，勿用 /tmp 临时副本")
    spec = json.load(open(a.spec, encoding="utf-8"))
    # ---- 搞笑线硬要求（Owner 2026-12-09 18:20）：BGM 卡点 + 结尾定格 1s + 哄堂大笑 ----
    # spec["punch"] = {"punchline_at": 14.9, "freeze_sec": 1.0,
    #                  "laugh": {"at": 15.5, "file": "assets/sfx/laugh/crowd-laugh-01.wav", "gain": "-8dB"},
    #                  "bgm_stop": true}
    punch = spec.get("punch") or {}
    if punch.get("freeze_sec"):
        a.freeze_tail = float(punch["freeze_sec"])
    _laugh = punch.get("laugh") or {}
    a.sfx_meta = []
    if _laugh.get("file"):
        _lf = _laugh["file"] if os.path.isabs(_laugh["file"]) else os.path.join(ROOT, _laugh["file"])
        if os.path.exists(_lf):
            a.sfx_meta.append({"dur": _laugh.get("dur"), "fade": _laugh.get("fade"),
                               "offset": _laugh.get("offset")})
            a.sfx.append("%s:%s:%s" % (_laugh.get("at", punch.get("freeze_start", 0)),
                                       _lf, _laugh.get("gain", "-6dB")))
        else:
            print(f"[punch] 笑声素材还没到位，跳过：{_lf}", flush=True)
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.clips)), "final.mp4")
    clips = []
    for i, shot in enumerate(spec["shots"], 1):
        p = os.path.join(a.clips, f"t{i:02d}.mp4")
        if not os.path.exists(p):
            sys.exit(f"缺片段 {p}")
        clips.append((i, p, shot))

    # ---- 超分：逐镜 RealESRGAN → 1080×1920（Owner 2026-12-09 定，tela 线正式口径）----
    if a.no_upscale:
        prepared = [(i, p, shot) for i, p, shot in clips]
    else:
        need = [(i, p) for i, p, _ in clips
                if (lambda wh: wh[0] < 1080 or wh[1] < 1920)(probe_wh(p))]
        up_map = {}
        if need:
            if _gate("acquire") != 0:
                sys.exit("GPU 锁等待超时，超分未做；急用可加 --no-upscale")
            try:
                for i, p in need:
                    hd = os.path.join(a.clips, f"t{i:02d}-hd.mp4")
                    w0, h0 = probe_wh(p)
                    print(f"upscale t{i:02d} {w0}×{h0} → 1080×1920 …", flush=True)
                    if upscale_clip(p, hd, 1080, 1920, 24, a.upscale_chunk) is None:
                        sys.exit(f"超分失败 t{i:02d}")
                    up_map[i] = hd
            finally:
                _gate("release")
        prepared = [(i, up_map.get(i, p), shot) for i, p, shot in clips]
        print("upscaled:", ", ".join(f"t{i:02d}" for i in sorted(up_map)) or "already-1080", flush=True)

    clips = prepared
    lst = os.path.join(a.clips, "concat-final.txt")
    with open(lst, "w") as f:
        for _, p, _ in clips:
            f.write(f"file '{os.path.abspath(p)}'\n")
    joined = os.path.join(a.clips, "_joined.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "192k", joined], check=True)

    hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S, Songti SC, 46, &H00FFFFFF, &H00000000, &H00000000, 1, 1, 4, 0, 2, 50, 50, 220, 1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    t = 0.0
    for i, p, shot in clips:
        d = dur(p)
        h3 = (shot.get("h3_prompt") or "").strip()
        cues = []
        if h3:
            # 按 H3 提示词里的时间锚逐句排字幕：At 00:06.000 ... <d>[Chinese] 台词</d>
            for m in re.finditer(r"At (\d+):(\d+\.\d+).*?<d>\s*\[Chinese\]\s*(.*?)\s*</d>", h3, re.S):
                cue = int(m.group(1)) * 60 + float(m.group(2))
                cues.append((cue, m.group(3).strip()))
        if cues:
            for j, (c0, text) in enumerate(cues):
                c1 = cues[j + 1][0] - 0.12 if j + 1 < len(cues) else min(d - 0.1, c0 + len(text) * 0.30 + 0.5)
                ev.append(f"Dialogue: 0,{ts(t + c0)},{ts(t + c1)},S,,0,0,0,,{wrap(text)}")
        else:
            line = (shot.get("line") or "").strip()
            if line:
                # 没有 h3_prompt 时间锚时：按句子切分，再按字数比例分配镜内时间
                parts = [x for x in re.split(r"(?<=[。？！?!])|(?<=…)", line) if x.strip() and x.strip("…")]
                if len(parts) <= 1:
                    ev.append(f"Dialogue: 0,{ts(t + 0.05)},{ts(t + d - 0.15)},S,,0,0,0,,{wrap(line)}")
                else:
                    total_chars = sum(len(x) for x in parts) or 1
                    cur = t + 0.05
                    for k, part in enumerate(parts):
                        seg = (d - 0.2) * len(part) / total_chars
                        end = cur + seg - 0.08
                        ev.append(f"Dialogue: 0,{ts(cur)},{ts(end)},S,,0,0,0,,{wrap(part.strip())}")
                        cur += seg
        t += d
    ass = os.path.join(a.clips, "_subs.ass")
    open(ass, "w", encoding="utf-8").write(hdr + "\n".join(ev) + "\n")
    if getattr(a, "subs", False) and not os.path.exists(ass):
        # 2026-12-17 07:12 CFO：显式 --subs 但字幕文件缺失 → 清晰报错，不许静默不烧/烧空
        print("SUBS_MISSING 要烧字幕（--subs）但找不到 _subs.ass（请先重生成字幕）", flush=True)
        raise SystemExit(4)

    hook = (spec.get("hook") or "").replace(":", "\\:").replace("'", "")
    # 2026-12-17 默认不烧字幕；要烧必须显式 --subs（B3 v2 就是"靠记得 --no-subs"漏了 → 打回）
    _burn_subs = (not a.no_subs) and bool(getattr(a, "subs", False))
    # 2026-12-17 审查部/CFO：**在装配日志里打印「字幕：烧/不烧」一行**，QC 一眼可见（B3 v2 误烧就是没人看见）
    print(f"ASSEMBLE_SUBS: {'burn(_subs.ass)' if _burn_subs else 'none'}"
          f"（--subs={'on' if getattr(a,'subs',False) else 'off'} / --no-subs={'on' if a.no_subs else 'off'}）", flush=True)
    if not _burn_subs:
        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    else:
        vf = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,ass={ass}"
    if hook and not a.no_hook:
        vf += (f",drawtext=fontfile='{AI_FONT}':text='{hook}':fontcolor=white:fontsize=56:"
               f"bordercolor=black@0.9:borderw=4:x=(w-text_w)/2:y=150:enable='lt(t,{(spec.get('hook_sec') or 1.6)})'")  # 2026-12-17 D-20261217-31: hook_sec（前 3 秒标题字）
    if not a.no_badge:
        vf += (f",drawtext=fontfile='{AI_FONT}':text='AI 生成':fontcolor=white@0.85:fontsize=32:"
               f"box=1:boxcolor=black@0.45:boxborderw=10:x=40:y=h-80")
    video = os.path.join(a.clips, "_video.mp4")
    # 2026-12-15 值班核出（c28 v3）：旧实现只看 freeze_sec，**定格起点永远是 joined 末尾**，
    # punch.freeze_start 不生效（仅 laugh 的 at 缺省值）。c28 shots 15.1 → joined 15.33，
    # 末句 15.40 → 实际压 0.07s。现改为：freeze_start 若 ≤ joined−0.02 → 先 trim 到该点再定格。
    _joined_dur = dur(joined)
    _freeze_at = None
    _fs = (spec.get("punch") or {}).get("freeze_start")
    if a.freeze_tail > 0:
        try:
            _fsf = float(_fs) if _fs not in (None, "") else 0.0
        except Exception:
            _fsf = 0.0
        if 0.0 < _fsf <= _joined_dur - 0.02:
            _freeze_at = _fsf
            vf += f",trim=end={_freeze_at:.3f},setpts=PTS-STARTPTS"
            print(f"[punch] freeze_start={_freeze_at:.3f} 生效（joined={_joined_dur:.3f}，先 trim 再定格 {a.freeze_tail}s）",
                  flush=True)
        elif _fsf > _joined_dur + 0.02:
            print(f"[punch] WARN freeze_start={_fsf:.3f} > joined={_joined_dur:.3f} → "
                  f"定格落在片尾（freeze_start 不生效；建单需 Σshots ≥ 末句结束+0.05）", flush=True)
        vf += f",tpad=stop_mode=clone:stop_duration={a.freeze_tail}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", joined, "-vf", vf, "-an",
                    "-c:v", "libx264", "-crf", "19", "-preset", "medium", video], check=True)

    # ---- 音频：口播 + BGM（闪避）+ 音效 ----
    total = (_freeze_at if _freeze_at else _joined_dur) + max(0.0, a.freeze_tail)
    inputs = ["-i", joined]
    # 2026-12-09 修：没有 BGM 时不能 asplit（[sc] 无人消费 → ffmpeg 234）
    _need_duck = bool(a.bgm) and (punch.get("bgm_duck") is not False)
    if _need_duck:
        flt = [f"[0:a]aresample=48000,apad,atrim=0:{total},asplit=2[voc][sc]"]
    else:
        flt = [f"[0:a]aresample=48000,apad,atrim=0:{total}[voc]"]
    mix = ["[voc]"]
    idx = 1
    if a.bgm:
        inputs += ["-stream_loop", "-1", "-i", a.bgm]  # BGM 比成片短就循环，别让后半段静音
        _gap0 = float(punch.get("bgm_gap_at") or 0)
        _gaplen = float(punch.get("bgm_gap_sec") or 0)
        _after = punch.get("bgm_after_gain") or a.bgm_gain
        _cut = float(punch.get("punchline_at") or 0) if punch.get("bgm_stop") else 0.0
        if _cut > 0:
            # 2026-12-14 主管批：bgm_stop=true → BGM 在笑点句开口处**硬切**（此前该字段被忽略，
            # 导致 c18/c19/c20 三片都要手工用 ffmpeg atrim 兜，且"先响后压峰"两步法把 LUFS 压到 −18.5）
            chain = (f"[{idx}:a]aresample=48000,atrim=0:{_cut:.3f},volume={a.bgm_gain},"
                     f"afade=t=out:st={max(0.0, _cut - 0.05):.3f}:d=0.05")
            print(f"[punch] BGM 硬断 @ {_cut:.2f}s（bgm_stop=true，不循环、不恢复）", flush=True)
        else:
            chain = f"[{idx}:a]aresample=48000,apad,atrim=0:{total},volume={a.bgm_gain}"
        if _gaplen > 0:
            # 笑点处只开一个小洞（默认 0.8s），洞后换一个电平回来，整段不断
            _gap1 = _gap0 + _gaplen
            chain += f",volume=enable='between(t,{_gap0:.2f},{_gap1:.2f})':volume=0.02"
            chain += f",volume=enable='gte(t,{_gap1:.2f})':volume={_after}"
            print(f"[punch] BGM 在 {_gap0:.2f}–{_gap1:.2f}s 开洞（{_gaplen:.2f}s），之后回到 {_after}", flush=True)
        flt.append(chain + "[bg0]")
        if punch.get("bgm_duck") is False:
            flt.append("[bg0]anull[bg]")
            print("[punch] 关闭 BGM 闪避（按 spec 固定电平）", flush=True)
        else:
            flt.append("[bg0][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[bg]")
        mix.append("[bg]")
        idx += 1
    for k, spec_sfx in enumerate(a.sfx):
        parts = spec_sfx.split(":")
        at = float(parts[0])
        path = parts[1]
        gain = parts[2] if len(parts) > 2 else "0.8"
        if not os.path.exists(path):
            sys.exit(f"音效不存在 {path}")
        while len(a.sfx_meta) <= k:
            a.sfx_meta.append({})
        inputs += ["-i", path]
        ms = int(at * 1000)
        fx = f"[{idx}:a]aresample=48000,volume={gain}"
        if k < len(a.sfx_meta):
            _m = a.sfx_meta[k]
            if _m.get("dur"):
                _off = float(_m.get("offset") or 0)
                fx += f",atrim={_off:.2f}:{_off + float(_m['dur']):.2f},asetpts=PTS-STARTPTS"
            if _m.get("fade"):
                fx += f",afade=t=out:st={max(0.0, float(_m.get('dur') or 0) - float(_m['fade'])):.2f}:d={float(_m['fade']):.2f}"
        flt.append(fx + f",adelay={ms}|{ms}[fx{k}]")
        mix.append(f"[fx{k}]")
        idx += 1
    flt.append("".join(mix) + f"amix=inputs={len(mix)}:duration=first:dropout_transition=0:normalize=0,"
                              "alimiter=limit=0.95[aout]")
    mixed = os.path.join(a.clips, "_mixed.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs +
                   ["-filter_complex", ";".join(flt), "-map", "[aout]",
                    "-c:a", "aac", "-b:a", "192k", mixed], check=True)

    normalized = os.path.join(a.clips, "_mixed_norm.wav")
    # 2026-12-14 主管批：一次到位（loudnorm 目标 + alimiter 保峰），不再"先做响再压峰"两步法
    # 阈值不变：QC 仍是 peak ≤ −1.0dB / LUFS ≥ −20；此处目标 −15 LUFS / TP −1.5
    _af = "loudnorm=I=-15:TP=-1.5:LRA=11,alimiter=limit=0.84:level=disabled"
    if punch.get("freeze_sec"):
        # 定格结尾别把笑声硬切掉：最后 0.25s 淡出
        _af += f",afade=t=out:st={max(0.0, total - 0.25):.2f}:d=0.25"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mixed,
                    "-af", _af, "-c:a", "pcm_s16le", normalized], check=True)
    mixed = normalized

    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", mixed,
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out], check=True)

    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", out, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"mean_volume: (-?[0-9.]+) dB", r.stderr or "")
    mx = re.search(r"max_volume: (-?[0-9.]+) dB", r.stderr or "")
    if m and float(m.group(1)) < -45:
        print(f"SILENT_FINAL mean={m.group(1)}dB 检查音轨")
        sys.exit(3)
    print(f"done {out} {dur(out):.1f}s mean={m.group(1) if m else '?'}dB max={mx.group(1) if mx else '?'}dB"
          + (f" freeze_tail={a.freeze_tail}s" if a.freeze_tail else ""))


if __name__ == "__main__":
    main()
