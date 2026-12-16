#!/usr/bin/env python3
"""ASR 远程客户端：把音频送到 5090 主机（192.168.178.104，Windows）的 faster-whisper(CPU) 上转写。

用法：
  python3 scripts/asr_remote.py --input <video|audio> [--start 0 --dur 5] [--out x.json]
  python3 scripts/asr_remote.py --input v.mp4 --text-only        # 只打印文本
  from asr_remote import transcribe; r = transcribe("a.mp4")     # r["segments"] / r["text"]

约定（2026-12-17 鸣总令）：**ASR 全部在 5090 主机 CPU 上做，不在 Mac mini 上跑 whisper**。
--model 默认 medium（large-v3 实测在本频道口播上更差：前 60s 幻觉、更慢 3×，勿作日常）。
"""
import argparse, json, os, re, subprocess, sys, tempfile, time, uuid

HOST = os.environ.get("ASR_HOST", "liuyi@192.168.178.104")
ASR_HTTP = os.environ.get("ASR_HTTP", "http://192.168.178.104:8765")
WIN_PY = os.environ.get("ASR_WIN_PY", r"D:\Comfy_UI\python_embeded\python.exe")
WIN_DIR = os.environ.get("ASR_WIN_DIR", "D:/asr")


def _sh(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def _extract(src, start=None, dur=None, dst=None):
    dst = dst or f"/tmp/asr_{uuid.uuid4().hex[:8]}.wav"
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if start is not None:
        cmd += ["-ss", f"{max(0.0, float(start)):.3f}"]
    if dur is not None:
        cmd += ["-t", f"{float(dur):.3f}"]
    cmd += ["-i", src, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", dst]
    _sh(cmd)
    return dst


def transcribe(path, start=None, dur=None, model="medium", threads=24, beam=5, ct="int8", lang="zh"):
    """返回 dict: {text, segments[{start,end,text}], audio_s, asr_s, model, ...}"""
    wav = _extract(path, start, dur, dst=f"/tmp/asr_{uuid.uuid4().hex[:8]}.wav")
    # 优先走常驻 HTTP 服务（模型常驻，无需每次加载）；服务不在 → 回退 ssh
    try:
        import urllib.request
        url = f"{ASR_HTTP}/asr?beam={beam}&lang={lang}"
        req = urllib.request.Request(url, data=open(wav, "rb").read(), headers={"Content-Type": "audio/wav"})
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=1800) as resp:
            r = json.loads(resp.read().decode("utf-8"))
        if r.get("ok"):
            r["wall_s"] = round(time.time() - t0, 1); r["host"] = ASR_HTTP + " (http)"
            return r
    except Exception as e:
        print(f"[asr_remote] http failed ({type(e).__name__}: {e}) → fallback ssh", file=sys.stderr)
    tag = uuid.uuid4().hex[:8]
    rwav = f"{WIN_DIR}/jobs/{tag}.wav"
    rjson = f"{WIN_DIR}/jobs/{tag}.json"
    tj = f"/tmp/asr_{tag}.json"
    t0 = time.time()
    try:
        _sh(["scp", "-q", "-o", "BatchMode=yes", wav, f"{HOST}:{rwav}"])
        cmd = (f'"{WIN_PY}" {WIN_DIR}/asr_cli.py --wav "{rwav}" --out "{rjson}" '
               f'--model {model} --ct {ct} --threads {threads} --beam {beam} --lang {lang}')
        _sh(["ssh", "-o", "BatchMode=yes", HOST, cmd])
        _sh(["scp", "-q", "-o", "BatchMode=yes", f"{HOST}:{rjson}", tj])
        r = json.load(open(tj, encoding="utf-8"))
        r["text"] = "".join(s["text"] for s in r["segments"])
        r["wall_s"] = round(time.time() - t0, 1)
        r["host"] = HOST
        return r
    finally:
        for f in (wav, tj):
            try: os.remove(f)
            except OSError: pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--start", type=float, default=None)
    ap.add_argument("--dur", type=float, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--model", default="medium")
    ap.add_argument("--threads", type=int, default=24)
    ap.add_argument("--beam", type=int, default=5)
    ap.add_argument("--ct", default="int8")
    ap.add_argument("--text-only", action="store_true")
    a = ap.parse_args()
    r = transcribe(a.input, a.start, a.dur, a.model, a.threads, a.beam, a.ct)
    if a.out:
        json.dump(r, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.text_only:
        print(r["text"])
    else:
        print(f"ASR_OK audio={r['audio_s']}s asr={r['asr_s']}s segs={len(r['segments'])} wall={r['wall_s']}s model={r['model']}/{r['compute']}/{r['threads']}th")
        for s in r["segments"][:5]:
            print(f"  {s['start']}-{s['end']} {s['text']}")


if __name__ == "__main__":
    main()
