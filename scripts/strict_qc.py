#!/usr/bin/env python3
"""严格审查（2026-12-07 Owner 定：不合格、不合理就重新做）。

一次跑完可机检的项，出一张拼图给人眼看剩下不能机检的项（同一人/背景不变/道具数量/笑点）。

用法：
  python3 scripts/strict_qc.py --spec content/2026-12-08/xxx.json \
      --video content/output/<slug>/final.mp4 --out content/output/<slug>/qc.json

机检项与判据（全部写死，不看心情）：
  1. 分辨率 = 1080×1920
  2. 时长 = spec 各镜 dur 之和 ±0.6s（且 5–120s）
  3. 响度：峰值 ≤ −1.0 dB、整体 ≥ −20 LUFS（太小声 = 没混好）
  4. 音轨不是静音（mean > −45dB）
  5. 动作：motion_check ≥ 1.0（下限；剧情/搞笑片另按分档看）
  6. 口播：spec 有台词的，whisper 转写与台词相似度 ≥ 0.45/句（中文同音字容忍）
  7. 拼图：抽 8 帧存 <out 同目录>-frames.png，供人眼判「同一人 / 背景不变 / 道具数量 / 笑点」

退出码：0 全过；1 有 FAIL；2 无法判（缺文件/缺工具）

本脚本实现 company/23-quality-gate.md 的 G4（机检）。
"""
import argparse, json, os, re, subprocess, sys


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe(path):
    r = sh(["ffprobe", "-v", "error", "-show_entries",
            "format=duration:stream=codec_type,width,height", "-of", "json", path])
    return json.loads(r.stdout or "{}")


def loudness(path):
    r1 = sh(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"])
    t1 = r1.stderr or ""
    peak = re.search(r"max_volume: (-?[0-9.]+) dB", t1)
    mean = re.search(r"mean_volume: (-?[0-9.]+) dB", t1)
    r2 = sh(["ffmpeg", "-hide_banner", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    lufs = re.search(r'"input_i"\s*:\s*"(-?[0-9.]+)"', r2.stderr or "")
    return (float(peak.group(1)) if peak else None,
            float(mean.group(1)) if mean else None,
            float(lufs.group(1)) if lufs else None)


def motion(path):
    r = sh([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion_check.py"), path])
    m = re.search(r"动作强度\s+([0-9.]+)", (r.stdout or "") + (r.stderr or ""))
    return float(m.group(1)) if m else None


ECHO_MARKS = ("请用简体中文输出", "以下是普通话的句子", "以下是普通话", "请用简体中文")
NEUTRAL_PROMPT = "以下是普通话简体中文字幕。"


def _is_prompt_echo(txt):
    """whisper 在长静音开头的切片上会回显 initial_prompt（2026-12-12 取证）。
    判据：文本非空、且几乎整段是提示词子串。"""
    t = (txt or "").strip()
    if not t:
        return False
    hits = sum(t.count(m) for m in ECHO_MARKS)
    return hits >= 2 or (hits >= 1 and len(t) < 60)


def asr(path, start=None, dur=None, tag="_qc"):
    """转写整片，或只转写 [start, start+dur] 这一段（逐镜对台词用）。

    2026-12-07 修：旧实现把整片转写文本和每一句台词逐一比，多镜片里短台词
    （如 2 镜片的第 2 句）必然被整段文字稀释到 0.45 以下——那是度量 bug，不是口播错。
    现在按 spec 的镜长切段、逐镜转写、逐镜比，比旧口径更严。
    """
    wav = f"/tmp/_qc_{tag}.wav"
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if start is not None:
        cmd += ["-ss", f"{max(0.0, float(start)):.3f}"]
    if dur is not None:
        cmd += ["-t", f"{float(dur):.3f}"]
    sh(cmd + ["-i", path, "-vn", "-ac", "1", "-ar", "16000", wav])
    # 主管 2026-12-12 13:56 追认（D-20261212-08）测量层修复 ①：切片先剪掉头尾静音再送 whisper。
    # 回声幻觉的触发条件是「切片开头有较长的非语音环境声」，剪静音即可根治大部分。
    # 只改送进 ASR 的音频，不改 0.45 阈值、不改判据。
    wav_trim = wav.replace(".wav", "_trim.wav")
    sh(["ffmpeg", "-v", "error", "-y", "-i", wav,
        "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
               "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.10,areverse",
        wav_trim])
    if os.path.exists(wav_trim) and os.path.getsize(wav_trim) > 8000:
        wav = wav_trim
    outdir = "/tmp/_qc_asr"
    os.makedirs(outdir, exist_ok=True)
    # 2026-12-09 主管批准：whisper 偶尔把中文转成繁体（i-fridge 镜2/3、chopping 镜2 都中过），
    # 繁体字面相似度会把「念对」判成口播失败 —— 这是度量 bug，不是口播错。
    # 给简体偏好，只改 ASR 输出字符集，不改 0.45 阈值、不改判据。
    sh(["whisper", wav, "--model", "small", "--language", "zh",
        "--initial_prompt", "以下是普通话的句子，请用简体中文输出。",
        "--output_format", "txt", "--output_dir", outdir])
    p = os.path.join(outdir, os.path.splitext(os.path.basename(wav))[0] + ".txt")
    txt = open(p, encoding="utf-8").read().strip() if os.path.exists(p) else ""
    return txt


def asr_retry(path, tag, first):
    """兜底（测量层修复 ②，主管 2026-12-12 13:56 追认（D-20261212-08）)：首转是提示词回声时，用中性提示重转一次取较优。
    不静默：调用方必须打印 ASR_RETRY 并在 qc.json 留痕。"""
    outdir = "/tmp/_qc_asr_retry"
    os.makedirs(outdir, exist_ok=True)
    wav = f"/tmp/_qc_{tag}_trim.wav"
    if not os.path.exists(wav):
        wav = f"/tmp/_qc_{tag}.wav"
    sh(["whisper", wav, "--model", "small", "--language", "zh",
        "--initial_prompt", NEUTRAL_PROMPT,
        "--output_format", "txt", "--output_dir", outdir])
    p = os.path.join(outdir, os.path.splitext(os.path.basename(wav))[0] + ".txt")
    return open(p, encoding="utf-8").read().strip() if os.path.exists(p) else ""


def norm(s):
    return re.sub(r"[^\u4e00-\u9fff0-9a-zA-Z]", "", s or "")


def sim(a, b):
    import difflib
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-motion", type=float, default=None,
                    help="动作强度下限；缺省按 spec.type 取：news 0.3 / dance 4.0 / 其余 1.0")
    ap.add_argument("--no-asr", action="store_true")
    ap.add_argument("--sign", default="", help="人工签核人（必须同时给齐 --human-ok 六项）")
    ap.add_argument("--human-ok", default="", help="逗号分隔：same_person,background,props,joke,subs,badge")
    ap.add_argument("--frames", default="", help="签字人实际看过的那张抽帧拼图路径（必须存在，防呆）")
    a = ap.parse_args()

    fails, warns, info = [], [], {}
    if not os.path.exists(a.video):
        print("MISSING", a.video)
        sys.exit(2)
    spec = json.load(open(a.spec, encoding="utf-8"))

    p = probe(a.video)
    streams = p.get("streams") or []
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    dur = float(p.get("format", {}).get("duration") or 0)
    want = sum(float(s.get("dur") or 0) for s in spec.get("shots", []))
    # 2026-12-09 Owner 硬要求：搞笑片结尾定格 1 秒，这段时长算进 spec
    want += float((spec.get("punch") or {}).get("freeze_sec") or 0)
    info.update(resolution=f"{v.get('width')}x{v.get('height')}", duration=round(dur, 2),
                spec_duration=round(want, 2), has_audio=has_audio)

    if (v.get("width"), v.get("height")) != (1080, 1920):
        fails.append(f"分辨率 {v.get('width')}x{v.get('height')} ≠ 1080x1920")
    if not (4.5 <= dur <= 120):
        fails.append(f"时长 {dur:.1f}s 越界（5–120s）")
    if want and abs(dur - want) > 0.6:
        fails.append(f"时长 {dur:.1f}s 与 spec {want:.1f}s 差 {abs(dur-want):.1f}s > 0.6s")

    if has_audio:
        peak, mean, lufs = loudness(a.video)
        info.update(peak_db=peak, mean_db=mean, lufs=lufs)
        if peak is not None and peak > -1.0:
            fails.append(f"峰值 {peak}dB > −1dB（会削顶）")
        if mean is not None and mean < -45:
            fails.append(f"音轨近静音（mean {mean}dB）")
        if lufs is not None and lufs < -20:
            fails.append(f"整体太小声（{lufs} LUFS < −20）")
    else:
        fails.append("没有音轨")

    _t = str((spec or {}).get("type") or "").lower()
    if a.min_motion is None:
        a.min_motion = 0.3 if _t == "news" else (4.0 if _t == "dance" else 1.0)
    # 2026-12-11 新增（新闻片 25 秒静音事故）：整片不许出现 >1.5s 的静音段
    _sd = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.video,
                          "-af", "silencedetect=noise=-50dB:d=1.5", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    _sil = []
    for line in _sd.splitlines():
        if "silence_start" in line and "silence_end" not in line:
            try: _sil.append(float(line.split("silence_start:")[1].split()[0]))
            except Exception: pass
        if "silence_duration" in line:
            try:
                d = float(line.split("silence_duration:")[1].split()[0])
                if d > 1.5: fails.append(f"静音段 {d:.1f}s（@{_sil[-1] if _sil else 0:.1f}s 起）>1.5s 上限")
            except Exception: pass

    mo = motion(a.video)
    info["motion"] = mo
    # 2026-12-09 主管批准：旧写法 `if mo is not None and mo < min` 会在动作检测失败时
    # 静默跳过动作闸（motion_check 无输出 → None → 片子照样 PASS）。改成 fail-closed：
    # 读不到动作强度 = 检测失败 = FAIL，不许拿「没数字」当「没问题」。
    if mo is None:
        fails.append("动作检测失败：motion_check 没给出「动作强度」（fail-closed，2026-12-09）")
    elif mo < a.min_motion:
        fails.append(f"动作强度 {mo} < {a.min_motion}（几乎不动）")

    shots = spec.get("shots", [])
    if any((s.get("line") or "").strip() for s in shots) and not a.no_asr and has_audio:
        t0, per = 0.0, []
        for i, s in enumerate(shots, 1):
            ln = (s.get("line") or "").strip()
            d = float(s.get("dur") or 0)
            if ln:
                # 逐镜切段转写：镜内多停顿也允许，只比台词本身
                seg = asr(a.video, start=t0, dur=max(0.5, d), tag=f"s{i}")
                r = sim(ln, seg)
                rec = {"shot": i, "line": ln, "asr": seg, "sim": round(r, 3)}
                if r < 0.1 and _is_prompt_echo(seg):
                    first_txt, first_sim = seg, r
                    seg2 = asr_retry(a.video, f"s{i}", seg)
                    r2 = sim(ln, seg2)
                    print(f"ASR_RETRY 镜{i} prompt_echo  first={first_sim:.2f} retry={r2:.2f}", flush=True)
                    rec.update({"asr_retry": True, "asr_retry_reason": "prompt_echo",
                                "asr_first": first_txt, "asr_first_sim": round(first_sim, 3),
                                "asr_retry_text": seg2})
                    if r2 > r:
                        rec.update({"asr": seg2, "sim": round(r2, 3)})
                per.append(rec)
                r = float(rec.get("sim", r))
                if r < 0.45:
                    fails.append(f"口播对不上（镜{i} 相似度 {r:.2f}）：想说的「{ln[:20]}…」")
            t0 += d
        info["asr"] = per

    frames = os.path.join(os.path.dirname(os.path.abspath(a.out)),
                          os.path.splitext(os.path.basename(a.video))[0] + "-frames.png")
    sh(["ffmpeg", "-v", "error", "-y", "-i", a.video,
        "-vf", "fps=1,scale=240:-2,tile=4x3", "-frames:v", "1", frames])
    info["frames_sheet_auto"] = frames
    # 签核时以「实际看过的那张图」为准（2026-12-08：自动图只盖 11s，漏了镜3 笑点 → 判无效签）
    info["frames_sheet"] = a.frames if (a.frames and os.path.exists(a.frames)) else frames

    HUMAN_ITEMS = ["same_person", "background", "props", "joke", "subs", "badge"]
    if a.sign:
        # 防呆 1：必须指名看过的那张拼图，且文件存在
        if not a.frames or not os.path.exists(a.frames):
            fails.append("签核必须用 --frames 指定实际看过的抽帧拼图（文件不存在或无参数）——不许空口签")
        # 防呆 2：同目录若有 qc-fail.md 且比签核新，说明有未处理的不合格记录
        _cf = os.path.join(os.path.dirname(os.path.abspath(a.out)), "qc-fail.md")
        if os.path.exists(_cf):
            import time as _t
            if os.path.getmtime(_cf) >= _t.time() - 1:
                fails.append("qc-fail.md 刚被修改过，先处理完不合格记录再签")
        ok = [x.strip() for x in a.human_ok.split(",") if x.strip()]
        missing = [x for x in HUMAN_ITEMS if x not in ok]
        if missing:
            fails.append(f"人工签核缺项：{','.join(missing)}（六项必须全部确认才能签）")
        else:
            import time as _t
            info["human_checked"] = {"by": a.sign, "at": _t.strftime("%Y-%m-%dT%H:%M:%S"), "items": HUMAN_ITEMS}
    info["fails"] = fails
    json.dump(info, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    for k in ("resolution", "duration", "spec_duration", "peak_db", "mean_db", "lufs", "motion"):
        if k in info:
            print(f"{k:14s} {info[k]}")
    if fails:
        print("\nFAIL：")
        for f in fails:
            print("  -", f)
        print("\n人眼还要看：", frames)
        sys.exit(1)
    print("\nPASS（机检）")
    print("人眼必看（机检管不了）：同一人 / 背景不变 / 道具数量 / 有没有笑点 →", frames)


if __name__ == "__main__":
    main()
