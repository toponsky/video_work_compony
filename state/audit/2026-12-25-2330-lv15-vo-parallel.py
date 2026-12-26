#!/usr/bin/env python3
# 23:30 夜班: 集4/集8 VO 10 条 — 并行提交（一次排入 ComfyUI 队列，避免与 H3 逐镜交替）
# VoxCPM2; 逐句按说话人 m=boss / f=woman-tight；拼轨 gap 0.08s，超 2.95s atempo→2.90s
import json, os, subprocess, sys, time, urllib.request, urllib.parse, uuid, shutil

ROOT = "/Users/yimingliu/视频翻拍公司"
HOST = "http://192.168.178.104:8188"
REF_SRC = {"m": os.path.join(ROOT, "assets/voices/boss.wav"), "f": os.path.join(ROOT, "assets/voices/woman-tight.wav")}
SEED = {"m": 42, "f": 43}
EPISODES = {
 "20261227-remake-lovevs15": [
   [("f","俺叫小芳。"),("m","俺叫大壮。"),("f","中。")],
   [("f","房有吗？"),("m","有。"),("f","车呢？"),("m","有。"),("f","存款？"),("m","有。")],
   [("f","彩礼多少？"),("m","三十万。"),("f","那你带啥？"),("m","我。")],
   [("f","你这条件还相亲？"),("m","我问你。")],
   [("f","先说好，我入赘你家。")],
 ],
 "20261227-remake-lovevs15-work": [
   [("m","老板好。"),("f","来啦？坐。"),("m","嗯。")],
   [("f","会加班吗？"),("m","会。"),("f","没加班费呢？"),("m","会。")],
   [("f","干三个岗？"),("m","能。"),("f","周末随叫随到？"),("m","能。")],
   [("f","那行。"),("m","那我问一句？"),("f","问。")],
   [("m","先说好，我是来辞职的。")],
 ],
}
SIL = "/tmp/lv15_sil.wav"

def dur(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode().strip())

def upload(path, name, mime="audio/wav"):
    boundary = "----lv15" + uuid.uuid4().hex
    data = open(path, "rb").read()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: {mime}\r\n\r\n".encode()
            + data + b"\r\n"
            + f"--{boundary}\r\nContent-Disposition: form-data; name=\"type\"\r\n\r\ninput\r\n".encode()
            + f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
            + f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(HOST + "/upload/image", data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    return json.load(urllib.request.urlopen(req, timeout=120)).get("name") or name

def graph(ref_name, text, seed, prefix):
    return {
      "1": {"class_type": "LoadAudio", "inputs": {"audio": ref_name}},
      "2": {"class_type": "VoxCPM_VoiceCloning", "inputs": {"trim_silence": True, "reference_audio": ["1", 0]}},
      "3": {"class_type": "VoxCPM_TTS", "inputs": {"model_name": "VoxCPM2", "lora_name": "None", "text": text, "voice_design": "",
            "cfg": 2.0, "steps": 10, "normalize_text": True, "seed": seed, "force_offload": False, "device": "cuda", "dtype": "auto",
            "voice_config": ["2", 0]}},
      "4": {"class_type": "SaveAudio", "inputs": {"audio": ["3", 0], "filename_prefix": prefix}},
    }

def main():
    jobs = []  # (raw_path, ref_name, text, seed, tag)
    rawdirs = {}
    for slug, shots in EPISODES.items():
        base = os.path.join(ROOT, "content/output", slug, "vo")
        raw = os.path.join(base, "raw"); os.makedirs(raw, exist_ok=True)
        rawdirs[slug] = raw
        for i, segs in enumerate(shots, 1):
            for j, (v, text) in enumerate(segs, 1):
                jobs.append((os.path.join(raw, f"s{i:02d}-{j:02d}-{v}.wav"), v, text, f"s{i:02d}-{j:02d}-{v}"))
    # upload refs
    refname = {}
    for v, src in REF_SRC.items():
        tmp = f"/tmp/lv15-{v}.wav"; shutil.copy(src, tmp)
        refname[v] = upload(tmp, f"lv15-{v}.wav")
    print("refs uploaded:", refname, flush=True)
    pending = {}
    for path, v, text, tag in jobs:
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            continue
        g = graph(refname[v], text, SEED[v], f"rd-voxcpm/lv15_{tag}")
        payload = json.dumps({"prompt": g, "client_id": "lv15vo"}).encode()
        req = urllib.request.Request(HOST + "/prompt", data=payload, headers={"Content-Type": "application/json"})
        pid = json.load(urllib.request.urlopen(req, timeout=60))["prompt_id"]
        pending[pid] = (path, tag)
        print(f"submitted {tag} {pid}", flush=True)
    print(f"total submitted {len(pending)}", flush=True)
    t0 = time.time(); done = 0
    while pending and time.time() - t0 < 1800:
        for pid in list(pending):
            try:
                h = json.load(urllib.request.urlopen(f"{HOST}/history/{pid}", timeout=30))
            except Exception:
                continue
            if pid not in h:
                continue
            st = h[pid].get("status", {})
            if st.get("status_str") in ("error", "failed"):
                print(f"ERROR {pending[pid][1]} {json.dumps(st.get('messages', []), ensure_ascii=False)[:300]}", flush=True)
                pending.pop(pid); continue
            auds = h[pid].get("outputs", {}).get("4", {}).get("audio", [])
            if not auds:
                if st.get("completed") or st.get("status_str") == "success":
                    print(f"NOAUDIO {pending[pid][1]}", flush=True); pending.pop(pid)
                continue
            it = auds[0]
            q = urllib.parse.urlencode({"filename": it["filename"], "subfolder": it.get("subfolder", ""), "type": it.get("type", "output")})
            raw = urllib.request.urlopen(f"{HOST}/view?{q}", timeout=120).read()
            path, tag = pending.pop(pid)
            tmp = path + ".part"
            open(tmp, "wb").write(raw)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", path], check=True)
            os.remove(tmp)
            done += 1
            print(f"done {tag} {dur(path):.3f}s ({done}/{len(jobs)})", flush=True)
        if pending:
            time.sleep(3)
    if pending:
        raise SystemExit(f"TIMEOUT {len(pending)} pending: {[t for _, t in pending.values()]}")
    # assemble
    log = {}
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t","0.08","-c:a","pcm_s16le",SIL], check=True)
    for slug, shots in EPISODES.items():
        base = os.path.join(ROOT, "content/output", slug, "vo"); raw = rawdirs[slug]
        log[slug] = []
        for i, segs in enumerate(shots, 1):
            seg_files = [(os.path.join(raw, f"s{i:02d}-{j:02d}-{v}.wav"), v, text) for j, (v, text) in enumerate(segs, 1)]
            lst = os.path.join(raw, f"s{i:02d}.list.txt")
            with open(lst, "w") as f:
                for k, (p, v, t) in enumerate(seg_files):
                    if k: f.write(f"file '{SIL}'\n")
                    f.write(f"file '{p}'\n")
            rawmix = os.path.join(raw, f"s{i:02d}.mix.wav")
            subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-ar","48000","-ac","1","-c:a","pcm_s16le",rawmix], check=True)
            d = dur(rawmix); out = os.path.join(base, f"s{i:02d}.wav"); atempo = 1.0
            if d > 2.95:
                atempo = min(1.35, d / 2.90)
                subprocess.run(["ffmpeg","-v","error","-y","-i",rawmix,"-filter:a",f"atempo={atempo:.4f}","-ar","48000","-ac","1","-c:a","pcm_s16le",out], check=True)
            else:
                subprocess.run(["ffmpeg","-v","error","-y","-i",rawmix,"-ar","48000","-ac","1","-c:a","pcm_s16le",out], check=True)
            d2 = dur(out)
            log[slug].append({"shot": i, "segs": [{"voice": v, "text": t, "file": os.path.basename(p), "dur": round(dur(p),3)} for p,t,v in seg_files], "raw_total": round(d,3), "atempo": round(atempo,4), "final": round(d2,3), "over3s": d2 > 3.0})
            print(f"== [{slug}] s{i:02d}: raw {d:.3f}s atempo {atempo:.3f} -> {d2:.3f}s {'!!OVER' if d2>3.0 else ''}", flush=True)
    json.dump(log, open(os.path.join(ROOT, "state/audit/2026-12-25-2330-lv15-vo-build.json"), "w"), ensure_ascii=False, indent=1)
    print("LV15_VO_ALL_DONE", flush=True)

if __name__ == "__main__":
    main()
