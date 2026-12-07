#!/usr/bin/env python3
"""漫剧配音：按 spec 逐句调 RunningHub 的 MiniMax TTS，输出 48k 单声道 wav。

为什么不用 IndexTTS：漫剧三个角色要有三把不同的嗓子，MiniMax 的预设音色天然区分，
且带 emotion 参数；IndexTTS 是零样本克隆，两个女角色容易听起来是同一个人。

用法：
  python3 scripts/manju_tts.py content/day18/m-ep01-final.json --style A
产物：content/output/manju-ep01/<style>/vo/vXX.wav（已存在则跳过）
"""
import argparse, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RH = os.path.expanduser("~/.agents/skills/runninghub/scripts/runninghub.py")
ENDPOINT = "rhart-audio/text-to-audio/speech-02-hd"

# 角色 → 音色（Owner 2026-12-02 选定：知微 Calm / 柳氏 Wise / 知柔 Lively）
VOICE = {"zhiwei": "Calm_Woman", "liushi": "Wise_Woman", "zhirou": "Lively_Girl",
         "shenfu": "Wise_Woman"}
# 逐镜情绪（MiniMax 支持 happy/sad/angry/fearful/disgusted/surprised/neutral）
EMOTION = {
    2: "happy", 3: "neutral", 4: "happy", 5: "angry", 6: "happy",
    8: "angry", 9: "happy", 10: "angry", 12: "neutral", 15: "angry",
    16: "surprised", 17: "fearful", 18: "angry",
}


def sh(cmd, timeout=600):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--style", default="A")
    ap.add_argument("--speed", default="0.95")
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding="utf-8"))
    outdir = os.path.join(ROOT, "content", "output", "manju-ep01", a.style, "vo")
    os.makedirs(outdir, exist_ok=True)
    raised = 0
    for s in spec["shots"]:
        line = (s.get("line") or "").strip()
        if not line:
            continue
        i = s["i"]
        wav = os.path.join(outdir, f"v{i:02d}.wav")
        if os.path.exists(wav) and os.path.getsize(wav) > 2000:
            print(f"  s{i:02d} 已有，跳过", flush=True)
            continue
        vid = VOICE.get(s.get("who") or "zhiwei", "Calm_Woman")
        emo = EMOTION.get(i, "neutral")
        mp3 = f"/tmp/tts_{a.style}_{i:02d}.mp3"
        r = sh([sys.executable, RH, "-e", ENDPOINT, "-p", line,
                "--param", f"voice_id={vid}", "--param", f"emotion={emo}",
                "--param", f"speed={a.speed}", "--output", mp3])
        if not os.path.exists(mp3):
            print(f"  s{i:02d} TTS 失败：{(r.stdout or r.stderr)[-160:]}", flush=True)
            continue
        c = sh(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", "48000", "-ac", "1", wav])
        print(f"  s{i:02d} {vid}/{emo} -> {wav} ({os.path.getsize(wav)//1024}KB)", flush=True)
        raised += 1
    print(f"完成，新增 {raised} 句")


if __name__ == "__main__":
    main()
