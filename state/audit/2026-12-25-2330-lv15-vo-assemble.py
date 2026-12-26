#!/usr/bin/env python3
# 集4/集8 VO 重拼：逐段去首尾静音 → gap 0.07s → ≤3.0s（超 2.95 → atempo→2.90，cap 1.25）
import json, os, subprocess
ROOT="/Users/yimingliu/视频翻拍公司"
EPS={"20261227-remake-lovevs15":[[("f","俺叫小芳。"),("m","俺叫大壮。"),("f","中。")],
 [("f","房有吗？"),("m","有。"),("f","车呢？"),("m","有。"),("f","存款？"),("m","有。")],
 [("f","彩礼多少？"),("m","三十万。"),("f","那你带啥？"),("m","我。")],
 [("f","你这条件还相亲？"),("m","我问你。")],
 [("f","先说好，我入赘你家。")]],
"20261227-remake-lovevs15-work":[[("m","老板好。"),("f","来啦？坐。"),("m","嗯。")],
 [("f","会加班吗？"),("m","会。"),("f","没加班费呢？"),("m","会。")],
 [("f","干三个岗？"),("m","能。"),("f","周末随叫随到？"),("m","能。")],
 [("f","那行。"),("m","那我问一句？"),("f","问。")],
 [("m","先说好，我是来辞职的。")]]}
TRIM="silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse"
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode().strip())
SIL="/tmp/lv15_sil7.wav"
subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t","0.07","-c:a","pcm_s16le",SIL],check=True)
log={}
for slug,shots in EPS.items():
    base=os.path.join(ROOT,"content/output",slug,"vo"); raw=os.path.join(base,"raw")
    os.makedirs(os.path.join(raw,"trim"),exist_ok=True)
    log[slug]=[]
    for i,segs in enumerate(shots,1):
        tr=[]
        for j,(v,text) in enumerate(segs,1):
            src=os.path.join(raw,f"s{i:02d}-{j:02d}-{v}.wav"); dst=os.path.join(raw,"trim",f"s{i:02d}-{j:02d}-{v}.wav")
            subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-af",TRIM,"-ar","48000","-ac","1","-c:a","pcm_s16le",dst],check=True)
            tr.append((dst,v,text))
        lst=os.path.join(raw,f"s{i:02d}.trim.list.txt")
        with open(lst,"w") as f:
            for k,(p,v,t) in enumerate(tr):
                if k: f.write(f"file '{SIL}'\n")
                f.write(f"file '{p}'\n")
        mix=os.path.join(raw,f"s{i:02d}.mix.wav")
        subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-ar","48000","-ac","1","-c:a","pcm_s16le",mix],check=True)
        d=dur(mix); out=os.path.join(base,f"s{i:02d}.wav"); at=1.0
        if d>2.95:
            at=min(1.25,d/2.90)
            subprocess.run(["ffmpeg","-v","error","-y","-i",mix,"-filter:a",f"atempo={at:.4f}","-ar","48000","-ac","1","-c:a","pcm_s16le",out],check=True)
        else:
            subprocess.run(["ffmpeg","-v","error","-y","-i",mix,"-ar","48000","-ac","1","-c:a","pcm_s16le",out],check=True)
        d2=dur(out)
        log[slug].append({"shot":i,"segs":[{"voice":v,"text":t,"trim_dur":round(dur(p),3)} for p,v,t in tr],"trim_total":round(d,3),"atempo":round(at,4),"final":round(d2,3),"over3s":d2>3.0})
        print(f"[{slug}] s{i:02d}: trim_total {d:.3f}s atempo {at:.3f} -> {d2:.3f}s {'!!OVER' if d2>3.0 else 'OK'}",flush=True)
json.dump(log,open(os.path.join(ROOT,"state/audit/2026-12-25-2330-lv15-vo-build.json"),"w"),ensure_ascii=False,indent=1)
print("LV15_VO_ASSEMBLE_DONE",flush=True)
