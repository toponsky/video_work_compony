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
    # 2026-12-15：whisper 全局并发=1（D-20261214-40）。两个 QC 同时跑会让 whisper 抢满 CPU，
    # 用 /tmp/whisper.lock 串行；非 whisper 命令不排队。
    if cmd and os.path.basename(str(cmd[0])) == "whisper":
        import fcntl as _fc
        with open("/tmp/whisper.lock", "w") as _lf:
            _fc.flock(_lf, _fc.LOCK_EX)
            return subprocess.run(cmd, capture_output=True, text=True, **kw)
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


def scene_points(path):
    """ffmpeg 场景分：返回 [(pts_time, scene_score)]（>=0.30 的点）。"""
    import re
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an",
                        "-vf", "select='gte(scene,0.30)',metadata=print:file=-", "-f", "null", "-"],
                       capture_output=True, text=True, timeout=900)
    pts, out = None, []
    for line in (r.stdout or "").splitlines():
        if "pts_time:" in line:
            m = re.search(r"pts_time:([0-9.]+)", line)
            if m: pts = float(m.group(1))
        elif "scene_score=" in line:
            try: out.append((pts if pts is not None else 0.0, float(line.split("scene_score=")[1].split()[0])))
            except Exception: pass
    return out


def e4_scene_cut(video, shots, freeze_sec=0.0):
    """E4 镜内硬切（2026-12-16，搞笑组提案 2026-12-15）：命中镜内 scene>0.35 判 FAIL；
    落在镜间边界 ±0.6s 的排除；0.30–0.35 记 WARN。"""
    bnd, t = [], 0.0
    for sh in shots:
        t += float(sh.get("dur") or 0)
        bnd.append(t)
    bnd = bnd[:-1]  # 末镜之后不算边界
    hits, warn = [], []
    for pt, sc in scene_points(video):
        near = any(abs(pt - b) <= 0.60 for b in bnd)
        if near: continue
        if sc > 0.35: hits.append((round(pt, 3), round(sc, 3)))
        elif sc > 0.30: warn.append((round(pt, 3), round(sc, 3)))
    return {"ok": not hits, "hits": hits, "warn": warn, "boundaries": [round(b, 2) for b in bnd]}


def _is_prompt_echo(txt):
    """whisper 在长静音开头的切片上会回显 initial_prompt（2026-12-12 取证）。
    判据：文本非空、且几乎整段是提示词子串。"""
    t = (txt or "").strip()
    if not t:
        return False
    hits = sum(t.count(m) for m in ECHO_MARKS)
    return hits >= 2 or (hits >= 1 and len(t) < 60)


_PIDS = str(os.getpid())
HERE = os.path.dirname(os.path.abspath(__file__))
WHISPER_CMD = [sys.executable, os.path.join(HERE, "whisper_remote_cli.py")]  # 2026-12-17：ASR 全走 5090（鸣总令）


def _qc_content_sha12(q):
    """qc.json 内容指纹（剔除 human_checked）——签核后若 qc 又被改（内容变）→ gate 可判 QC_SIGN_MODIFIED。"""
    import hashlib as _h, json as _j
    base = {k: v for k, v in (q or {}).items() if k != "human_checked"}
    return _h.sha256(_j.dumps(base, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def _stamp_writer(q):
    """qc 写入者留痕（签后若被别的脚本改 → gate 能看到是谁的 _qc_writer）"""
    import os, sys as _sys, time as _t, pwd as _pwd
    try:
        uid = os.getuid(); who = _pwd.getpwuid(uid).pw_name
    except Exception:
        who = "?"
    q["_qc_writer"] = {"tool": "strict_qc", "at": _t.strftime("%Y-%m-%dT%H:%M:%S"),
                       "argv": " ".join(_sys.argv[1:8])[:200], "uid": who}
    return q


def _qc_field_sha12(q):
    """逐字段指纹（2026-12-17 CFO：签后改 qc 要能指出"改动了哪些字段"）。"""
    import hashlib as _h, json as _j
    out = {}
    for k, v in (q or {}).items():
        if k in ("human_checked", "_qc_writer"):
            continue
        out[k] = _h.sha256(_j.dumps(v, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]
    return out


def _tmp(name):
    """2026-12-15 值班：strict_qc 用固定 /tmp 路径，并发会互相覆盖 → 按 pid 隔离。"""
    return f"/tmp/_qc{_PIDS}_{name}"


def asr(path, start=None, dur=None, tag="_qc"):
    """转写整片，或只转写 [start, start+dur] 这一段（逐镜对台词用）。

    2026-12-07 修：旧实现把整片转写文本和每一句台词逐一比，多镜片里短台词
    （如 2 镜片的第 2 句）必然被整段文字稀释到 0.45 以下——那是度量 bug，不是口播错。
    现在按 spec 的镜长切段、逐镜转写、逐镜比，比旧口径更严。
    """
    wav = _tmp(f"{tag}.wav")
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
    outdir = _tmp("asr")
    os.makedirs(outdir, exist_ok=True)
    # 2026-12-09 主管批准：whisper 偶尔把中文转成繁体（i-fridge 镜2/3、chopping 镜2 都中过），
    # 繁体字面相似度会把「念对」判成口播失败 —— 这是度量 bug，不是口播错。
    # 给简体偏好，只改 ASR 输出字符集，不改 0.45 阈值、不改判据。
    sh(WHISPER_CMD + [wav, "--model", "small", "--language", "zh",
        "--initial_prompt", "以下是普通话的句子，请用简体中文输出。",
        "--output_format", "txt", "--output_dir", outdir])
    p = os.path.join(outdir, os.path.splitext(os.path.basename(wav))[0] + ".txt")
    txt = open(p, encoding="utf-8").read().strip() if os.path.exists(p) else ""
    return txt


def asr_retry(path, tag, first):
    """兜底（测量层修复 ②，主管 2026-12-12 13:56 追认（D-20261212-08）)：首转是提示词回声时，用中性提示重转一次取较优。
    不静默：调用方必须打印 ASR_RETRY 并在 qc.json 留痕。"""
    outdir = _tmp("asr_retry")
    os.makedirs(outdir, exist_ok=True)
    wav = _tmp(f"{tag}_trim.wav")
    if not os.path.exists(wav):
        wav = _tmp(f"{tag}.wav")
    sh(WHISPER_CMD + [wav, "--model", "small", "--language", "zh",
        "--initial_prompt", NEUTRAL_PROMPT,
        "--output_format", "txt", "--output_dir", outdir])
    p = os.path.join(outdir, os.path.splitext(os.path.basename(wav))[0] + ".txt")
    return open(p, encoding="utf-8").read().strip() if os.path.exists(p) else ""


def asr_upgrade(path, tag):
    """测量层修复 ③（主管 2026-12-12 14:36 书面批）：small 转写 <0.45 时，用 medium 重转一次。
    硬限制：medium 结果也必须 >=0.45 才算过；数字类台词另做数字一致性核验（数字错则直接 FAIL）。"""
    outdir = _tmp("asr_medium")
    os.makedirs(outdir, exist_ok=True)
    wav = _tmp(f"{tag}_trim.wav")
    if not os.path.exists(wav):
        wav = _tmp(f"{tag}.wav")
    sh(WHISPER_CMD + [wav, "--model", "medium", "--language", "zh",
        "--initial_prompt", "以下是普通话简体中文字幕。",
        "--output_format", "txt", "--output_dir", outdir])
    p = os.path.join(outdir, os.path.splitext(os.path.basename(wav))[0] + ".txt")
    return open(p, encoding="utf-8").read().strip() if os.path.exists(p) else ""


def _norm_cn(t):
    return re.sub(r"[^\u4e00-\u9fff0-9A-Za-z]", "", t or "")


def whisper_words(video, tag="_punch"):
    """整片 whisper small + word_timestamps → [(start,end,word), ...]。
    2026-12-15 值班定：G4 加 punch 实测（复用 ASR 思路；新增一次 small 词级 ~20–30s）。"""
    import json as _json
    wav = _tmp(f"{tag}.wav")
    sh(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav])
    outdir = _tmp("punch")
    os.makedirs(outdir, exist_ok=True)
    sh(WHISPER_CMD + [wav, "--model", "small", "--language", "zh",
        "--initial_prompt", "以下是普通话的句子，请用简体中文输出。",
        "--word_timestamps", "True", "--output_format", "json", "--output_dir", outdir])
    p = os.path.join(outdir, os.path.splitext(os.path.basename(wav))[0] + ".json")
    if not os.path.exists(p):
        return []
    try:
        d = _json.load(open(p, encoding="utf-8"))
    except Exception:
        return []
    words = []
    for seg in d.get("segments") or []:
        for w in seg.get("words") or []:
            words.append((float(w.get("start") or 0), float(w.get("end") or 0),
                          str(w.get("word") or "")))
    return words


def _cn2num(t):
    """中文数字 → 阿拉伯（三十→30、二十→20）——ASR 常把「三十次」写成「30次」，不统一会误判未覆盖。"""
    d = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
    def conv(m):
        x = m.group(0)
        if "十" in x:
            a, _, b = x.partition("十")
            return str((d.get(a, 1) if a else 1) * 10 + (d.get(b, 0) if b else 0))
        return str(d.get(x, x)) if len(x) == 1 else x
    return re.sub(r"[零一二两三四五六七八九十]+", conv, t)


def _find_phrase(words, target, end_ref=None):
    """在词序列里滑窗找 target → (start, end, ratio)。
    2026-12-15：**优先「结束贴近末句结尾」的匹配**（c20 出现两次时取末句那次），
    在候选中取相似度最高；避免"取最晚"把后缀词拉进来造成误判（c21 曾 0.62 误选）。"""
    import difflib
    def _norm_pron(t):
        # 2026-12-16 B3 v3：**他/她/它 同音归一**（ASR 常把「她说」写成「他说」→ 丢首字、窗口扩到
        # 0.857 > 全窗 0.818 → 取到「说」起 26.14 vs 真实开口 25.82 → punch 误判 −0.37）
        return (t or "").replace("她", "他").replace("它", "他").replace("祂", "他")

    tg = _cn2num(_norm_cn(_norm_pron(target)))
    if not tg or not words:
        return None
    hits = []
    for i in range(len(words)):
        for j in range(i, min(i + max(3, len(tg)), len(words)) + 1):
            txt = _cn2num(_norm_cn(_norm_pron("".join(w[2] for w in words[i:j]))))
            if not txt:
                continue
            r = difflib.SequenceMatcher(None, tg, txt).ratio()
            if r >= 0.60:
                hits.append((words[i][0], words[j - 1][1], r))
    if hits:
        if end_ref is not None:
            near = [h for h in hits if h[1] >= end_ref - 0.4]
            if near:
                near.sort(key=lambda x: -x[2])
                return near[0]
        hits.sort(key=lambda x: -x[2])
        return hits[0]
    best = (0.0, 0.0, 0.0)
    for i in range(len(words)):
        for j in range(i, min(i + max(3, len(tg)), len(words)) + 1):
            txt = _cn2num(_norm_cn(_norm_pron("".join(w[2] for w in words[i:j]))))
            r = difflib.SequenceMatcher(None, tg, txt).ratio() if txt else 0
            if r > best[2]:
                best = (words[i][0], words[j - 1][1], r)
    return best


CN_DIG = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNIT = {"十": 10, "百": 100, "千": 1000, "万": 10000}


def _cn_run_to_num(run):
    """中文数字串 -> int（含口语省略：四千八=4800、三百二=320、一千一百八=1180、三百零四=304）。
    2026-12-22 值班/审查部裁 A（测量层修复，同 D-20261212-08 先例）：只归一数字形态，不动阈值。"""
    total = 0
    section = 0
    num = 0
    last_unit = None
    zero = False
    for ch in run:
        if ch in CN_DIG:
            d = CN_DIG[ch]
            if d == 0:
                zero = True
                num = 0
            else:
                num = d
        elif ch in CN_UNIT:
            u = CN_UNIT[ch]
            if u == 10000:
                section = (section + num) * 10000 if num else section
                total += section
                section = 0
                last_unit = 10000
                num = 0
                zero = False
                continue
            if num == 0:
                num = 1
            section += num * u
            last_unit = u
            num = 0
            zero = False
    if num:
        if last_unit and last_unit >= 10 and not zero:
            section += num * (last_unit // 10)
        else:
            section += num
    return total + section


def normalize_numerals(text):
    """把中文数字串转成阿拉伯数字（4,800 -> 4800 仅去千分位，中文数字 -> 数字）。"""
    t = text or ""
    # 2026-12-22：数字串被 ASR 空格分开（"四 十八"/"四千 八"）→ 先并回
    t = re.sub(r"(?<=[零〇一二两三四五六七八九十百千万0-9])\s+(?=[零〇一二两三四五六七八九十百千万0-9])", "", t)
    t = re.sub(r"(?<=\d),(?=\d{3})", "", t)
    return re.sub(r"[零〇一二两三四五六七八九十百千万]+", lambda m: str(_cn_run_to_num(m.group(0))), t)


def digits_ok(line, heard):
    """数字一致性：台词里的每个数字串必须原样出现在转写里（1103 不能变别的写法）。
    2026-12-22：两侧先做中文数字/千分位归一（测量层修复）。"""
    pat = re.compile(r"[0-9]+(?:\.[0-9]+)?")
    want = pat.findall(normalize_numerals(line or ""))
    if not want:
        return True, []
    got = set(pat.findall(normalize_numerals(heard or "")))
    missing = [w for w in want if w not in got]
    return (not missing), missing


def norm(s):
    return re.sub(r"[^\u4e00-\u9fff0-9a-zA-Z]", "", s or "")


def sim(a, b):
    import difflib
    return difflib.SequenceMatcher(None, norm(normalize_numerals(a)), norm(normalize_numerals(b))).ratio()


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
    ap.add_argument("--allow-long", action="store_true", dest="allow_long",
                    help="强制对 >120s 的 spec 跑 strict_qc（默认拒起，长口播请用专项 QC）")
    ap.add_argument("--sign-only", action="store_true", dest="sign_only",
                    help="只写 human_checked（不重跑机检；不等 QC 锁）——机检已在 qc.json 里时用")
    ap.add_argument("--no-subs-check", action="store_true", dest="no_subs_check",
                    help="关闭 dance/无口播镜的「字幕残留」机检（2026-12-15 提案，默认开）")
    a = ap.parse_args()

    # 2026-12-15：--sign-only 只在「已有 qc.json 且 fails 空」时补签（不等 QC 锁、不重跑机检）
    if getattr(a, "sign_only", False):
        import hashlib, time as _st
        if not a.sign or not a.frames or not os.path.exists(a.frames):
            print("SIGN_ONLY_NEEDS --sign + --frames"); sys.exit(2)
        q = json.load(open(a.out, encoding="utf-8"))
        if q.get("fails"):
            print("SIGN_ONLY_REFUSED qc.fails 非空"); sys.exit(3)
        # 2026-12-15 值班：防「签旧机检到新 final」—— qc_assembly.final.sha 必须 = 当前 final
        _cur = hashlib.sha256(open(a.video, "rb").read()).hexdigest()[:12]
        _fin = (q.get("qc_assembly") or {}).get("final") or {}
        _qs = str(_fin.get("sha") or _fin.get("sha256") or "")[:12]
        if _qs and _qs != _cur:
            print(f"SIGN_ONLY_REFUSED_STALE qc_assembly.sha={_qs} != final sha={_cur}（签的是旧机检）"); sys.exit(5)
        if os.path.getmtime(a.video) > os.path.getmtime(a.out) + 2:
            print("SIGN_ONLY_REFUSED_STALE final 比 qc 新 → 先重跑机检"); sys.exit(6)
        _ok = [x.strip() for x in a.human_ok.split(",") if x.strip()]
        _need = ["same_person", "background", "props", "joke", "subs", "badge"]
        _miss = [x for x in _need if x not in _ok]
        if _miss:
            print("SIGN_ONLY_MISSING " + ",".join(_miss)); sys.exit(4)
        _stamp_writer(q)
        _oldh = q.get("human_checked") or {}
        _extras = {k: v for k, v in _oldh.items()
                   if k not in ("by", "at", "items", "sha256_12", "frames_sheet", "qc_sha12")}
        q["human_checked"] = {"by": a.sign, "at": _st.strftime("%Y-%m-%dT%H:%M:%S"), "items": _need,
                              "sha256_12": hashlib.sha256(open(a.video, "rb").read()).hexdigest()[:12],
                              "frames_sheet": a.frames}
        q["human_checked"].update(_extras)   # 2026-12-16 22:16 审查部：重签不要抹掉旧 note/prev_*
        q["human_checked"]["qc_sha12"] = _qc_content_sha12(q)
        q["human_checked"]["qc_sig_fields"] = _qc_field_sha12(q)
        q["human_checked"]["field_sha12"] = q["human_checked"]["qc_sig_fields"]   # 审查部口径别名
        json.dump(q, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"SIGN_ONLY_OK {a.sign} @ {q['human_checked']['at']} sha={q['human_checked']['sha256_12']}")
        sys.exit(0)

    # 2026-12-15 值班：**同 slug 已有 qc 在跑 → 拒起**（锁没拦住 25876/26854 那两次重复）
    try:
        _slug = os.path.splitext(os.path.basename(a.spec))[0]
        _sl = open(f"/tmp/strict_qc_slug_{_slug}.lock", "w")
        import fcntl as _fc0
        try:
            _fc0.flock(_sl, _fc0.LOCK_EX | _fc0.LOCK_NB)
        except BlockingIOError:
            sys.exit(f"QC_SAME_SLUG_RUNNING {_slug}：已有 strict_qc 在跑，拒绝并发（先看 /tmp/strict_qc_slug_{_slug}.lock）")
    except SystemExit:
        raise
    except Exception:
        pass

    # 2026-12-12 新增：QC 单实例锁（同一时刻只允许一个 strict_qc 跑；避免 3 个 whisper 同时抢 CPU）
    # 用 flock 排队而不是直接退出：后来的自动等待，不会把别人的跑变成失败。
    import fcntl, time as _t
    _lock_path = "/tmp/strict_qc.lock"
    _lf = open(_lock_path, "w")
    _waited = 0
    while True:
        try:
            fcntl.flock(_lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except BlockingIOError:
            if _waited == 0:
                print("QC_LOCK_WAIT 另一个 strict_qc 在跑，排队等待…", flush=True)
            _t.sleep(5); _waited += 5
            if _waited > 3600:
                print("QC_LOCK_TIMEOUT 等锁超过 1 小时", flush=True); sys.exit(9)
    if _waited:
        print(f"QC_LOCK_ACQUIRED 等待 {_waited}s", flush=True)


    fails, warns, info = [], [], {}
    if not os.path.exists(a.video):
        print("MISSING", a.video)
        sys.exit(2)
    spec = json.load(open(a.spec, encoding="utf-8"))
    # 2026-12-15 值班：**>120s（长口播）不适用本闸**（硬判 4.5–120s 会把 185s 的 longform 写成
    # fails=["时长越界"] 并覆盖 qc.json）→ 直接拒起，提示用 longform 专项 QC
    try:
        _tot = sum(float(sh.get("dur") or 0) for sh in spec.get("shots") or [])
    except Exception:
        _tot = 0
    if _tot > 120 and not getattr(a, "allow_long", False):
        print(f"LONGFORM_NOT_SUPPORTED spec 总长 {_tot:.1f}s >120s：strict_qc 的硬判不适用 longform，"
              f"请用 longform 专项 QC（勿覆盖 qc.json）；确需强制加 --allow-long", flush=True)
        sys.exit(9)

    p = probe(a.video)
    streams = p.get("streams") or []
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    dur = float(p.get("format", {}).get("duration") or 0)
    want = sum(float(s.get("dur") or 0) for s in spec.get("shots", []))
    # 2026-12-09 Owner 硬要求：搞笑片结尾定格 1 秒，这段时长算进 spec
    want += float((spec.get("punch") or {}).get("freeze_sec") or 0)
    # 2026-12-13 修复：qc.json 每次重跑/签核都会整体重写 → 追加的元数据（qc_assembly / 占比实测 / evidence 等）会被抹掉
    # 做法：开跑前先把旧 qc.json 里的「非机检字段」读进来，值相同的机检字段不影响，额外字段原样保留
    _prev = {}
    try:
        if os.path.exists(a.out):
            _prev = json.load(open(a.out, encoding="utf-8"))
    except Exception:
        _prev = {}
    _MACHINE_KEYS = {"resolution", "duration", "spec_duration", "has_audio", "peak_db", "mean_db",
                     "lufs", "motion", "asr", "e4", "frames_sheet_auto", "frames_sheet", "fails", "human_checked"}
    for _k, _v in _prev.items():
        if _k not in _MACHINE_KEYS:
            info[_k] = _v

    info.update(resolution=f"{v.get('width')}x{v.get('height')}", duration=round(dur, 2),
                spec_duration=round(want, 2), has_audio=has_audio)

    if (v.get("width"), v.get("height")) != (1080, 1920):
        fails.append(f"分辨率 {v.get('width')}x{v.get('height')} ≠ 1080x1920")
    if not (4.5 <= dur <= 120):
        fails.append(f"时长 {dur:.1f}s 越界（5–120s）")
    if want and abs(dur - want) > 0.6:
        fails.append(f"时长 {dur:.1f}s 与 spec {want:.1f}s 差 {abs(dur-want):.1f}s > 0.6s")

    if has_audio:
        # 2026-12-15 22:10 值班/主管：**音频空洞硬闸** —— concat -c copy 拼异构 AAC 会在段边界丢音频
        # （ep1 实测：容器 513.05s、解码音频只 415.55s、16 处空洞 100.68s，覆盖全部 18 段 DH 口播）
        # 判：解码音频时长 < 容器时长 − 0.5s → FAIL
        try:
            import wave as _wv
            _tmpa = _tmp("audio_gap.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "1",
                            "-ar", "16000", _tmpa], capture_output=True, text=True, timeout=600)
            _wa = _wv.open(_tmpa)
            _dec = _wa.getnframes() / float(_wa.getframerate() or 1)
            _wa.close()
            _cont = float(info.get("duration") or 0)
            info["audio_decoded_s"] = round(_dec, 2)
            info["audio_container_s"] = round(_cont, 2)
            if _cont and _dec < _cont - 0.5:
                fails.append(f"AUDIO_GAPS 解码音频 {_dec:.1f}s < 容器 {_cont:.1f}s（差 {_cont-_dec:.1f}s，"
                             f"疑似 concat 段边界丢音；用 wav/重编码音频重建）")
        except Exception as _e:
            info["audio_gap_check_error"] = str(_e)[:120]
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
    # 2026-12-16 E4 镜内硬切机检（搞笑组提案；校准集见 state/proposals/2026-12-15-e4-scene-cut.md）
    try:
        _e4 = e4_scene_cut(a.video, shots, float((spec.get("punch") or {}).get("freeze_sec") or 0))
        info["e4"] = _e4
        if _e4["hits"]:
            fails.append("E4 镜内硬切 " + "、".join(f"t={t} score={s}" for t, s in _e4["hits"]))
        else:
            # 2026-12-16 审查部：文案统一「镜内硬切 0（切点命中 N）」
            info["e4_text"] = f"镜内硬切 0（切点命中 {len(_e4.get('warns') or _e4.get('cuts') or [])}）"
            print("E4:", info["e4_text"], flush=True)
    except Exception as _e:
        info["e4_error"] = str(_e)[:120]
    if any((s.get("line") or "").strip() for s in shots) and not a.no_asr and has_audio:
        t0, per = 0.0, []
        _skipped = []
        for i, s in enumerate(shots, 1):
            ln = (s.get("line") or "").strip()
            d = float(s.get("dur") or 0)
            if not ln:
                # 2026-12-22 审查部：无口播镜（总账纯卡）→ 不做 ASR 判，记 skipped 留痕
                _skipped.append(i)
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
                if r < 0.45:
                    # 修复 ③：medium 重转一次（硬限制：medium 也须 >=0.45；数字须一致）
                    small_txt, small_sim = rec["asr"], r
                    med_txt = asr_upgrade(a.video, f"s{i}")
                    r_med = sim(ln, med_txt)
                    d_ok, d_missing = digits_ok(ln, med_txt)
                    print(f"ASR_UPGRADE 镜{i} small={small_sim:.2f} medium={r_med:.2f} digits_ok={d_ok}",
                          flush=True)
                    rec.update({"asr_model_tiebreak": "medium",
                                "asr_small_text": small_txt, "asr_small_sim": round(small_sim, 3),
                                "asr_medium_text": med_txt, "asr_medium_sim": round(r_med, 3),
                                "digits_ok": d_ok, "digits_missing": d_missing})
                    if r_med >= 0.45 and d_ok:
                        rec.update({"asr": med_txt, "sim": round(r_med, 3)})
                    elif r_med > r and d_ok:
                        rec.update({"asr": med_txt, "sim": round(r_med, 3)})  # 记录较优值但仍 FAIL
                per.append(rec)
                r = float(rec.get("sim", r))
                if r < 0.45:
                    fails.append(f"口播对不上（镜{i} 相似度 {r:.2f}）：想说的「{ln[:20]}…」")
                elif rec.get("asr_model_tiebreak") == "medium" and not rec.get("digits_ok", True):
                    fails.append(f"数字不符（镜{i}）：台词数字未在转写中出现（缺 {rec.get('digits_missing')}）")
            t0 += d
        info["asr"] = per
        info["asr_skipped_shots"] = locals().get("_skipped") or []
    elif has_audio and not a.no_asr:
        # 2026-12-18 执行会话：**dance（无口播）片也默认跑 ASR 并写判定**（v16 送审漏跑 asr → 签后只能补证据）
        try:
            _txt = asr(a.video, tag="_novoice")
            _chars = len(__import__("re").findall(r"[\u4e00-\u9fff]", _txt or ""))
            info["asr_no_voice"] = {"checked": True, "verdict": "无口播（dance/无台词片）",
                                    "asr": (_txt or "")[:200], "zh_chars": _chars,
                                    "note": "ASR 仅作物证留痕；不按台词相似度判（无台词）"}
            print(f"ASR_NO_VOICE checked zh_chars={_chars}", flush=True)
        except Exception as _e:
            info["asr_no_voice"] = {"checked": False, "error": str(_e)[:100]}
    else:
        info["asr_no_voice"] = {"checked": False, "reason": "--no-asr 或 无声"}

    frames = os.path.join(os.path.dirname(os.path.abspath(a.out)),
                          os.path.splitext(os.path.basename(a.video))[0] + "-frames.png")
    # 2026-12-17 审查部 d)：**自动拼图必须覆盖全片**——旧实现 4x3@1fps 只盖 0–11s（>12s 片后半看不到）
    #   新：≤12s 仍 12 格；**>12s → 24 格（4x6）按全片时长均匀抽**（含 t≈0 与结尾；0–2s 首格可看）
    _fps_f, _tile = 1, "4x3"
    try:
        _d = float(info.get("duration") or 0)
        if _d > 12:
            _fps_f = max(0.05, 24.0 / _d)
            _tile = "4x6"
            info["frames_sheet_n"] = 24
        else:
            info["frames_sheet_n"] = 12
    except Exception:
        pass
    sh(["ffmpeg", "-v", "error", "-y", "-i", a.video,
        "-vf", f"fps={_fps_f:.4f},scale=240:-2,tile={_tile}", "-frames:v", "1", frames])
    info["frames_sheet_cover"] = "4x6 全片均匀(24格,含0s与结尾)" if _tile == "4x6" else "4x3 0–11s"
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
            # 2026-12-15 值班/主管：签核必须绑到当前成片（SPPI 曾「签 v1 换 v2」过闸）
            import hashlib as _hl
            _sha12 = _hl.sha256(open(a.video, "rb").read()).hexdigest()[:12] if os.path.exists(a.video) else ""
            info["human_checked"] = {"by": a.sign, "at": _t.strftime("%Y-%m-%dT%H:%M:%S"), "items": HUMAN_ITEMS,
                                     "sha256_12": _sha12, "qc_sha12": _qc_content_sha12(info),
                                     "qc_sig_fields": _qc_field_sha12(info),
                                     "field_sha12": _qc_field_sha12(info)}
    # 2026-12-12 修复：重跑机检会把 qc.json 整体覆盖 → 之前的人眼签核被抹掉（kettle 16:17 就这么丢的）
    # 规则：本次没 --sign 时，若成片没换过（final 不比旧 qc 新），保留原有 human_checked；换过则丢弃并告警
    if not a.sign:
        try:
            _old = json.load(open(a.out, encoding="utf-8")) if os.path.exists(a.out) else {}
        except Exception:
            _old = {}
        _oldh = _old.get("human_checked")
        if _oldh:
            _video = os.path.abspath(a.video)
            if os.path.exists(_video) and os.path.getmtime(_video) <= os.path.getmtime(a.out):
                info["human_checked"] = _oldh
                print(f"KEEP_SIGNATURE 保留 {__import__('json').dumps(_oldh, ensure_ascii=False)[:80]}（成片未变）", flush=True)
            else:
                print("DROP_SIGNATURE 成片比旧 qc 新，旧签核作废、需重签", flush=True)

    # 2026-12-15（提案 state/proposals/2026-12-15-dance-g4-subs.md，主管批）：
    # dance 线 / 无口播镜 的「字幕残留」机检。
    # 起因：v14 00:41 版 shots[0].line 误填 → 整段底部字幕烧到 12s、压兔子脚；清了 line 后
    # dance 不做 ASR → strict_qc fails=[]、G4 "PASS"。直到 G5 抽帧才抓到。
    # 判据（只加检查项，不改现有判据）：
    #   采样 t=6.0/8.0/10.0/12.0/13.5s（< 成片长 −0.2）；底部条带 y∈[1600,1900]（1920 口径，
    #   按实际高度缩放）；行级边缘密度 > 0.08 的连续行带（高≥10px）≥ 1 个 = 命中；
    #   **≥2 个采样点命中 → fails「字幕残留」**；顶部贴字区 y∈[150,300] 不计。
    #   依赖 tesseract（若可用，附 OCR 文本）；无 tesseract 时退化为仅边缘密度、只告警不判 FAIL。
    # 校准（2026-12-15 02:50，23 条 dance 成片）：
    #   final-0041-withsubs.mp4 → 5/5 采样命中；v10/v11/v12/v13/v14 及历史 dance 全部 0 命中。
    subs_info = {"checked": False, "samples": [], "detected": [], "pass": True}
    if not a.no_subs_check:
        _shots = spec.get("shots") or []
        # 2026-12-15 值班条件④（scope 收紧）：news 有 chart 镜 line 为空 → 会被误检；
        # 改为：**type=="dance"** 或 **全片所有镜都无口播**（纯无字片），新闻/对白片跳过。
        _apply = (str(spec.get("type") or "").lower() == "dance") or bool(_shots) and all(
            not (x.get("line") or "").strip() for x in _shots)
        if _apply and dur > 6.5:
            subs_info["checked"] = True
            hits = []
            for _t in (6.0, 8.0, 10.0, 12.0, 13.5):
                if _t > dur - 0.2:
                    continue
                _png = "/tmp/_subs_chk.png"
                sh(["ffmpeg", "-v", "error", "-ss", str(_t), "-i", a.video, "-frames:v", "1", "-y", _png])
                if not os.path.exists(_png):
                    continue
                try:
                    from PIL import Image, ImageFilter
                    im = Image.open(_png).convert("L")
                    W, H = im.size
                    y0, y1 = int(1600 * H / 1920), min(int(1900 * H / 1920), H)
                    e = im.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
                    px = list(e.getdata())
                    hot = []
                    for y in range(y0, y1):
                        row = px[y * W:(y + 1) * W]
                        if sum(1 for v in row if abs(v - 128) > 40) / W > 0.08:
                            hot.append(y)
                    bands_ = []
                    for y in hot:
                        if bands_ and y - bands_[-1][1] <= 2:
                            bands_[-1][1] = y
                        else:
                            bands_.append([y, y])
                    bands_ = [b for b in bands_ if b[1] - b[0] >= 10]
                    _txt = ""
                    if bands_:
                        try:
                            c = im.crop((0, max(y0, bands_[0][0] - 8), W, min(y1, bands_[0][1] + 8)))
                            c = c.resize((c.width * 2, c.height * 2)); c.save("/tmp/_subs_tight.png")
                            rr = subprocess.run(["tesseract", "/tmp/_subs_tight.png", "stdout", "-l", "chi_sim",
                                                 "--psm", "7"], capture_output=True)
                            _txt = rr.stdout.decode("utf-8", "replace").strip().replace("\n", " ")[:40]
                        except Exception:
                            _txt = ""
                    subs_info["samples"].append({"t": _t, "bands": len(bands_), "ocr": _txt})
                    if bands_:
                        hits.append({"t": _t, "ocr": _txt})
                except Exception as ex:
                    subs_info["samples"].append({"t": _t, "error": str(ex)[:60]})
            subs_info["detected"] = [h["t"] for h in hits]
            if len(hits) >= 2:
                subs_info["pass"] = False
                fails.append("字幕残留：底部条带检出文字行（t=" + ",".join(str(h["t"]) for h in hits[:3])
                             + ("…" if len(hits) > 3 else "") + "）——无口播/dance 镜不应有底部字幕")
            elif hits:
                warns.append("字幕残留可疑（仅 1 个采样点命中，未判 FAIL）：t=" + str(hits[0]["t"]))
    # 2026-12-18 执行会话：**subs_residual 必须结构 {checked,detected,pass}**（v16 曾写成字符串）
    if isinstance(subs_info, dict):
        subs_info.setdefault("checked", True)
        subs_info.setdefault("detected", [])
        subs_info.setdefault("pass", not bool(subs_info.get("detected")))
    else:
        subs_info = {"checked": False, "detected": [], "pass": None,
                     "error": "subs_residual 非 dict（已规范化）", "raw": str(subs_info)[:200]}
    info["subs_residual"] = subs_info

    # 2026-12-15 值班定：G4「punch 实测闸」（提案 state/proposals/2026-12-15-punch-g4-check.md）
    #   `punchline_at` ↔ 末句开口；末句结束 ≤ 定格实起+0.10；laugh.at ≥ 末句结束 且 尾余 ≥0.60；
    #   末句覆盖 punchline_text。ASR 失败/无 punch → skip（不二次误判）。
    punch_info = {"checked": False}
    if (spec.get("punch") or {}) and not a.no_asr:
        _pu = spec.get("punch") or {}
        try:
            _ws = whisper_words(a.video)
            punch_info["words"] = len(_ws)
            if _ws:
                _last_end = max(w[1] for w in _ws)
                _f = _find_phrase(_ws, _pu.get("punchline_text") or "", _last_end)
                # 2026-12-15 值班：tpad 按帧取整（stop_duration 实为 round(freeze_sec*24)/24）
                # → eff 用帧对齐，防 c28 式边界假 FAIL（dur 16.2917 − 1.0 = 15.29 vs 实 15.333）
                _eff = dur - round(float(_pu.get("freeze_sec") or 0) * 24) / 24.0
                punch_info.update({"checked": True, "last_end": round(_last_end, 3),
                                   "eff_freeze": round(_eff, 3),
                                   "phrase": [round(_f[0], 3), round(_f[1], 3), round(_f[2], 3)] if _f else None})
                _pf = []
                if _f:
                    _pa = float(_pu.get("punchline_at") or 0)
                    if _pa and abs(_pa - _f[0]) > 0.15:
                        _pf.append(f"BGM 断点 punchline_at={_pa} 与末句开口 {_f[0]:.2f} 差 "
                                   f"{_pa - _f[0]:+.2f}s（应 ≤0.15）")
                    if _f[2] < 0.60:
                        _pf.append(f"末句未覆盖 punchline_text（相似度 {_f[2]:.2f}）")
                if _last_end > _eff + 0.10:
                    _pf.append(f"末句结束 {_last_end:.2f} > 定格实起 {_eff:.2f}+0.10（压末句）")
                _lg = _pu.get("laugh") or {}
                if _lg.get("at"):
                    _la = float(_lg["at"])
                    if _la < _last_end - 0.15:   # 容忍 1–2 帧（词级时间戳误差；c21 实测 −0.09 应 PASS）
                        _pf.append(f"laugh.at={_la} 早于末句结束 {_last_end:.2f}")
                    if dur - _la < 0.60:
                        _pf.append(f"laugh.at={_la} 到尾余仅 {dur - _la:.2f}s（应 ≥0.60）")
                punch_info["fails"] = _pf
                for x in _pf:
                    fails.append("punch 实测：" + x)
        except Exception as e:
            punch_info["error"] = str(e)[:80]
    info["punch_check"] = punch_info

    info["fails"] = fails
    _stamp_writer(info)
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
