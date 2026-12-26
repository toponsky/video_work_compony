#!/usr/bin/env python3
# 23:30 夜班（17db9628）: 集4 / 集8 VO 10 条（VoxCPM2 本地 TTS，逐句按说话人，拼轨 ≤3.0s/镜）
# owner: 夜班（裁 23:36 授权：VO 本地 TTS 非 pro）；输出 content/output/<slug>/vo/s0X.wav + vo/raw/
import json, os, subprocess, sys, time, wave, glob

ROOT = "/Users/yimingliu/视频翻拍公司"
VOX = os.path.expanduser("~/.agents/skills/voxcpm/scripts/voxcpm_tts.py")
REF = {"m": os.path.join(ROOT, "assets/voices/boss.wav"), "f": os.path.join(ROOT, "assets/voices/woman-tight.wav")}
SEED = {"m": 42, "f": 43}
EPISODES = {
 "20261227-remake-lovevs15": [  # 集4 相亲 15s
   [("f","俺叫小芳。"),("m","俺叫大壮。"),("f","中。")],
   [("f","房有吗？"),("m","有。"),("f","车呢？"),("m","有。"),("f","存款？"),("m","有。")],
   [("f","彩礼多少？"),("m","三十万。"),("f","那你带啥？"),("m","我。")],
   [("f","你这条件还相亲？"),("m","我问你。")],
   [("f","先说好，我入赘你家。")],
 ],
 "20261227-remake-lovevs15-work": [  # 集8 上班 15s
   [("m","老板好。"),("f","来啦？坐。"),("m","嗯。")],
   [("f","会加班吗？"),("m","会。"),("f","没加班费呢？"),("m","会。")],
   [("f","干三个岗？"),("m","能。"),("f","周末随叫随到？"),("m","能。")],
   [("f","那行。"),("m","那我问一句？"),("f","问。")],
   [("m","先说好，我是来辞职的。")],
 ],
}
def dur(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode().strip())

def tts(text, voice, out):
    if os.path.exists(out) and os.path.getsize(out) > 1000:
        return
    cmd = ["python3", VOX, "--text", text, "--ref", REF[voice], "--out", out,
           "--model", "VoxCPM2", "--seed", str(SEED[voice]), "--steps", "10", "--timeout", "900"]
    for attempt in (1,2,3):
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=960)
        if os.path.exists(out) and os.path.getsize(out) > 1000:
            return
        print(f"  RETRY {attempt} {os.path.basename(out)}: {(r.stdout+r.stderr)[-200:]}", flush=True)
        time.sleep(5)
    raise SystemExit(f"TTS FAILED {out}")

def make_silence(sec, path):
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t",str(sec),"-c:a","pcm_s16le",path], check=True)

def main():
    log = {}
    sil = "/tmp/lv15_sil.wav"; make_silence(0.08, sil)
    for slug, shots in EPISODES.items():
        base = os.path.join(ROOT, "content/output", slug, "vo")
        raw = os.path.join(base, "raw"); os.makedirs(raw, exist_ok=True)
        log[slug] = []
        for i, segs in enumerate(shots, 1):
            seg_files = []
            for j, (v, text) in enumerate(segs, 1):
                out = os.path.join(raw, f"s{i:02d}-{j:02d}-{v}.wav")
                t0 = time.time()
                tts(text, v, out)
                seg_files.append((out, v, text))
                print(f"[{slug}] s{i} seg{j} {v} '{text}' {dur(out):.3f}s ({time.time()-t0:.0f}s)", flush=True)
            # concat with 0.08s gaps
            lst = os.path.join(raw, f"s{i:02d}.list.txt")
            with open(lst, "w") as f:
                for k, (p, v, t) in enumerate(seg_files):
                    if k: f.write(f"file '{sil}'\n")
                    f.write(f"file '{p}'\n")
            rawmix = os.path.join(raw, f"s{i:02d}.mix.wav")
            subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-ar","48000","-ac","1","-c:a","pcm_s16le",rawmix], check=True)
            d = dur(rawmix)
            out = os.path.join(base, f"s{i:02d}.wav")
            atempo = 1.0
            if d > 2.95:
                atempo = min(1.35, d / 2.90)
                subprocess.run(["ffmpeg","-v","error","-y","-i",rawmix,"-filter:a",f"atempo={atempo:.4f}","-ar","48000","-ac","1","-c:a","pcm_s16le",out], check=True)
            else:
                subprocess.run(["ffmpeg","-v","error","-y","-i",rawmix,"-ar","48000","-ac","1","-c:a","pcm_s16le",out], check=True)
            d2 = dur(out)
            log[slug].append({"shot": i, "segs": [{"voice": v, "text": t, "file": os.path.basename(p), "dur": round(dur(p),3)} for p,t,v in [(x[0],x[2],x[1]) for x in seg_files]], "raw_total": round(d,3), "atempo": round(atempo,4), "final": round(d2,3), "over3s": d2 > 3.0})
            print(f"== [{slug}] s{i:02d}: raw {d:.3f}s atempo {atempo:.3f} -> final {d2:.3f}s {'!!OVER' if d2>3.0 else ''}", flush=True)
    json.dump(log, open(os.path.join(ROOT, "state/audit/2026-12-25-2330-lv15-vo-build.json"), "w"), ensure_ascii=False, indent=1)
    print("LV15_VO_DONE", flush=True)

if __name__ == "__main__":
    main()
